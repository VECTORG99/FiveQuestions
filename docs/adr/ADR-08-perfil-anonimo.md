# ADR-08 · Perfil anónimo con token en el MVP

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §4, §9 y §11.2.
- **Issues que la implementan**: [#20](https://github.com/VECTORG99/FiveQuestions/issues/20)

## Contexto

Problema que resuelve (§4): guardar las respuestas sin registro en el MVP.

## Decisión

Perfil anónimo con token en el MVP; cuentas con OIDC y RBAC en el futuro.

## Alternativa descartada

Registro obligatorio desde el MVP.

## Consecuencias

- Menos fricción (RNF-5Q-02).
- Hay que migrar los perfiles al crear la cuenta (§9); el perfil anónimo es deuda técnica aceptada (§11.2).

## Requerimientos relacionados

RNF-5Q-02 y RF-5Q-03; en el futuro, RF-TUR-01, RNF-09 y RNF-10.
