# Despliegue

Despliegue de FiveQuestions en un solo servidor con Docker Compose y Caddy como proxy inverso con TLS (arc42 §7,
RNF-12, #40). Queda listo para la plataforma que elija el dueño
([#37](https://github.com/VECTORG99/FiveQuestions/issues/37)): mientras no la elija, el MVP no se publica, y desplegar
requiere su aprobación (HD-FQ-GOV-001).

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

- Linux con Docker y Compose 2.24 o superior, y el repositorio clonado (por ejemplo en `/opt/FiveQuestions`).
- El DNS del dominio apunta al servidor, con 80 y 443 abiertos. En el firewall, nada más hacia afuera.
- Con 80 abierto, Caddy obtiene y renueva solo el certificado de Let's Encrypt, y por ese puerto únicamente redirige a
  HTTPS. Los certificados quedan en el volumen `certificados`.

## Secretos

`POSTGRES_PASSWORD` y `P4_ENCRYPTION_KEY` viven en el gestor de secretos de la plataforma, nunca en el repositorio
(HD-FQ-SEC-001). Llegan a Compose como variables de entorno, junto con `POSTGRES_DB`, `POSTGRES_USER` y `DOMINIO`,
que no son secretos. Si la plataforma solo entrega un archivo, debe quedar fuera del repositorio, con permisos `600`,
y pasarse a Compose con `--env-file`, por ejemplo con
`COMPOSE="docker compose --env-file /etc/fivequestions/entorno -f compose.yaml -f infra/compose.produccion.yml"`.
La clave de P4 se respalda aparte de los respaldos de la base ([`../respaldos`](../respaldos/README.md)).

## Desplegar

```bash
DOMINIO=fivequestions.cl infra/produccion/desplegar.sh
```

1. Se niega a desplegar un árbol con cambios sin commitear.
2. Trae `origin/main` y lo deja tal cual (`git checkout --detach`): lo desplegado es siempre un commit de `main`.
3. Construye las imágenes de ese commit y levanta el stack hasta que todos los servicios estén sanos. La API aplica
   las migraciones al arrancar.
4. Corre `verificar.sh` contra el dominio.

En el primer despliegue se carga el catálogo, una sola vez:

```bash
docker compose -f compose.yaml -f infra/compose.produccion.yml exec -T api fq-catalogo cargar datos/catalogo_valdivia_sernatur.json
```

Respaldos diarios con el stack de producción, como en [`../respaldos`](../respaldos/README.md):

```cron
17 4 * * * cd /opt/FiveQuestions && COMPOSE="docker compose -f compose.yaml -f infra/compose.produccion.yml" RESPALDOS_DIR=/mnt/respaldos/fivequestions infra/respaldos/respaldar.sh >> /var/log/fivequestions-respaldos.log 2>&1
```

Para volver a una versión anterior: `DESPLEGAR_REF=<commit> DOMINIO=… infra/produccion/desplegar.sh`. Las migraciones
no se deshacen solas: si la versión nueva cambió el esquema, primero se restaura el respaldo previo al despliegue.

## Verificar

`verificar.sh` comprueba lo que pide #40 desde fuera: que nada responda en HTTP plano salvo la redirección a HTTPS, el
certificado, HSTS, la web en `es-CL`, la API y la base, y que 3000, 8000 y 5432 no respondan. El flujo completo se
prueba con los e2e contra el entorno desplegado, sin levantar nada local:

```bash
cd apps/web && E2E_MODO=desplegado E2E_BASE_URL=https://fivequestions.cl npm run e2e
```

## Ensayo local

Con `DOMINIO=localhost`, Caddy firma con su CA interna y `desplegar.sh` verifica contra ella. Sirve para ensayar el
despliegue completo en una máquina sin publicar nada. Los e2e necesitan entonces `E2E_IGNORAR_TLS=1`, porque el
navegador no conoce esa CA.

### Evidencia del ensayo

| Fecha | Commit | Entorno | Resultado |
|---|---|---|---|
| 6-nov-2026 | `cb8d6f0` (rama de #40) | Clon limpio en una máquina local, `DOMINIO=localhost`, secretos como variables de entorno y sin `.env` | `desplegar.sh` en 29 s, con `verificar.sh` correcto y 18 de 18 e2e en modo desplegado |

- `verificar.sh` comprobó que `http://localhost/` y `/api/v1/cuestionario` respondían `308` hacia HTTPS, que `/health`
  respondía con TLS válido y la base conectada, que había HSTS, que la web estaba en `es-CL`, que la API respondía en
  el mismo origen y que 3000, 8000 y 5432 no respondían.
- Solo el proxy publicaba puertos (80 y 443). `respaldar.sh`, con `COMPOSE` apuntando al stack de producción, dejó su
  respaldo con permisos `600`.
- Pendiente con la plataforma de #37: repetir lo mismo con el dominio real y su certificado de Let's Encrypt.
