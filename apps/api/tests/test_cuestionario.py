"""Criterios de #18: `GET /api/v1/cuestionario` entrega la duración y P1 a P5, de selección única y con los
textos del prototipo (docs/diseno/FiveQuestions_Prototipo_pantallas.pdf, páginas 3 a 8)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from fivequestions.cuestionario.dominio.modelo import Alternativa, Complemento, Cuestionario, Pregunta
from fivequestions.cuestionario.dominio.textos import CUESTIONARIO
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud

PROTOTIPO = {
    "duracion": (
        "¿Cuántos días vas a estar en Valdivia?",
        "Así sabemos cuántos días planificar.",
        ["1 día", "2 días", "3 días", "4 días", "5+ días"],
    ),
    "p1": (
        "¿Cuántas personas viajan?",
        "Cuenta a todo el grupo, incluidos niños.",
        ["Solo yo", "Dos personas", "De 3 a 5 personas", "6 o más"],
    ),
    "p2": (
        "¿Cuánto quieren gastar en total?",
        "Para todo el grupo y todos los días, sin contar el viaje hasta Valdivia.",
        ["Hasta $150.000", "Entre $150.000 y $400.000", "Entre $400.000 y $800.000", "Más de $800.000"],
    ),
    "p3": (
        "¿Qué les gustaría hacer?",
        "Elige lo que más les interesa. El itinerario le dará prioridad.",
        ["Naturaleza", "Río y navegación", "Historia y cultura", "Comida y cerveza"],
    ),
    "p4": (
        "¿Alguien del grupo necesita cuidados de salud?",
        "Si hay más de una, elige la que más limita lo que pueden hacer.",
        ["No, nadie", "Movilidad reducida", "Evitar esfuerzo intenso", "Alergia alimentaria", "Prefiero no decirlo"],
    ),
    "p5": (
        "¿Cuál es el motivo principal del viaje?",
        "Nos ayuda a ordenar lo que te recomendamos.",
        ["Descansar", "Aventura", "En familia con niños", "Escapada en pareja", "Trabajo y tiempo libre"],
    ),
}


def _preguntas(cliente: TestClient) -> dict[str, dict[str, Any]]:
    respuesta = cliente.get("/api/v1/cuestionario")
    assert respuesta.status_code == 200
    return {p["id"]: p for p in respuesta.json()["preguntas"]}


@pytest.mark.integracion
def test_responde_200_con_la_duracion_y_p1_a_p5_de_seleccion_unica(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/cuestionario")

    assert respuesta.status_code == 200
    preguntas = respuesta.json()["preguntas"]
    assert [p["id"] for p in preguntas] == ["duracion", "p1", "p2", "p3", "p4", "p5"]
    assert all(p["seleccion"] == "unica" for p in preguntas)
    ids = {p["id"]: [a["id"] for a in p["alternativas"]] for p in preguntas}
    assert ids == {
        "duracion": [d.value for d in Duracion],
        "p1": [p.value for p in Personas],
        "p2": [p.value for p in Presupuesto],
        "p3": [c.value for c in Categoria],
        "p4": [s.value for s in Salud],
        "p5": [m.value for m in Motivo],
    }


@pytest.mark.integracion
def test_los_textos_coinciden_con_el_prototipo(cliente: TestClient) -> None:
    preguntas = _preguntas(cliente)

    assert [p["etiqueta"] for p in preguntas.values()] == [
        "Antes de empezar",
        "Pregunta 1 de 5",
        "Pregunta 2 de 5",
        "Pregunta 3 de 5",
        "Pregunta 4 de 5",
        "Pregunta 5 de 5",
    ]
    for id_pregunta, (titulo, ayuda, textos) in PROTOTIPO.items():
        p = preguntas[id_pregunta]
        assert (p["titulo"], p["ayuda"], [a["texto"] for a in p["alternativas"]]) == (titulo, ayuda, textos)
    assert [a["detalle"] for a in preguntas["p3"]["alternativas"]] == [
        "Selva valdiviana y miradores",
        "Paseos en bote y costanera",
        "Fuertes, museos y barrios",
        "Mercado fluvial y cervecerías",
    ]
    assert preguntas["p4"]["aviso"] == (
        "Solo usamos esta respuesta para dejar fuera actividades y comidas que no les convienen. "
        "Se guarda cifrada y no se comparte."
    )


@pytest.mark.integracion
def test_alergia_alimentaria_abre_la_seleccion_de_alergenos(cliente: TestClient) -> None:
    p4 = _preguntas(cliente)["p4"]

    complementos = {a["id"]: a["complemento"] for a in p4["alternativas"]}
    alergenos = complementos.pop(Salud.ALERGIA_ALIMENTARIA.value)
    assert alergenos["id"] == "alergenos" and alergenos["seleccion"] == "multiple"
    assert [a["id"] for a in alergenos["alternativas"]] == [a.value for a in Alergeno]
    assert all(c is None for c in complementos.values())
    # Textos de la decisión provisional de #17: si cambian, que sea a propósito.
    assert (alergenos["titulo"], alergenos["ayuda"]) == (
        "¿A qué alimentos son alérgicos?",
        "Marca todos los que correspondan. Dejaremos fuera las comidas que los contengan.",
    )
    assert p4["consentimiento"] == (
        "Acepto que FiveQuestions guarde esta respuesta cifrada y la use solo para armar el itinerario."
    )


def test_el_modelo_rechaza_ids_repetidos() -> None:
    alternativa = Alternativa("x", "X")
    with pytest.raises(ValueError, match="ids únicos"):
        Pregunta("p", "Pregunta", "¿?", "", (alternativa, alternativa))
    with pytest.raises(ValueError, match="únicos"):
        Cuestionario((CUESTIONARIO.preguntas[0], CUESTIONARIO.preguntas[0]))
    with pytest.raises(ValueError, match="ids únicos"):
        Complemento("alergenos", "¿?", "", (alternativa, alternativa))


def test_los_ids_del_vocabulario_quedan_como_texto() -> None:
    p3 = CUESTIONARIO.pregunta("p3")
    assert p3 is not None
    assert type(p3.alternativas[0].id) is str
    assert p3.alternativa("naturaleza") is not None and p3.alternativa("playa") is None
