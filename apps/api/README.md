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

## Desarrollo local

Requisitos: [uv](https://docs.astral.sh/uv/) y un PostgreSQL 17 (en contenedor con Podman o Docker). Todos los comandos se corren desde `apps/api`.

```bash
uv sync                                   # crea .venv con Python 3.12 y las dependencias fijadas en uv.lock

# PostgreSQL de desarrollo; la clave la eliges tú y no se versiona
podman run -d --name fq-db -e POSTGRES_USER=fq -e POSTGRES_PASSWORD=<clave> -e POSTGRES_DB=fq \
  -p 127.0.0.1:5432:5432 docker.io/library/postgres:17-alpine

export DATABASE_URL=postgresql+psycopg://fq:<clave>@127.0.0.1:5432/fq
uv run alembic upgrade head               # migraciones
uv run uvicorn --factory fivequestions.main:create_app --reload   # http://127.0.0.1:8000/health y /docs
```

## Pruebas y calidad

```bash
export FQ_TEST_DATABASE_URL=postgresql+psycopg://fq:<clave>@127.0.0.1:5432/postgres
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
```

Las pruebas de integración (`-m integracion`) crean una base temporal vacía en ese servidor, le aplican las migraciones y la borran al terminar: corren contra PostgreSQL real, nunca contra SQLite ni dobles (HD-FQ-TEST-001). Sin `FQ_TEST_DATABASE_URL` fallan con un mensaje claro; para correr solo las unitarias: `uv run pytest -m "not integracion"`.

## Logs

Cada solicitud deja una línea JSON en stdout con `request_id`, método, ruta, estado y duración (ERR-02). El `request_id` se devuelve en la cabecera `X-Request-ID`; si la solicitud trae uno seguro, se reusa. Nunca se registran cuerpos ni cadenas de consulta.

## Catálogo

El catálogo se carga desde JSON o CSV con `fq-catalogo`. Valida cada servicio y, si una fila falla, no escribe nada e informa fila, campo y motivo. Volver a cargar un archivo actualiza los servicios por su `id`, sin duplicarlos.

```bash
uv run fq-catalogo cargar datos/catalogo_valdivia_ejemplo.json
uv run fq-catalogo cargar mi_catalogo.csv --destino valdivia=Valdivia
```

- `datos/catalogo_valdivia_ejemplo.json` es una semilla de **datos de ejemplo**: precios, capacidades y alérgenos ilustrativos y no verificados. Cada servicio lleva `es_ejemplo: true`, y los datos reales esperan la fuente que defina [#12](https://github.com/VECTORG99/FiveQuestions/issues/12).
- Obligatorios: `id`, `destino`, `tipo`, `nombre`, `zona`, `latitud`, `longitud`, `precio_por_persona` (0 si es sin costo; en alojamiento, por persona y noche), `capacidad_min`, `capacidad_max`, `intensidad`, `accesible`, `alergenos`, `es_ejemplo` y `fuente`.
- Opcionales: `descripcion`, `opciones_sin`, `categorias` (alternativas de P3) y `motivos` (alternativas de P5).
- En CSV hay una fila por servicio, con esos encabezados. Las listas se separan con `|`, y `ninguno` declara de forma explícita que no hay alérgenos: una celda vacía se rechaza.
- El destino es un dato: agregar otra ciudad es cargar sus servicios con otro `destino`, sin cambiar código.

## Plan

El esqueleto con `/health` llega en F1 ([#7](https://github.com/VECTORG99/FiveQuestions/issues/7)); el catálogo en F2, el cuestionario y el perfil en F3, el motor en F4 y el itinerario en F5.
