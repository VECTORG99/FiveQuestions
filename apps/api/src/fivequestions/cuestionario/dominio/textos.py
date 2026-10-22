"""Textos del cuestionario, definidos en un solo lugar y tomados del prototipo (páginas 3 a 8).

Los identificadores vienen del vocabulario común; los textos son los que ve el turista. La selección de
alérgenos y la casilla de consentimiento de P4 son decisiones provisionales de #17.
"""

from fivequestions.cuestionario.dominio.modelo import Alternativa, Complemento, Cuestionario, Pregunta
from fivequestions.vocabulario import Alergeno, Categoria, Duracion, Motivo, Personas, Presupuesto, Salud

NOMBRES_ALERGENOS: dict[Alergeno, str] = {
    Alergeno.GLUTEN: "Gluten",
    Alergeno.CRUSTACEOS_Y_MARISCOS: "Crustáceos y mariscos",
    Alergeno.HUEVO: "Huevo",
    Alergeno.PESCADO: "Pescado",
    Alergeno.MANI: "Maní",
    Alergeno.SOYA: "Soya",
    Alergeno.LECHE: "Leche",
    Alergeno.FRUTOS_SECOS: "Frutos secos",
    Alergeno.SULFITOS: "Sulfitos",
}

ALERGENOS = Complemento(
    id="alergenos",
    titulo="¿A qué alimentos son alérgicos?",
    ayuda="Marca todos los que correspondan. Dejaremos fuera las comidas que los contengan.",
    alternativas=tuple(Alternativa(a, NOMBRES_ALERGENOS[a]) for a in Alergeno),
)

CUESTIONARIO = Cuestionario(
    (
        Pregunta(
            id="duracion",
            etiqueta="Antes de empezar",
            titulo="¿Cuántos días vas a estar en Valdivia?",
            ayuda="Así sabemos cuántos días planificar.",
            alternativas=(
                Alternativa(Duracion.UN_DIA, "1 día"),
                Alternativa(Duracion.DOS_DIAS, "2 días"),
                Alternativa(Duracion.TRES_DIAS, "3 días"),
                Alternativa(Duracion.CUATRO_DIAS, "4 días"),
                Alternativa(Duracion.CINCO_O_MAS_DIAS, "5+ días"),
            ),
        ),
        Pregunta(
            id="p1",
            etiqueta="Pregunta 1 de 5",
            titulo="¿Cuántas personas viajan?",
            ayuda="Cuenta a todo el grupo, incluidos niños.",
            alternativas=(
                Alternativa(Personas.SOLO_YO, "Solo yo"),
                Alternativa(Personas.DOS_PERSONAS, "Dos personas"),
                Alternativa(Personas.DE_3_A_5, "De 3 a 5 personas"),
                Alternativa(Personas.SEIS_O_MAS, "6 o más"),
            ),
        ),
        Pregunta(
            id="p2",
            etiqueta="Pregunta 2 de 5",
            titulo="¿Cuánto quieren gastar en total?",
            ayuda="Para todo el grupo y todos los días, sin contar el viaje hasta Valdivia.",
            alternativas=(
                Alternativa(Presupuesto.HASTA_150000, "Hasta $150.000"),
                Alternativa(Presupuesto.DE_150000_A_400000, "Entre $150.000 y $400.000"),
                Alternativa(Presupuesto.DE_400000_A_800000, "Entre $400.000 y $800.000"),
                Alternativa(Presupuesto.MAS_DE_800000, "Más de $800.000"),
            ),
        ),
        Pregunta(
            id="p3",
            etiqueta="Pregunta 3 de 5",
            titulo="¿Qué les gustaría hacer?",
            ayuda="Elige lo que más les interesa. El itinerario le dará prioridad.",
            alternativas=(
                Alternativa(Categoria.NATURALEZA, "Naturaleza", "Selva valdiviana y miradores"),
                Alternativa(Categoria.RIO_Y_NAVEGACION, "Río y navegación", "Paseos en bote y costanera"),
                Alternativa(Categoria.HISTORIA_Y_CULTURA, "Historia y cultura", "Fuertes, museos y barrios"),
                Alternativa(Categoria.COMIDA_Y_CERVEZA, "Comida y cerveza", "Mercado fluvial y cervecerías"),
            ),
        ),
        Pregunta(
            id="p4",
            etiqueta="Pregunta 4 de 5",
            titulo="¿Alguien del grupo necesita cuidados de salud?",
            ayuda="Si hay más de una, elige la que más limita lo que pueden hacer.",
            aviso=(
                "Solo usamos esta respuesta para dejar fuera actividades y comidas que no les convienen. "
                "Se guarda cifrada y no se comparte."
            ),
            consentimiento=(
                "Acepto que FiveQuestions guarde esta respuesta cifrada y la use solo para armar el itinerario."
            ),
            alternativas=(
                Alternativa(Salud.NINGUNA, "No, nadie"),
                Alternativa(
                    Salud.MOVILIDAD_REDUCIDA, "Movilidad reducida", "Les cuesta caminar mucho o subir escaleras"
                ),
                Alternativa(
                    Salud.EVITAR_ESFUERZO_INTENSO,
                    "Evitar esfuerzo intenso",
                    "Por una condición cardíaca, respiratoria u otra",
                ),
                Alternativa(
                    Salud.ALERGIA_ALIMENTARIA,
                    "Alergia alimentaria",
                    "Por ejemplo, al gluten o a los mariscos",
                    complemento=ALERGENOS,
                ),
                Alternativa(Salud.PREFIERO_NO_DECIRLO, "Prefiero no decirlo"),
            ),
        ),
        Pregunta(
            id="p5",
            etiqueta="Pregunta 5 de 5",
            titulo="¿Cuál es el motivo principal del viaje?",
            ayuda="Nos ayuda a ordenar lo que te recomendamos.",
            alternativas=(
                Alternativa(Motivo.DESCANSAR, "Descansar"),
                Alternativa(Motivo.AVENTURA, "Aventura"),
                Alternativa(Motivo.FAMILIA_CON_NINOS, "En familia con niños"),
                Alternativa(Motivo.ESCAPADA_EN_PAREJA, "Escapada en pareja"),
                Alternativa(Motivo.TRABAJO_Y_TIEMPO_LIBRE, "Trabajo y tiempo libre"),
            ),
        ),
    )
)
