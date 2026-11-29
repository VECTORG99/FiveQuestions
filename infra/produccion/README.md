# Despliegue

## Producción actual: Render, Vercel y Neon

El dueño publicó el MVP en plataformas administradas (#94):

| Pieza | Plataforma | Dirección |
|---|---|---|
| Web (Next.js) | Vercel, proyecto `viajatu`, raíz `apps/web` | <https://viajatu.vercel.app> (también `five-questions-one.vercel.app`) |
| API (FastAPI) | Render, Web Service con Docker (`apps/api/Dockerfile`) | <https://fivequestions.onrender.com> |
| Base (PostgreSQL) | Neon | Solo la API la usa, por `DATABASE_URL` |

Render y Vercel despliegan desde **`tobaal123/FiveQuestions`, rama `main`**, otra cuenta del dueño donde están
instaladas sus apps de GitHub. El desarrollo sigue en este repositorio, así que el camino a producción es:

1. Mergear en `main` con el ciclo de siempre.
2. Avanzar `Deploy` hasta `main` en avance rápido, con `git push origin main:Deploy`. Avanzar `Deploy` es
   desplegar, así que requiere la aprobación del dueño (HD-VT-GOV-001).
3. El workflow [`copia-produccion.yml`](../../.github/workflows/copia-produccion.yml) copia ese commit al `main` de
   la copia, en avance rápido y sin forzar. Render y Vercel lo despliegan solos.

El workflow usa el secreto de Actions `TOBAAL123_TOKEN`. Para crearlo:

1. Con la cuenta **tobaal123**, crea un token fine-grained en GitHub → Settings → Developer settings → Personal
   access tokens → Fine-grained tokens. Limítalo al repositorio `tobaal123/FiveQuestions`, con
   **Contents: Read and write** y **Workflows: Read and write**, y un vencimiento razonable. Workflows hace falta
   porque cada copia lleva también los archivos de `.github/workflows`, y sin ese permiso GitHub rechaza el push.
2. Guárdalo en este repositorio en Settings → Secrets and variables → Actions → New repository secret, con el
   nombre `TOBAAL123_TOKEN`.

Las variables de la API (`DATABASE_URL`, `P4_ENCRYPTION_KEY` y `API_CORS_ORIGINS` con las dos direcciones de la
web) viven en Render, y `NEXT_PUBLIC_API_URL` vive en Vercel. Ninguna va en el repositorio (HD-VT-SEC-001).

## Servidor propio con Docker Compose

Alternativa: ViajaTú en un solo servidor con Docker Compose y Caddy como proxy inverso con TLS (arc42 §7, RNF-12,
#40). Queda probado y documentado aquí por si se deja de usar Render y Vercel, y desplegar requiere la aprobación
del dueño (HD-VT-GOV-001).

| Archivo | Qué hace |
|---|---|
| [`../compose.produccion.yml`](../compose.produccion.yml) | Agrega el proxy al stack de `compose.yaml` y deja la web, la API y la base sin puertos publicados. |
| [`Caddyfile`](Caddyfile) | TLS automático, HTTP solo para redirigir a HTTPS, HSTS, y `/api` y `/health` hacia la API en el mismo origen. |
| [`desplegar.sh`](desplegar.sh) | Despliega exactamente el último commit de `origin/main` y lo verifica. |
| [`verificar.sh`](verificar.sh) | Comprueba desde fuera: redirecciones a HTTPS, TLS válido, HSTS, web, API y base, y puertos internos cerrados. |

```text
Internet ──80/443──▶ proxy (Caddy) ──▶ web:3000   (red interna de Compose)
                                   └─▶ api:8000 ──▶ db:5432
```

## Servidor

- Linux con Docker y Compose 2.24 o superior, y el repositorio clonado (por ejemplo en `/opt/ViajaTu`).
- El DNS del dominio apunta al servidor, con 80 y 443 abiertos. En el firewall, nada más hacia afuera.
- Con 80 abierto, Caddy obtiene y renueva solo el certificado de Let's Encrypt, y por ese puerto únicamente redirige a
  HTTPS. Los certificados quedan en el volumen `certificados`.

## Secretos

`POSTGRES_PASSWORD` y `P4_ENCRYPTION_KEY` viven en el gestor de secretos de la plataforma, nunca en el repositorio
(HD-VT-SEC-001). La plataforma los deja en un archivo de entorno fuera del repositorio, solo legible por root (`600`),
junto con `POSTGRES_DB`, `POSTGRES_USER` y `DOMINIO`, que no son secretos:

```bash
# /etc/viajatu/entorno, escrito por el gestor de secretos de la plataforma
POSTGRES_DB=…
POSTGRES_USER=…
POSTGRES_PASSWORD=…
P4_ENCRYPTION_KEY=…
DOMINIO=viajatu.cl
```

Compose interpola esas variables en **cada** orden, también en `exec` y en los respaldos. Por eso todas las órdenes de
abajo usan la misma `COMPOSE`, que le pasa ese archivo a Compose. `cron` corre con un entorno vacío y sin ella no
podría respaldar:

```bash
export COMPOSE="docker compose --env-file /etc/viajatu/entorno -f compose.yaml -f infra/compose.produccion.yml"
```

La clave de P4 se respalda aparte de los respaldos de la base ([`../respaldos`](../respaldos/README.md)). Las variables
del LLM (`LLM_*`) todavía no llegan a la API: se agregan con su adaptador real, en #68.

## Desplegar

```bash
DOMINIO=viajatu.cl infra/produccion/desplegar.sh
```

1. Se niega a desplegar un árbol con cambios sin commitear.
2. Trae `origin/main` y lo deja tal cual: lo desplegado es siempre un commit de `main`, y el servidor queda en ese
   commit con HEAD desacoplado.
3. Construye las imágenes de ese commit y levanta el stack hasta que todos los servicios estén sanos. La API aplica
   las migraciones al arrancar. Caddy recarga su configuración, por si el proxy no se recreó.
4. Corre `verificar.sh` contra el dominio.

En el primer despliegue se carga el catálogo, una sola vez:

```bash
$COMPOSE exec -T api viajatu-catalogo cargar datos/catalogo_valdivia_sernatur.json
```

Respaldos diarios con el stack de producción, como en [`../respaldos`](../respaldos/README.md):

```cron
17 4 * * * cd /opt/ViajaTu && COMPOSE="docker compose --env-file /etc/viajatu/entorno -f compose.yaml -f infra/compose.produccion.yml" RESPALDOS_DIR=/mnt/respaldos/viajatu infra/respaldos/respaldar.sh >> /var/log/viajatu-respaldos.log 2>&1
```

Para volver a una versión anterior: `DESPLEGAR_REF=<commit> DOMINIO=… infra/produccion/desplegar.sh`. Solo sirve con
commits que ya tengan este despliegue (`infra/compose.produccion.yml`); el script lo comprueba antes del checkout. Las
migraciones no se deshacen solas: si la versión nueva cambió el esquema, primero se restaura el respaldo previo al
despliegue.

## Verificar

`verificar.sh` comprueba desde fuera lo que pide #40:

- que por HTTP solo haya una redirección a HTTPS;
- el certificado, HSTS, la web en `es-CL`, la API y la base;
- que 3000, 8000, 5432 y la administración de Caddy (2019) no acepten conexiones TCP.

En el primer despliegue espera hasta un minuto a que Let's Encrypt emita el certificado. `/health` queda público a
propósito: dice si la API y la base responden, sin más detalle.

El flujo completo se prueba con los e2e contra el entorno desplegado, sin levantar nada local. Los e2e crean perfiles e
itinerarios de prueba, así que se corren contra staging, o contra producción antes de abrirla al público:

```bash
cd apps/web && E2E_MODO=desplegado E2E_BASE_URL=https://viajatu.cl npm run e2e
```

## Ensayo local

Con `DOMINIO=localhost`, Caddy firma con su CA interna y `desplegar.sh` verifica contra ella. Sirve para ensayar el
despliegue completo en una máquina sin publicar nada. Los e2e necesitan entonces `E2E_IGNORAR_TLS=1`, porque el
navegador no conoce esa CA.

### Evidencia del ensayo

| Fecha | Commit | Entorno | Resultado |
|---|---|---|---|
| 6-nov-2026 | `cb8d6f0` (rama de #40) | Clon limpio en una máquina local, `DOMINIO=localhost`, secretos como variables de entorno y sin `.env` | `desplegar.sh` en 29 s, con `verificar.sh` correcto y 18 de 18 e2e en modo desplegado |
| 6-nov-2026 | `037b36f` (rama de #40, tras la revisión) | Redespliegue sobre el mismo clon | `verificar.sh` correcto con la prueba TCP de 3000, 8000, 5432 y 2019, la configuración nueva de Caddy activa (`X-Frame-Options`) y 18 de 18 e2e |

- `verificar.sh` comprobó que `http://localhost/` y `/api/v1/cuestionario` respondían `308` hacia HTTPS, que `/health`
  respondía con TLS válido y la base conectada, que había HSTS, que la web estaba en `es-CL`, que la API respondía en
  el mismo origen y que 3000, 8000 y 5432 no respondían.
- Solo el proxy publicaba puertos (80 y 443). `respaldar.sh`, con `COMPOSE` apuntando al stack de producción, dejó su
  respaldo con permisos `600`.
- `DESPLEGAR_REF` hacia un commit sin este despliegue se rechazó antes del checkout, y el servidor quedó en su commit.
- Si se pasa a un servidor propio: repetir lo mismo con el dominio real y su certificado de Let's Encrypt.
