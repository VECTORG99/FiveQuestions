# Respaldos y restauración

Respaldo diario de la base (RNF-07) y restauración en menos de 24 horas (RNF-08, Q10), probada con un simulacro (#39).
Mientras el dueño no elija plataforma ([#37](https://github.com/VECTORG99/FiveQuestions/issues/37)), el MVP corre en
local y los respaldos van a una carpeta fuera del volumen de la base.

| Script | Qué hace |
|---|---|
| [`respaldar.sh`](respaldar.sh) | Vuelca la base con `pg_dump` (formato custom) a `RESPALDOS_DIR`, con fecha y suma SHA-256, y borra los de más de `RESPALDOS_DIAS` días (14 por defecto). |
| [`restaurar.sh`](restaurar.sh) | Verifica la suma, detiene la API, reemplaza la base en una sola transacción y vuelve a levantar la API. |
| [`simulacro.sh`](simulacro.sh) | Prueba de punta a punta: perfil con P4 e itinerario, respaldo, base borrada, restauración medida y comparación. |

Los tres usan el stack de Compose de la raíz y aceptan `COMPOSE` para otra orden (`podman compose`, o una con `-f`).
`pg_dump` y `pg_restore` corren dentro del contenedor `db`, con la misma versión que el servidor.

## Respaldo diario

`RESPALDOS_DIR` es una carpeta en almacenamiento externo: otro disco, o un montaje remoto (NFS, o un bucket montado).
Nunca el volumen de la base, porque un respaldo en el mismo disco se pierde con él. Con `cron` en el servidor:

```cron
# Todos los días a las 04:17 (hora del servidor), con 14 días de retención.
17 4 * * * RESPALDOS_DIR=/mnt/respaldos/fivequestions /opt/FiveQuestions/infra/respaldos/respaldar.sh >> /var/log/fivequestions-respaldos.log 2>&1
```

Cada respaldo es `fivequestions-<fecha UTC>.dump` con su `.sha256`. Un volcado que falla a medias no queda con el
nombre final.

## P4 dentro del respaldo

P4 va cifrada por campo (ADR-03): en el respaldo solo aparece el texto cifrado de `perfil_version.p4_cifrado`. La clave
(`P4_ENCRYPTION_KEY`) no está en la base y, por lo tanto, tampoco en el respaldo (HD-FQ-PRIV-001). Se guarda aparte, en
el gestor de secretos de la plataforma: un respaldo sin su clave no deja leer P4, y una clave perdida deja ilegible la
P4 de todos los respaldos.

## Restaurar

```bash
infra/respaldos/restaurar.sh /mnt/respaldos/fivequestions/fivequestions-20261106T041700Z.dump
```

La API debe tener la misma `P4_ENCRYPTION_KEY` que cuando se hizo el respaldo. Si el disco de la base se perdió, se
levanta el stack con una base vacía (`docker compose up -d --wait`) y se restaura sobre ella: el respaldo trae el
catálogo, los perfiles, los itinerarios y la versión de las migraciones.

## Simulacro

`simulacro.sh` **borra la base del stack local**, por eso pide `--confirmo-borrar-la-base`. Necesita el stack levantado
con el catálogo cargado, `curl` y `python3`:

```bash
docker compose up -d --build --wait
docker compose exec -T api fq-catalogo cargar datos/catalogo_valdivia_sernatur.json
infra/respaldos/simulacro.sh --confirmo-borrar-la-base
```

### Evidencia

| Fecha | Entorno | Datos | Respaldo | Restauración | Resultado |
|---|---|---|---|---|---|
| 6-nov-2026 | Compose local, PostgreSQL 17.11 | Catálogo SERNATUR (40 servicios) y un perfil con P4 (alergia al gluten) y su itinerario | 20 KB | 7,1 s | Correcto |

En ese simulacro, la tabla de respuestas del respaldo traía el perfil sin «alergia» ni «gluten» en claro. Con la base
borrada, el perfil respondía `404`. Tras restaurar, el perfil (P4 incluida) y el itinerario leídos con el token del
dueño eran idénticos a los de antes. Muy por debajo de las 24 horas de RNF-08.
