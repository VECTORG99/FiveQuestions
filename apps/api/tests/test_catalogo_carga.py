"""Criterios de #15: la carga rechaza filas incompletas sin dejar datos a medias y la semilla de ejemplo se carga
en PostgreSQL real, solo cuando se permite de forma explícita."""

import csv
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, create_engine, func, select

from fivequestions.catalogo.adaptadores import tablas
from fivequestions.catalogo.adaptadores.archivos import leer_archivo
from fivequestions.catalogo.adaptadores.cli import main as cli
from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.aplicacion.carga import CargarCatalogo, CargaRechazada, DatosDeEjemploNoPermitidos
from fivequestions.catalogo.aplicacion.consulta import ConsultarCatalogo

pytestmark = pytest.mark.integracion

SEMILLA = Path(__file__).resolve().parents[1] / "datos" / "catalogo_valdivia_ejemplo.json"


@pytest.fixture
def engine(base_migrada: str) -> Iterator[Engine]:
    e = create_engine(base_migrada)
    yield e
    e.dispose()


def _cantidad(engine: Engine) -> int:
    with engine.connect() as conexion:
        return int(conexion.execute(select(func.count()).select_from(tablas.servicio)).scalar_one())


def test_la_semilla_se_carga_y_queda_marcada_como_ejemplo(engine: Engine) -> None:
    destinos, servicios = leer_archivo(SEMILLA)

    resultado = CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(destinos, servicios, permitir_ejemplo=True)

    cargados = ConsultarCatalogo(RepositorioCatalogoSQL(engine)).servicios_de("valdivia")
    assert (resultado.destinos, resultado.servicios, resultado.de_ejemplo) == (1, len(servicios), len(servicios))
    assert len(cargados) == len(servicios) == _cantidad(engine)
    assert all(s.es_ejemplo for s in cargados)


def test_sin_permiso_explicito_los_datos_de_ejemplo_no_entran(engine: Engine) -> None:
    destinos, servicios = leer_archivo(SEMILLA)

    with pytest.raises(DatosDeEjemploNoPermitidos) as rechazo:
        CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(destinos, servicios)

    assert rechazo.value.cantidad == len(servicios)
    assert _cantidad(engine) == 0


def test_cargar_dos_veces_actualiza_por_id_sin_duplicar(engine: Engine) -> None:
    destinos, servicios = leer_archivo(SEMILLA)
    carga = CargarCatalogo(RepositorioCatalogoSQL(engine))
    carga.ejecutar(destinos, servicios, permitir_ejemplo=True)

    cambiado = servicios[0] | {"precio_por_persona": 1234}
    carga.ejecutar(destinos, [cambiado, *servicios[1:]], permitir_ejemplo=True)

    precios = {
        s.id: s.precio_por_persona for s in ConsultarCatalogo(RepositorioCatalogoSQL(engine)).servicios_de("valdivia")
    }
    assert _cantidad(engine) == len(servicios)
    assert precios[str(servicios[0]["id"])] == 1234


def test_una_fila_incompleta_rechaza_toda_la_carga(engine: Engine) -> None:
    destinos, servicios = leer_archivo(SEMILLA)
    incompleta = {k: v for k, v in servicios[0].items() if k != "precio_por_persona"} | {"id": "vdv-sin-precio"}

    with pytest.raises(CargaRechazada) as rechazo:
        CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(
            destinos, [*servicios, incompleta], permitir_ejemplo=True
        )

    (error,) = rechazo.value.errores
    assert str(error).startswith(f"servicios, fila {len(servicios) + 1}, campo «precio_por_persona»: falta el precio")
    assert _cantidad(engine) == 0


def test_un_destino_desconocido_o_un_id_repetido_se_rechazan(engine: Engine) -> None:
    destinos, servicios = leer_archivo(SEMILLA)
    ajeno = servicios[1] | {"id": "pv-otro", "destino": "puerto-varas"}

    with pytest.raises(CargaRechazada) as rechazo:
        CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(destinos, [servicios[0], servicios[0], ajeno])

    motivos = {(e.fila, e.campo): e.motivo for e in rechazo.value.errores}
    assert "repite el id" in motivos[(2, "id")]
    assert "«puerto-varas» no existe" in motivos[(3, "destino")]
    assert _cantidad(engine) == 0


def test_un_destino_repetido_se_rechaza(engine: Engine) -> None:
    destinos, servicios = leer_archivo(SEMILLA)

    with pytest.raises(CargaRechazada) as rechazo:
        CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar([*destinos, *destinos], servicios[:1])

    (error,) = rechazo.value.errores
    assert (error.hoja, error.fila, error.campo) == ("destinos", 2, "id")
    assert "repite el destino «valdivia»" in error.motivo


def test_el_comando_carga_un_csv_con_su_destino(
    engine: Engine,
    base_migrada: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, servicios = leer_archivo(SEMILLA)
    archivo = tmp_path / "catalogo.csv"
    with archivo.open("w", encoding="utf-8", newline="") as salida:
        escritor = csv.DictWriter(salida, fieldnames=list(servicios[0]))
        escritor.writeheader()
        for s in servicios[:2]:
            fila = {k: "|".join(v) if isinstance(v, list) else v for k, v in s.items()}
            escritor.writerow(fila | {"alergenos": fila["alergenos"] or "ninguno"})
    monkeypatch.setenv("DATABASE_URL", base_migrada)

    codigo = cli(["cargar", str(archivo), "--destino", "valdivia=Valdivia", "--ejemplo"])

    assert codigo == 0
    assert (
        "Catálogo cargado: 1 destino(s) y 2 servicio(s), 2 marcados como datos de ejemplo." in capsys.readouterr().out
    )
    assert _cantidad(engine) == 2


def test_el_comando_sin_ejemplo_rechaza_la_semilla(
    engine: Engine, base_migrada: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", base_migrada)

    codigo = cli(["cargar", str(SEMILLA)])

    assert codigo == 1
    assert "marcados como datos de ejemplo; no se cargó nada" in capsys.readouterr().err
    assert _cantidad(engine) == 0


def test_el_comando_informa_los_errores_y_no_carga_nada(
    engine: Engine,
    base_migrada: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    destinos, servicios = leer_archivo(SEMILLA)
    sin_alergenos = {k: v for k, v in servicios[0].items() if k != "alergenos"}
    archivo = tmp_path / "catalogo.json"
    archivo.write_text(json.dumps({"destinos": destinos, "servicios": [sin_alergenos]}), encoding="utf-8")
    monkeypatch.setenv("DATABASE_URL", base_migrada)

    codigo = cli(["cargar", str(archivo)])

    errores = capsys.readouterr().err
    assert codigo == 1
    assert "Catálogo rechazado: 1 error(es); no se cargó nada." in errores
    assert "fila 1, campo «alergenos»: falta la información de alérgenos" in errores
    assert _cantidad(engine) == 0


def test_el_comando_sin_base_termina_con_codigo_3(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://fq@127.0.0.1:1/fq")

    codigo = cli(["cargar", str(SEMILLA), "--ejemplo"])

    assert codigo == 3
    assert "No se pudo usar la base de datos" in capsys.readouterr().err
