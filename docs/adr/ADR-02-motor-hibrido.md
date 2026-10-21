# ADR-02 · Motor de recomendación híbrido bajo un validador

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §1.2, §4 («Dónde está la IA»), §5.2, §6.2 y §8.3.
- **Issues que la implementan**: [#24](https://github.com/VECTORG99/FiveQuestions/issues/24), [#25](https://github.com/VECTORG99/FiveQuestions/issues/25), [#26](https://github.com/VECTORG99/FiveQuestions/issues/26), [#27](https://github.com/VECTORG99/FiveQuestions/issues/27), [#28](https://github.com/VECTORG99/FiveQuestions/issues/28), [#29](https://github.com/VECTORG99/FiveQuestions/issues/29)

## Contexto

Problema que resuelve (§4): recomendaciones que nunca violen el presupuesto ni la salud. La meta de calidad número uno es la corrección de las recomendaciones (§1.2), y «la IA nunca es la última palabra sobre una restricción dura» (§4).

## Decisión

Motor híbrido: reglas deterministas, ranking y LLM opcional bajo un validador, en cinco etapas: perfil, filtrado duro, ranking, planificación y validación (§5.2). El LLM se usa detrás de un puerto, de modo que puede ser un modelo local o una API externa sin tocar el dominio (§4).

## Alternativa descartada

LLM de punta a punta con un prompt.

## Consecuencias

- Garantías verificables: el LLM no puede romper el presupuesto ni la salud.
- Las etapas 2 y 5 son deterministas y se prueban con pruebas por propiedades; las etapas 3 y 4 son donde entra la IA y pueden cambiar sin tocar las garantías (§5.2).
- Si el validador rechaza la propuesta del LLM, se descarta, se registra el motivo (ERR-02) y se entrega el plan heurístico; el turista nunca ve la propuesta rechazada (§6.2).
- Las versiones de prompts y pesos de ranking se guardan junto al itinerario que produjeron (§8.3).

## Requerimientos relacionados

RF-5Q-07, RN-5Q-02 a RN-5Q-06, RD-02 y RD-03; escenarios Q1, Q2 y Q3.
