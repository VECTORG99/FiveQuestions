# ViajaTú

Tu viaje a Valdivia en 5 preguntas. El turista indica cuántos días se queda y responde 5 preguntas de alternativas; recibe un itinerario por día que respeta su presupuesto, el tamaño de su grupo y su salud, con el «por qué» de cada recomendación.

> **Estado**: MVP funcional de punta a punta, con APIs reales y probadas: cuestionario, perfil, motor, itinerario con mapa, errores claros, respaldos y despliegue listos. Publicado en <https://viajatu.vercel.app>, con la API en Render y la base en Neon ([infra/produccion](infra/produccion/README.md)). El plan está en los [milestones](https://github.com/VECTORG99/ViajaTu/milestones) F0 a F7.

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
infra/      configuración de GitHub como código, respaldos y despliegue
compose.yaml  entorno local con web, api y db
.github/    harness A-Dev, workflows y plantillas
```

## Cómo se trabaja

- Doctrina: [A-Dev](https://github.com/scanalesespinoza/adev), con su espejo en [`ADEV.md`](ADEV.md).
- Entrada para agentes: [`AGENTS.md`](AGENTS.md), con el orden de lectura, la precedencia y la forma de trabajo. El detalle está en el [harness A-Dev](.github/adev/README.md), con las políticas del proyecto y el check «Harness A-Dev».
- Un issue por tarea, una rama `tipo/numero-descripcion` por issue y un PR con `Closes #N`. `main` está protegida: todo entra por PR con la CI en verde y el merge lo decide una persona.

## Inicio rápido

En menos de 15 minutos, con Git, Docker con Compose v2 (o Podman con `podman compose`) y Python 3:

```bash
git clone https://github.com/VECTORG99/ViajaTu.git
cd ViajaTu

# 1. Variables locales en .env, que no se versiona. La clave cifra P4: si se pierde, la P4 guardada queda ilegible.
{
  echo "POSTGRES_DB=viajatu"
  echo "POSTGRES_USER=viajatu"
  echo "POSTGRES_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
  echo "P4_ENCRYPTION_KEY=$(python3 -c 'import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
  echo "API_CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://127.0.0.1:3001"  # la web y la de los e2e
} > .env

# 2. Web, api y db, hasta que los tres estén sanos. La primera vez construye las imágenes.
docker compose up -d --build --wait

# 3. El catálogo real de Valdivia: 40 servicios del registro de SERNATUR.
docker compose exec -T api viajatu-catalogo cargar datos/catalogo_valdivia_sernatur.json
```

- La web queda en <http://localhost:3000> y la API en <http://localhost:8000>, con su documentación en
  <http://localhost:8000/docs>.
- `docker compose down` baja el stack; con `-v` borra también la base.
- Las demás variables de [`.env.example`](.env.example) son opcionales en local. El detalle del entorno está en
  [`infra/README.md`](infra/README.md).

## Pruebas

La CI corre estas suites en cada PR, en los jobs API, Web, Compose, E2E y Harness A-Dev. En la API corre `uv run pytest`
completo contra PostgreSQL; `-m "not integracion"` es un atajo para correr en local sin base.

| Suite | Comando | Necesita |
|---|---|---|
| API: unitarias, de propiedades (Hypothesis) y del contrato OpenAPI | `cd apps/api && uv sync && uv run pytest -m "not integracion"` | [uv](https://docs.astral.sh/uv/) |
| API: integración contra PostgreSQL real | `cd apps/api && uv run pytest` | `VT_TEST_DATABASE_URL` (abajo) |
| API: lint, formato y tipos | `cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy` | uv |
| Web: lint, tipos, unitarias y build | `cd apps/web && npm ci && npm run lint && npm run typecheck && npm test && npm run build` | Node.js 24, como la CI (mínimo 23.6) |
| E2E con Playwright y axe | `cd apps/web && npx playwright install chromium && npm run e2e` | Docker o Podman |
| Harness A-Dev | `python -m pip install -r .github/adev/scripts/requirements.txt && python -m pytest -q .github/adev/scripts/tests && python .github/adev/scripts/validar_harness.py` | Python 3.12 |

Las pruebas de integración crean una base temporal en un servidor PostgreSQL real y la borran al terminar:

```bash
docker run -d --name viajatu-pg-test -e POSTGRES_USER=viajatu -e POSTGRES_PASSWORD=viajatu-e2e -e POSTGRES_DB=viajatu \
  -p 127.0.0.1:55432:5432 docker.io/library/postgres:17.11-alpine
export VT_TEST_DATABASE_URL=postgresql+psycopg://viajatu:viajatu-e2e@127.0.0.1:55432/postgres
```

Esos son el nombre, el puerto y la clave que espera también el modo local de los e2e (`E2E_MODO=local`).

Los e2e levantan la API y la base con Compose, y la web en local en el puerto 3001 (detalle en
[`apps/web/README.md`](apps/web/README.md#e2e)). Usan el mismo proyecto de Compose que el inicio rápido: cargan el
catálogo de ejemplo en esa base local. Para volver al catálogo real, `docker compose down -v` y se repite el inicio
rápido. Los simulacros operativos tienen su propia guía:
[restauración de respaldos](infra/respaldos/README.md#simulacro) y [ensayo de despliegue](infra/produccion/README.md#ensayo-local).

## Catálogo

```bash
docker compose exec -T api viajatu-catalogo cargar datos/catalogo_valdivia_sernatur.json            # el real
docker compose exec -T api viajatu-catalogo cargar datos/catalogo_valdivia_ejemplo.json --ejemplo   # solo pruebas
```

- **Validar.** `cargar` valida todo el archivo antes de escribir. Si una fila falla, no escribe nada, informa fila,
  campo y motivo, y termina con código 1. Volver a cargar actualiza por `id`, sin duplicar.
- **Datos de ejemplo.** Solo entran con `--ejemplo`, así que nunca llegan por descuido a una base real. Los e2e sí los
  cargan en la base local, como se explica en «Pruebas».
- **Regenerar desde SERNATUR.** `cd apps/api && uv run viajatu-catalogo sernatur --salida datos/catalogo_valdivia_sernatur.json`
  vuelve a consultar el registro público. Necesita red hacia SERNATUR y sobrescribe el archivo versionado, así que el
  resultado se revisa en un PR: `tests/test_catalogo_real.py` lo valida en la CI.
- El formato de los archivos, los campos y los códigos de salida están en
  [`apps/api/README.md`](apps/api/README.md#catálogo).

## Licencia

Todos los derechos reservados. Ver [`LICENSE`](LICENSE).
