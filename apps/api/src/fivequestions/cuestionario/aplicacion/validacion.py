"""Validación de respuestas contra el cuestionario (RF-5Q-02, RF-5Q-06, RN-5Q-01).

Exige una alternativa existente por pregunta, sin preguntas de más. Los mensajes nombran la pregunta y nunca
repiten el valor recibido, porque P4 es un dato de salud.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from fivequestions.cuestionario.aplicacion.consulta import obtener_cuestionario


@dataclass(frozen=True, slots=True)
class ErrorDeRespuesta:
    campo: str
    mensaje: str


def validar_respuestas(
    respuestas: Mapping[str, str | None], complementos: Mapping[str, Sequence[str]] | None = None
) -> list[ErrorDeRespuesta]:
    """Devuelve todos los errores; una lista vacía significa que las respuestas son válidas."""
    cuestionario = obtener_cuestionario()
    complementos = complementos or {}
    errores: list[ErrorDeRespuesta] = []
    for pregunta in cuestionario.preguntas:
        valor = respuestas.get(pregunta.id)
        if not valor:
            errores.append(ErrorDeRespuesta(pregunta.id, f"Falta la respuesta a «{pregunta.titulo}»."))
            continue
        elegida = pregunta.alternativa(valor)
        if elegida is None:
            errores.append(ErrorDeRespuesta(pregunta.id, f"Elige una de las alternativas de «{pregunta.titulo}»."))
            continue
        for alternativa in pregunta.alternativas:
            complemento = alternativa.complemento
            if complemento is None:
                continue
            marcadas = list(complementos.get(complemento.id, ()))
            if alternativa is not elegida:
                if marcadas:
                    errores.append(
                        ErrorDeRespuesta(
                            complemento.id, f"«{complemento.titulo}» se responde solo con «{alternativa.texto}»."
                        )
                    )
            elif not marcadas:
                errores.append(
                    ErrorDeRespuesta(complemento.id, f"Marca al menos una opción de «{complemento.titulo}».")
                )
            elif len(set(marcadas)) != len(marcadas) or not set(marcadas) <= complemento.ids():
                errores.append(
                    ErrorDeRespuesta(complemento.id, f"Marca solo opciones de «{complemento.titulo}», sin repetir.")
                )
    conocidas = {p.id for p in cuestionario.preguntas}
    errores.extend(
        ErrorDeRespuesta(campo, "No es una pregunta del cuestionario.") for campo in sorted(set(respuestas) - conocidas)
    )
    return errores
