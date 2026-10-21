# ADR-06 · Integraciones detrás de puertos y adaptadores

- **Estado**: Propuesta (arc42 §9, 14-oct-2026). La aceptación se decide en [#6](https://github.com/VECTORG99/FiveQuestions/issues/6).
- **Fuente**: arc42 §2, §4, §8.4 y §8.5.
- **Issues que la implementan**: [#29](https://github.com/VECTORG99/FiveQuestions/issues/29), [#23](https://github.com/VECTORG99/FiveQuestions/issues/23)

## Contexto

Problema que resuelve (§4): integraciones externas inestables. Las integraciones nombradas en los requerimientos (Google Maps, OpenWeatherMap, BD SERNATUR, correo y Airbnb) van detrás de adaptadores (§2).

## Decisión

Integraciones detrás de puertos y adaptadores, con caché, reintentos con espera exponencial e interruptor de circuito.

## Alternativa descartada

Llamadas directas desde el dominio.

## Consecuencias

- Cambiar de proveedor no toca el dominio; el sistema funciona con un proveedor caído.
- En el MVP la regla aplica al puerto del LLM (§4); las cinco integraciones son de la versión futura (§3).
- Cada adaptador externo tiene pruebas de contrato (§8.5).

## Requerimientos relacionados

INT-01 a INT-05 y ERR-03; escenario Q11.
