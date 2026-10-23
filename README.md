# FiveQuestions

Tu viaje a Valdivia en 5 preguntas. El turista indica cuántos días se queda y responde 5 preguntas de alternativas; recibe un itinerario por día que respeta su presupuesto, el tamaño de su grupo y su salud, con el «por qué» de cada recomendación.

> **Estado**: F0, preparación del repositorio. El plan completo está en los [milestones](https://github.com/VECTORG99/FiveQuestions/milestones) F0 a F7.

## Alcance del MVP

- Paso previo con la duración del viaje (1 a 5+ días).
- Cuestionario de una alternativa por pregunta: **P1** personas, **P2** presupuesto total, **P3** actividades, **P4** salud y **P5** motivo del viaje.
- Perfil anónimo con token: persistente, editable y versionado, sin cuentas.
- Catálogo turístico propio y etiquetado: precio por persona, capacidad, intensidad y accesibilidad, alérgenos y dieta, categorías y motivos, zona y coordenadas.
- Motor de recomendación híbrido en 5 etapas: perfil, filtrado duro, ranking, planificación y validación. Las restricciones duras son código determinista; un LLM opcional solo ordena y redacta sobre candidatos válidos.
- Itinerario por día con la justificación de cada ítem, que queda desactualizado al editar las respuestas.

Quedan fuera del MVP las cuentas, los favoritos y calificaciones, los prestadores, la administración, las integraciones externas y las colas de trabajo.

El MVP es una aplicación real de punta a punta: la web consume la API, y la API se prueba contra PostgreSQL real, con su contrato OpenAPI y pruebas e2e.

## Stack

| Pieza | Tecnología | Carpeta |
|---|---|---|
| Web | Next.js (App Router) + TypeScript | [`apps/web`](apps/web) |
| API | FastAPI (Python 3.12+), monolito modular hexagonal | [`apps/api`](apps/api) |
| Base de datos | PostgreSQL con migraciones Alembic | [`apps/api`](apps/api) |
| Entorno local | Docker Compose con `web`, `api` y `db` | [`compose.yaml`](compose.yaml) |

## Estructura

```text
apps/web/   web Next.js
apps/api/   API FastAPI: cuestionario, perfil, catalogo, motor e itinerario
docs/       arquitectura (arc42 + 4+1), prototipo, requerimientos, ADR y contrato de la API
infra/      configuración de GitHub como código; luego respaldos y despliegue
compose.yaml  entorno local con web, api y db
.github/    harness A-Dev, workflows y plantillas
```

## Cómo se trabaja

- Doctrina: [A-Dev](https://github.com/scanalesespinoza/adev), con su espejo en [`ADEV.md`](ADEV.md).
- Entrada para agentes: [`AGENTS.md`](AGENTS.md), con el orden de lectura, la precedencia y la forma de trabajo. El detalle está en el [harness A-Dev](.github/adev/README.md), con las políticas del proyecto y el check «Harness A-Dev».
- Un issue por tarea, una rama `tipo/numero-descripcion` por issue y un PR con `Closes #N`. `main` está protegida: todo entra por PR con la CI en verde y el merge lo decide una persona.

Para levantar web, api y db en local, sigue [infra/README.md](infra/README.md#entorno-local-con-docker-compose). La guía completa para levantar, probar y cargar el catálogo llega en F7 ([#41](https://github.com/VECTORG99/FiveQuestions/issues/41)).

## Licencia

Todos los derechos reservados. Ver [`LICENSE`](LICENSE).
