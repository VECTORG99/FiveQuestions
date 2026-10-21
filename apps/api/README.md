# apps/api

API de FiveQuestions en FastAPI (Python 3.12+) como monolito modular con módulos hexagonales (ADR-01, ADR-04), sobre PostgreSQL con migraciones Alembic.

## Módulos

| Módulo | Responsabilidad |
|---|---|
| `cuestionario` | Preguntas, alternativas y validación de una alternativa por pregunta. |
| `perfil` | Construye, guarda y versiona el perfil; cifra P4 a nivel de campo. |
| `catalogo` | Servicios etiquetados: actividades, alojamientos, gastronomía y atractivos. |
| `motor` | Perfil → filtrado duro → ranking → planificación → validador, con plan heurístico de respaldo. |
| `itinerario` | Guarda los itinerarios generados y los regenera al editar el perfil. |
| `shared` | Seguridad, cifrado, logs y configuración. |

Cada módulo tiene las capas `dominio`, `aplicacion` y `adaptadores`. El dominio no depende de nada externo, y un módulo solo usa a otro por su capa de aplicación; lo verifica una prueba de arquitectura (HD-FQ-ARCH-001).

## API pública

| Método y ruta | Uso |
|---|---|
| `GET /api/v1/cuestionario` | Duración y preguntas P1 a P5 con sus alternativas. |
| `POST /api/v1/perfiles` | Crea el perfil; responde 422 si falta una respuesta. |
| `PUT /api/v1/perfiles/{id}/respuestas` | Edita las respuestas en una nueva versión y deja el itinerario desactualizado. |
| `POST /api/v1/perfiles/{id}/itinerarios` | Genera un itinerario desde el perfil. |
| `GET /api/v1/itinerarios/{id}` | Devuelve el itinerario con la justificación de cada ítem. |

## Plan

El esqueleto con `/health` llega en F1 ([#7](https://github.com/VECTORG99/FiveQuestions/issues/7)); el catálogo en F2, el cuestionario y el perfil en F3, el motor en F4 y el itinerario en F5.
