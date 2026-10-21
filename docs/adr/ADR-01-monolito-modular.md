# ADR-01 · Monolito modular en el MVP

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §4 (estrategia de solución), §5.1 (módulos) y figura 5 (vista de desarrollo).
- **Issues que la implementan**: [#7](https://github.com/VECTORG99/FiveQuestions/issues/7), [#11](https://github.com/VECTORG99/FiveQuestions/issues/11)

## Contexto

Problema que resuelve (arc42 §4): entregar rápido el MVP sin bloquear la plataforma futura. El MVP tiene 5 módulos de dominio dentro de una sola API, y la versión futura agrega 6 módulos más sin cambiar los existentes (§5).

## Decisión

Monolito modular en el MVP, con módulos hexagonales; se extraen servicios cuando RNF-01 o RNF-04 lo exijan.

## Alternativa descartada

Microservicios desde el inicio.

## Consecuencias

- Un solo despliegue y menos operación.
- Los límites entre módulos se vigilan con pruebas de arquitectura: un módulo solo usa a otro por su capa de aplicación y nunca entra a su dominio ni a sus tablas. Esa regla es la que permite extraer un módulo como servicio en el futuro (figura 5).

## Requerimientos relacionados

RNF-01 (usuarios concurrentes), RNF-04 (crecimiento de usuarios) y RNF-15 (código documentado).
