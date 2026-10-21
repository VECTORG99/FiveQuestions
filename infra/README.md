# infra

Infraestructura de FiveQuestions.

| Ruta | Contenido | Issue |
|---|---|---|
| `github/` | Configuración del repositorio como código: etiquetas, milestones y protección de `main`, aplicadas con `gh`. | [#4](https://github.com/VECTORG99/FiveQuestions/issues/4) |
| `compose.yaml` | Docker Compose con `web`, `api` y `db` para el entorno local. | [#9](https://github.com/VECTORG99/FiveQuestions/issues/9) |
| Respaldos | Volcado diario de PostgreSQL y restauración probada. | [#39](https://github.com/VECTORG99/FiveQuestions/issues/39) |
| Despliegue | Proxy inverso con TLS y secretos en el gestor de la plataforma. | [#40](https://github.com/VECTORG99/FiveQuestions/issues/40) |

El MVP corre en contenedores sobre un solo servidor (arc42, sección 7). La plataforma de despliegue se decide en [#37](https://github.com/VECTORG99/FiveQuestions/issues/37).
