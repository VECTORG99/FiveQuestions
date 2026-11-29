# infra

Infraestructura de ViajaTú.

| Ruta | Contenido | Issue |
|---|---|---|
| `github/` | Configuración del repositorio como código: etiquetas, milestones y protección de `main`, aplicadas con `gh`. | [#4](https://github.com/VECTORG99/ViajaTu/issues/4) |
| [`../compose.yaml`](../compose.yaml) | Docker Compose con `web`, `api` y `db` para el entorno local. Está en la raíz para que `docker compose up` funcione sin opciones. | [#9](https://github.com/VECTORG99/ViajaTu/issues/9) |
| [`respaldos/`](respaldos/README.md) | Volcado diario de PostgreSQL, restauración y simulacro probado con P4 cifrada. | [#39](https://github.com/VECTORG99/ViajaTu/issues/39) |
| [`produccion/`](produccion/README.md), [`compose.produccion.yml`](compose.produccion.yml) | Despliegue desde `main` con Caddy (TLS y HTTP solo para redirigir), secretos en el gestor de la plataforma y verificación desde fuera. | [#40](https://github.com/VECTORG99/ViajaTu/issues/40) |

En producción, el MVP corre en Vercel (web), Render (API) y Neon (base); ver [produccion](produccion/README.md). Compose sirve para desarrollo, e2e y como alternativa en un servidor propio (arc42, sección 7).

## Entorno local con Docker Compose

`compose.yaml` levanta tres servicios, cada uno con su healthcheck:

- `db`: PostgreSQL 17, fijado por digest y con un volumen propio.
- `api`: aplica las migraciones al arrancar y después levanta uvicorn.
- `web`: Next.js en modo standalone.

Las imágenes corren con usuarios sin privilegios y los puertos se publican solo en `127.0.0.1`.

```bash
cp .env.example .env    # completa POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD y P4_ENCRYPTION_KEY
docker compose up -d --build              # o: podman compose up -d --build
docker compose ps                         # los tres servicios en «healthy»
curl -s http://127.0.0.1:8000/health     # {"estado":"ok","base_de_datos":"ok","version":"0.1.0"}
```

- La web queda en <http://localhost:3000> y la API en <http://localhost:8000>.
- Sin las variables obligatorias, Compose se detiene y avisa cuál falta.
- `POSTGRES_PASSWORD` usa letras, números, guion o guion bajo, porque va dentro de `DATABASE_URL`.
- El job «Compose» de la CI levanta este mismo entorno en cada PR y verifica `/health` y la web.
- `NEXT_PUBLIC_API_URL` y `NEXT_PUBLIC_MAPA_TESELAS_URL` se incorporan a la web al construir la imagen, así que cambiarlas exige `--build`.
- `docker compose down` baja los servicios; con `-v` también borra los datos de la base.
