# ADR-05 · Generación síncrona en el MVP

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §1.2, §4, §6.3 y §10.
- **Issues que la implementan**: [#30](https://github.com/VECTORG99/FiveQuestions/issues/30)

## Contexto

Problema que resuelve (§4): el tiempo de generación del itinerario. El itinerario se genera mientras el turista espera (§1.2); la medida propuesta para Q6 es un p95 menor a 5 segundos (§10, propuesta).

## Decisión

Generación síncrona en el MVP; cola de trabajos y caché de integraciones en el futuro (§4).

## Alternativa descartada

Asincronía desde el inicio.

## Consecuencias

- MVP más simple; el contrato de la API ya prevé un identificador de trabajo.
- En el futuro la API encola la solicitud y responde de inmediato con un identificador de trabajo (§6.3).

## Requerimientos relacionados

RNF-03; escenario Q6.
