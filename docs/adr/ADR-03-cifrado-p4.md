# ADR-03 · P4 cifrada a nivel de campo y nunca enviada a un LLM

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §1.2, §2, §4 y §8.2.
- **Issues que la implementan**: [#21](https://github.com/VECTORG99/FiveQuestions/issues/21), [#17](https://github.com/VECTORG99/FiveQuestions/issues/17)

## Contexto

P4 recoge datos de salud, que la ley trata como sensibles (§1.2). La Ley 21.719, que reforma la Ley 19.628, entra en vigencia el 1 de diciembre de 2026; un proyecto de ley de septiembre de 2026 propone postergarla al 1 de diciembre de 2027, y el diseño no depende de esa postergación (§2). P4 se traduce a etiquetas de exclusión; el valor original se cifra y no sale del sistema (§4).

## Decisión

P4 se cifra a nivel de campo y nunca se envía a un LLM externo. Según §8.2: consentimiento explícito antes de P4, con la opción «prefiero no informar»; la clave vive fuera de la base de datos; al motor solo llegan etiquetas de exclusión derivadas de P4; cada lectura de P4 queda en un registro de auditoría; existe el derecho a eliminar el perfil y sus datos de salud.

## Alternativa descartada

Cifrado solo del disco.

## Consecuencias

- No se puede consultar P4 por SQL; el motor usa las etiquetas derivadas.
- Escenario Q4: quien lee la base de datos sin la clave no puede leer P4 en el 100 % de los registros (§10).

## Requerimientos relacionados

RNF-5Q-01, RNF-11 y RD-5Q-04; escenario Q4.
