# ADR-04 · Next.js, FastAPI y PostgreSQL

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §4 y §9.
- **Issues que la implementan**: [#7](https://github.com/VECTORG99/FiveQuestions/issues/7), [#8](https://github.com/VECTORG99/FiveQuestions/issues/8)

## Contexto

Problema que resuelve (§4): el ecosistema de IA y un equipo pequeño.

## Decisión

Next.js + FastAPI (Python) + PostgreSQL.

## Alternativa descartada

Spring Boot o Quarkus en el backend.

## Consecuencias

- Ecosistema Python para IA y un solo lenguaje de backend.

## Requerimientos relacionados

El arc42 no asocia requerimientos a esta decisión. Se relaciona con RNF-14: una sola aplicación web adaptable, sin app nativa en el alcance (§2).
