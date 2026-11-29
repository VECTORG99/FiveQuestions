# apps/api

API de ViajaTú en FastAPI (Python 3.12+) como monolito modular con módulos hexagonales (ADR-01, ADR-04), sobre PostgreSQL con migraciones Alembic.

## Módulos

| Módulo | Responsabilidad |
|---|---|
| `cuestionario` | Preguntas, alternativas y validación de una alternativa por pregunta. |
| `perfil` | Construye, guarda y versiona el perfil; cifra P4 a nivel de campo. |
| `catalogo` | Servicios etiquetados: actividades, alojamientos, gastronomía y atractivos. |
| `motor` | Perfil → filtrado duro → ranking → planificación → validador, con plan heurístico de respaldo. |
| `itinerario` | Guarda los itinerarios generados y los regenera al editar el perfil. |
| `shared` | Seguridad, cifrado, logs y configuración. |

Cada módulo tiene las capas `dominio`, `aplicacion` y `adaptadores`. El dominio no depende de nada externo, y un módulo solo usa a otro por su capa de aplicación; lo verifica una prueba de arquitectura (HD-VT-ARCH-001).

## API pública

| Método y ruta | Uso |
|---|---|
| `GET /api/v1/cuestionario` | Duración y preguntas P1 a P5 con sus alternativas. |
| `POST /api/v1/perfiles` | Crea el perfil; responde 422 si falta una respuesta. |
| `PUT /api/v1/perfiles/{id}/respuestas` | Edita las respuestas en una nueva versión, dice qué preguntas cambiaron y deja desactualizados los itinerarios anteriores. |
| `POST /api/v1/perfiles/{id}/itinerarios` | Genera y guarda un itinerario desde la versión vigente del perfil; pide su token. |
| `GET /api/v1/itinerarios/{id}` | Devuelve el itinerario con la justificación de cada ítem; pide el token de su perfil. |

## Desarrollo local

Requisitos: [uv](https://docs.astral.sh/uv/) y un PostgreSQL 17 (en contenedor con Podman o Docker). Todos los comandos se corren desde `apps/api`.

```bash
uv sync                                   # crea .venv con Python 3.12 y las dependencias fijadas en uv.lock

# PostgreSQL de desarrollo; la clave la eliges tú y no se versiona
podman run -d --name viajatu-db -e POSTGRES_USER=viajatu -e POSTGRES_PASSWORD=<clave> -e POSTGRES_DB=viajatu \
  -p 127.0.0.1:5432:5432 docker.io/library/postgres:17-alpine

export DATABASE_URL=postgresql+psycopg://viajatu:<clave>@127.0.0.1:5432/viajatu
uv run alembic upgrade head               # migraciones
uv run uvicorn --factory viajatu.main:create_app --reload   # http://127.0.0.1:8000/health y /docs
```

## Pruebas y calidad

```bash
export VT_TEST_DATABASE_URL=postgresql+psycopg://viajatu:<clave>@127.0.0.1:5432/postgres
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
```

Las pruebas de integración (`-m integracion`) crean una base temporal vacía en ese servidor, le aplican las migraciones y la borran al terminar: corren contra PostgreSQL real, nunca contra SQLite ni dobles (HD-VT-TEST-001). Sin `VT_TEST_DATABASE_URL` fallan con un mensaje claro; para correr solo las unitarias: `uv run pytest -m "not integracion"`.

## Logs

Cada solicitud deja una línea JSON en stdout con `request_id`, método, ruta, estado y duración (ERR-02). El `request_id` se devuelve en la cabecera `X-Request-ID` y, en cada error, en `error.id_solicitud`; si la solicitud trae uno seguro, se reusa. Nunca se registran cuerpos ni cadenas de consulta.

## LLM opcional

El LLM solo reordena candidatos que ya pasaron el filtro duro (ADR-02). Va detrás del puerto `ClienteLLM`, en
`motor/aplicacion/llm.py`, y su propuesta pasa por el mismo validador que el plan heurístico. Si el LLM no responde
dentro de `LLM_TIMEOUT_SECONDS` (8 s por defecto), falla, se alcanzó `LLM_MAX_COST_USD` o propone algo inválido, se
entrega el plan heurístico. El pedido lleva la duración, P1, P2, P3, P5 y datos públicos del catálogo, nunca P4.

Viene apagado: sin `LLM_ENABLED`, el motor no hace llamadas externas. Todavía no hay adaptador real, porque el
proveedor se define en [#23](https://github.com/VECTORG99/ViajaTu/issues/23); por eso, si se activa
`LLM_ENABLED`, la API no arranca.

## Catálogo

El catálogo se carga desde JSON o CSV con `viajatu-catalogo`, que usa `DATABASE_URL`. Antes de escribir valida todos los servicios: si una fila falla, no escribe nada e informa fila, campo y motivo. Volver a cargar un archivo actualiza los servicios por su `id`, sin duplicarlos y sin borrar los que ya no vienen.

```bash
uv run viajatu-catalogo cargar datos/catalogo_valdivia_ejemplo.json --ejemplo
uv run viajatu-catalogo cargar mi_catalogo.csv --destino valdivia=Valdivia
```

El comando termina con uno de estos códigos:

| Código | Significado |
|---|---|
| 0 | Cargó todo. |
| 1 | Rechazó el archivo y no escribió nada. |
| 2 | Uso incorrecto. |
| 3 | No pudo usar la base, por la configuración o la conexión. |

### Semilla de ejemplo

`datos/catalogo_valdivia_ejemplo.json` trae **datos de ejemplo**: precios, capacidades y alérgenos ilustrativos y no verificados, todos marcados con `es_ejemplo: true`.

- Solo entra con `--ejemplo`. Sin esa opción, la carga rechaza cualquier servicio de ejemplo, así no llega por descuido a una base real.
- Nunca se carga sola: ni con las migraciones ni al arrancar la API.
- Los datos reales esperan la fuente que defina [#12](https://github.com/VECTORG99/ViajaTu/issues/12).

### Catálogo real

`datos/catalogo_valdivia_sernatur.json` viene del registro público de SERNATUR (#78), con `viajatu-catalogo sernatur`.
`tests/test_catalogo_real.py` lo valida en la CI: servicios válidos, ninguno de ejemplo, ids únicos y coordenadas
dentro de Valdivia.

- **Coordenadas normalizadas (#85).** El registro trae algunas con el signo perdido o con latitud y longitud
  invertidas. El importador las corrige con `normalizar_coordenadas`: ambas negativas, y la longitud mayor que la
  latitud en valor absoluto. Así se corrigieron 4 servicios del archivo, por lo que esas coordenadas no son
  idénticas a las publicadas.
- **Ubicaciones aproximadas.** Si SERNATUR no trae coordenadas utilizables, el servicio queda en el centro de su
  zona, con un aviso en el log del importador.

### Campos

- **Obligatorios:** `id`, `destino`, `tipo`, `nombre`, `zona`, `latitud`, `longitud`, `precio_por_persona`, `capacidad_min`, `capacidad_max`, `intensidad`, `accesible`, `alergenos`, `es_ejemplo` y `fuente`.
- **Opcionales:** `descripcion`, `opciones_sin`, `categorias` (alternativas de P3) y `motivos` (alternativas de P5).
- `precio_por_persona` va en pesos chilenos por persona; en alojamiento, por persona **y por noche**. Un precio 0 significa sin costo.
- `alergenos` lista lo que contiene el servicio. `opciones_sin` lista los alérgenos para los que ofrece una preparación sin ellos; por ejemplo, gluten en la carta y una opción sin gluten. Un servicio es apto para un alérgeno si no lo contiene o si ofrece una opción sin él.
- El grupo cabe en un servicio si su tamaño está entre `capacidad_min` y `capacidad_max`.
- El destino es un dato: agregar otra ciudad es cargar sus servicios con otro `destino`, sin cambiar código.

### Formatos

- **JSON:** trae `destinos` y `servicios`. `"alergenos": []` declara que el servicio no tiene alérgenos.
- **CSV:** una fila por servicio, con los mismos encabezados.
  - Las listas se separan con `|`.
  - `ninguno` declara que no hay alérgenos; una celda vacía se rechaza.
  - Los destinos se declaran con `--destino id=Nombre`, una vez por ciudad, o ya deben existir en la base.
  - La «fila N» de los mensajes cuenta servicios: la fila 1 es la primera después del encabezado.

## Plan

El esqueleto con `/health` llega en F1 ([#7](https://github.com/VECTORG99/ViajaTu/issues/7)); el catálogo en F2, el cuestionario y el perfil en F3, el motor en F4 y el itinerario en F5.
