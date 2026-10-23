"""Unidades de #19 y #31: cifrado de P4, datos de salud fuera de las trazas, validación y qué cambió al editar."""

import base64
import os
from dataclasses import replace

import pytest

from fivequestions.cuestionario.aplicacion.validacion import validar_respuestas
from fivequestions.perfil.adaptadores.cifrado import CifradorAESGCM, ClaveInvalida, DatosIlegibles
from fivequestions.perfil.aplicacion.servicio import RespuestasRecibidas
from fivequestions.perfil.dominio.perfil import DatosDeSalud, Respuestas, respuestas_que_cambiaron
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud


def _clave() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


def test_cifra_y_descifra_con_el_mismo_contexto() -> None:
    cifrador = CifradorAESGCM.desde_entorno(_clave())
    datos = DatosDeSalud(Salud.ALERGIA_ALIMENTARIA, frozenset({Alergeno.GLUTEN})).a_bytes()

    cifrado = cifrador.cifrar(datos, b"perfil:1")

    assert datos not in cifrado
    assert cifrador.cifrar(datos, b"perfil:1") != cifrado  # nonce aleatorio
    assert DatosDeSalud.desde_bytes(cifrador.descifrar(cifrado, b"perfil:1")).alergenos == {Alergeno.GLUTEN}


def test_otro_perfil_u_otra_clave_no_pueden_descifrar() -> None:
    cifrador = CifradorAESGCM.desde_entorno(_clave())
    cifrado = cifrador.cifrar(b"dato", b"perfil:1")

    with pytest.raises(DatosIlegibles):
        cifrador.descifrar(cifrado, b"perfil:2")
    with pytest.raises(DatosIlegibles):
        CifradorAESGCM.desde_entorno(_clave()).descifrar(cifrado, b"perfil:1")
    with pytest.raises(DatosIlegibles):
        cifrador.descifrar(cifrado[:-1] + bytes([cifrado[-1] ^ 1]), b"perfil:1")


@pytest.mark.parametrize("valor", [None, "", "corta", base64.urlsafe_b64encode(b"x" * 16).decode()])
def test_una_clave_faltante_o_invalida_falla_con_un_mensaje_claro(valor: str | None) -> None:
    with pytest.raises(ClaveInvalida, match="P4_ENCRYPTION_KEY") as error:
        CifradorAESGCM.desde_entorno(valor)
    if valor:
        assert valor not in str(error.value)


def test_los_datos_de_salud_no_aparecen_en_las_trazas() -> None:
    salud = DatosDeSalud(Salud.ALERGIA_ALIMENTARIA, frozenset({Alergeno.LECHE}))
    recibidas = RespuestasRecibidas(p4="alergia-alimentaria", alergenos=("leche",))

    for texto in (repr(salud), str(salud), repr(recibidas)):
        assert "leche" not in texto and "alergia" not in texto


def test_los_alergenos_van_solo_con_alergia_alimentaria() -> None:
    with pytest.raises(ValueError, match="alérgenos"):
        DatosDeSalud(Salud.NINGUNA, frozenset({Alergeno.HUEVO}))
    with pytest.raises(ValueError, match="alérgenos"):
        DatosDeSalud(Salud.ALERGIA_ALIMENTARIA)


def test_validar_respuestas_informa_faltantes_desconocidas_y_sobrantes() -> None:
    errores = validar_respuestas({"duracion": "2-dias", "p1": "una-multitud", "p9": "x"})

    campos = [e.campo for e in errores]
    assert campos == ["p1", "p2", "p3", "p4", "p5", "p9"]
    assert errores[0].mensaje == "Elige una de las alternativas de «¿Cuántas personas viajan?»."
    assert errores[-1].mensaje == "No es una pregunta del cuestionario."


def test_respuestas_que_cambiaron_sigue_el_orden_del_cuestionario() -> None:
    antes = Respuestas(
        duracion=Duracion.DOS_DIAS,
        personas=Personas.DOS_PERSONAS,
        presupuesto=Presupuesto.HASTA_150000,
        actividad=Categoria.NATURALEZA,
        salud=DatosDeSalud(Salud.ALERGIA_ALIMENTARIA, frozenset({Alergeno.GLUTEN})),
        motivo=Motivo.DESCANSAR,
    )

    assert respuestas_que_cambiaron(antes, antes) == ()
    assert respuestas_que_cambiaron(antes, replace(antes, motivo=Motivo.AVENTURA, duracion=Duracion.UN_DIA)) == (
        "duracion",
        "p5",
    )
    otro_alergeno = DatosDeSalud(Salud.ALERGIA_ALIMENTARIA, frozenset({Alergeno.GLUTEN, Alergeno.MANI}))
    assert respuestas_que_cambiaron(antes, replace(antes, salud=otro_alergeno)) == ("p4",)
