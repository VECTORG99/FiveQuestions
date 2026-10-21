# ADR-07 · Catálogo curado propio en el MVP

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §3, §4, §8.1, §11.1 y §11.2.
- **Issues que la implementan**: [#13](https://github.com/VECTORG99/FiveQuestions/issues/13), [#14](https://github.com/VECTORG99/FiveQuestions/issues/14), [#15](https://github.com/VECTORG99/FiveQuestions/issues/15), [#12](https://github.com/VECTORG99/FiveQuestions/issues/12)

## Contexto

Problema que resuelve (§4): no hay APIs externas en el MVP. Supuesto del MVP: el catálogo se carga y cura manualmente a partir de fuentes públicas, con las etiquetas que los filtros necesitan: precio, capacidad, intensidad física, alérgenos y categoría (§3). Sin etiquetas confiables ningún filtro ni modelo puede cumplir las reglas RN-5Q (§8).

## Decisión

Catálogo curado propio en el MVP.

## Alternativa descartada

Integrar SERNATUR y Airbnb desde el MVP.

## Consecuencias

- Control total de las etiquetas; la carga manual queda como deuda técnica aceptada (§11.2).
- Riesgo: la API de Airbnb solo se entrega a socios aprobados y no acepta solicitudes nuevas (§11.1).

## Requerimientos relacionados

RD-5Q-03 y RN-05 (§5.1); INT-03 e INT-05 quedan para la versión futura.
