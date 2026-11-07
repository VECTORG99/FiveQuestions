"""Pruebas del adaptador SERNATUR (#76): ingesta, normalización y validación del catálogo real."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from fivequestions.catalogo.adaptadores.cli import main as cli_main
from fivequestions.catalogo.adaptadores.sernatur import (
    COORDENADAS_ZONA,
    ClienteSernatur,
    TarjetaSernatur,
    extraer_catalogo_sernatur,
    normalizar_coordenadas,
    normalizar_servicio_sernatur,
)
from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.catalogo.dominio.validacion import validar_registro
from fivequestions.vocabulario import Categoria, TipoServicio

HTML_RESULTADOS_FIXTURE = """
<div class="row">
    <div class="col-md-3 mb-4 p-2">
        <a style="text-decoration: none; width: 100%;" href="/17249-parque-oncol">
            <div class="foto_resul">
                <img src="https://serviciosturisticos.sernatur.cl/foto.jpg" alt="Parque Oncol">
            </div>
            <div class="detalle p-4">
                <span class="clase-b">Camping o recinto de campamento</span>
                <h3 class="nombre">Parque Oncol</h3>
            </div>
        </a>
    </div>
    <div class="col-md-3 mb-4 p-2">
        <a style="text-decoration: none; width: 100%;" href="/9999-barbudo-growler">
            <div class="detalle p-4">
                <span class="clase-b">Restaurante</span>
                <h3 class="nombre">Barbudo Growler</h3>
            </div>
        </a>
    </div>
</div>
<ul class="pagination">
    <li><a href="resultado.php?page=1">1</a></li>
    <li><a href="resultado.php?page=2">2</a></li>
</ul>
"""

HTML_DETALLE_ONCOL_FIXTURE = """
<html>
    <iframe src="https://www.google.com/maps/embed/v1/place?key=FAKE&zoom=17&q=-39.70009,-73.32611"></iframe>
    <p>Dirección: <b>Parque Oncol S/N, Valdivia</b></p>
    <p>Localidad: <b>Valdivia</b></p>
    <p>Email: <b>contacto@parqueoncol.cl</b></p>
    <a class="btn-web rounded" href="http://www.parqueoncol.cl">sitio web</a>
</html>
"""


def test_buscar_servicios_extrae_tarjetas_y_paginacion() -> None:
    cliente = ClienteSernatur()
    with patch.object(cliente, "_get", return_value=HTML_RESULTADOS_FIXTURE):
        tarjetas, max_pag = cliente.buscar_servicios(comuna="Valdivia", pagina=1)

    assert len(tarjetas) == 2
    assert max_pag == 2

    oncol = tarjetas[0]
    assert oncol.nombre == "Parque Oncol"
    assert oncol.clase == "Camping o recinto de campamento"
    assert oncol.href == "/17249-parque-oncol"
    assert oncol.foto_url == "https://serviciosturisticos.sernatur.cl/foto.jpg"


def test_obtener_detalle_extrae_coordenadas_y_contacto() -> None:
    cliente = ClienteSernatur()
    with patch.object(cliente, "_get", return_value=HTML_DETALLE_ONCOL_FIXTURE):
        detalles = cliente.obtener_detalle("/17249-parque-oncol")

    assert detalles["lat"] == pytest.approx(-39.70009)
    assert detalles["lng"] == pytest.approx(-73.32611)
    assert "Parque Oncol" in detalles["direccion"]
    assert detalles["localidad"] == "Valdivia"
    assert detalles["email"] == "contacto@parqueoncol.cl"
    assert detalles["web"] == "http://www.parqueoncol.cl"


def test_normalizar_servicio_sernatur_produce_registro_valido() -> None:
    tarjeta = TarjetaSernatur(
        href="/17249-parque-oncol",
        nombre="Parque Oncol",
        clase="Camping o recinto de campamento",
    )
    detalles = {
        "lat": -39.70009,
        "lng": -73.32611,
        "direccion": "Parque Oncol S/N",
        "localidad": "Valdivia",
        "web": "http://www.parqueoncol.cl",
    }
    registro = normalizar_servicio_sernatur(tarjeta, detalles, destino_id="valdivia")

    assert registro["id"] == "vdv-sernatur-17249-parque-oncol"
    assert registro["destino"] == "valdivia"
    assert registro["tipo"] == TipoServicio.ALOJAMIENTO.value
    assert registro["es_ejemplo"] is False
    assert "SERNATUR" in str(registro["fuente"])
    assert registro["latitud"] == pytest.approx(-39.70009)
    assert registro["longitud"] == pytest.approx(-73.32611)

    # Debe ser 100% aceptado por el validador estricto del dominio
    validado = validar_registro(registro, fila=1)
    assert isinstance(validado, ServicioTuristico)
    assert validado.nombre == "Parque Oncol"
    assert validado.tipo == TipoServicio.ALOJAMIENTO


@pytest.mark.parametrize(
    ("lat", "lng", "esperado"),
    [
        (-39.84705, -73.21389, (-39.84705, -73.21389)),  # correctas
        (39.84705, 73.21389, (-39.84705, -73.21389)),  # ambos signos perdidos
        (39.87243, -73.3952, (-39.87243, -73.3952)),  # signo de la latitud perdido
        (-73.2552, -39.81616, (-39.81616, -73.2552)),  # latitud y longitud invertidas
        (-33.45, -70.66, (-33.45, -70.66)),  # otra comuna de Chile: se respeta
        (-53.16, -70.91, (-53.16, -70.91)),  # Punta Arenas
        (-27.11, -109.35, (-27.11, -109.35)),  # Rapa Nui
        (-33.64, -78.83, (-33.64, -78.83)),  # Juan Fernández
        (0.0, 0.0, None),  # fuera de Chile: no se adivina
        (-39.8, -10.0, None),
        (-62.2, -58.96, None),  # Antártica: fuera del alcance de la regla
    ],
)
def test_normalizar_coordenadas_corrige_signo_y_orden_de_sernatur(
    lat: float, lng: float, esperado: tuple[float, float] | None
) -> None:
    """Chile está al sur y al oeste, y fuera de la Antártica su longitud supera a su latitud en valor absoluto (#85)."""
    assert normalizar_coordenadas(lat, lng) == esperado


def _servicio_con_coordenadas(lat: float, lng: float) -> dict[str, object]:
    tarjeta = TarjetaSernatur(href="/12973-setur", nombre="Setur", clase="Camping o recinto de campamento")
    detalles = {"lat": lat, "lng": lng, "direccion": "Picarte 123", "localidad": "Valdivia"}
    return normalizar_servicio_sernatur(tarjeta, detalles, destino_id="valdivia")


def test_un_servicio_con_coordenadas_invertidas_queda_en_valdivia() -> None:
    registro = _servicio_con_coordenadas(-73.2552, -39.81616)

    assert (registro["latitud"], registro["longitud"]) == (-39.81616, -73.2552)


def test_un_servicio_con_coordenadas_imposibles_usa_el_centro_de_su_zona() -> None:
    registro = _servicio_con_coordenadas(0.0, 0.0)

    assert (registro["latitud"], registro["longitud"]) == COORDENADAS_ZONA["Centro"]


def test_normalizar_servicio_gastronomico() -> None:
    tarjeta = TarjetaSernatur(
        href="/9999-barbudo-growler",
        nombre="Barbudo Growler",
        clase="Restaurante",
    )
    detalles = {
        "direccion": "Beauchef Nº641, Valdivia",
        "localidad": "Valdivia",
    }
    registro = normalizar_servicio_sernatur(tarjeta, detalles, destino_id="valdivia")

    assert registro["tipo"] == TipoServicio.GASTRONOMIA.value
    assert Categoria.COMIDA_Y_CERVEZA.value in registro["categorias"]
    assert "gluten" in registro["alergenos"]
    assert "gluten" in registro["opciones_sin"]

    validado = validar_registro(registro, fila=2)
    assert isinstance(validado, ServicioTuristico)


def test_extraer_catalogo_completo_con_mock(tmp_path: Path) -> None:
    cliente_mock = MagicMock(spec=ClienteSernatur)
    tarjeta = TarjetaSernatur(href="/1-prueba", nombre="Prueba Tour", clase="Turismo aventura")
    cliente_mock.buscar_servicios.return_value = ([tarjeta], 1)
    cliente_mock.obtener_detalle.return_value = {"direccion": "Costanera Arturo Prat", "lat": -39.81, "lng": -73.24}

    destinos, servicios = extraer_catalogo_sernatur(
        comuna="Valdivia",
        destino_id="valdivia",
        paginas=1,
        cliente=cliente_mock,
    )

    assert len(destinos) == 1
    assert destinos[0]["id"] == "valdivia"
    assert len(servicios) == 1
    assert servicios[0]["id"] == "vdv-sernatur-1-prueba"


def test_cli_sernatur_guarda_archivo(tmp_path: Path) -> None:
    salida = tmp_path / "test_catalogo.json"

    with (
        patch("fivequestions.catalogo.adaptadores.cli.extraer_catalogo_sernatur") as mock_extraer,
    ):
        mock_extraer.return_value = (
            [{"id": "valdivia", "nombre": "Valdivia"}],
            [
                {
                    "id": "vdv-sernatur-1",
                    "destino": "valdivia",
                    "tipo": "atractivo",
                    "nombre": "Feria Fluvial",
                    "descripcion": "Atractivo",
                    "zona": "Costanera",
                    "latitud": -39.81,
                    "longitud": -73.24,
                    "precio_por_persona": 0,
                    "capacidad_min": 1,
                    "capacidad_max": 100,
                    "intensidad": "baja",
                    "accesible": True,
                    "alergenos": [],
                    "opciones_sin": [],
                    "categorias": ["naturaleza"],
                    "motivos": ["descansar"],
                    "es_ejemplo": False,
                    "fuente": "SERNATUR",
                }
            ],
        )

        codigo = cli_main(["sernatur", "--comuna", "Valdivia", "--salida", str(salida)])
        assert codigo == 0
        assert salida.is_file()
        assert "Feria Fluvial" in salida.read_text(encoding="utf-8")
