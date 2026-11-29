# Respaldos y restauración

Respaldo diario de la base (RNF-07) y restauración en menos de 24 horas (RNF-08, Q10), probada con un simulacro (#39).
Estos scripts respaldan la base del stack de Compose (local o servidor propio), en una carpeta fuera del volumen de la
base. En producción la base está en Neon, que guarda su propio historial para restaurar; la retención depende del plan
contratado ([produccion](../produccion/README.md)).

| Archivo | Qué hace |
|---|---|
| [`respaldar.sh`](respaldar.sh) | Vuelca la base con `pg_dump` (formato custom) a `RESPALDOS_DIR`, con fecha UTC y suma SHA-256. Comprueba que `pg_restore` pueda leer el volcado y que traiga las respuestas de los perfiles, y borra los de más de `RESPALDOS_DIAS` días (14 por defecto). |
| [`restaurar.sh`](restaurar.sh) | Verifica la suma, detiene la API, reemplaza la base en una sola transacción y vuelve a levantar la API. |
| [`verificar_p4.py`](verificar_p4.py) | Comprueba que P4 esté cifrada dentro de un respaldo, con un control negativo (`--autoprueba`). |
| [`simulacro.sh`](simulacro.sh) | Prueba de punta a punta: perfil con P4 e itinerario, respaldo, base borrada, restauración medida y comparación. |

Los scripts usan el stack de Compose de la raíz y aceptan `COMPOSE` para otra orden, por ejemplo `podman compose` o una
con `-f`. Las rutas de `-f` se leen desde la raíz del repositorio. `pg_dump` y `pg_restore` corren dentro del contenedor
`db`, con la misma versión que el servidor. Funcionan en Linux y macOS.

## Respaldo diario

`RESPALDOS_DIR` es una carpeta en almacenamiento externo: otro disco, o un montaje remoto (NFS o un bucket montado).
Nunca el volumen de la base, porque un respaldo en el mismo disco se pierde con él. Si es un montaje, tiene que estar
montado: si no, `mkdir` crea la carpeta en el disco local. Con `cron` en el servidor:

```cron
# Todos los días a las 04:17 (hora del servidor), con 14 días de retención.
17 4 * * * RESPALDOS_DIR=/mnt/respaldos/viajatu /opt/ViajaTu/infra/respaldos/respaldar.sh >> /var/log/viajatu-respaldos.log 2>&1
```

- Cada respaldo es `viajatu-<fecha UTC>.dump` con su `.sha256`, solo legibles por quien los crea (`umask 077`).
- Un volcado que falla a medias, que `pg_restore` no puede leer o que no trae `perfil_version`, nunca queda con el
  nombre final.
- La retención se cuenta por la fecha de modificación: si una copia al almacenamiento externo la cambia, cambia también
  qué se borra.
- `cron` solo deja el error en el log. Conviene vigilar que el respaldo más nuevo tenga menos de un día, por ejemplo
  con `find "$RESPALDOS_DIR" -name 'viajatu-*.dump' -mtime -1 | grep -q .` en el monitoreo de la plataforma.

## P4 dentro del respaldo

P4 va cifrada por campo (ADR-03). En el respaldo solo aparece en `perfil_version.p4_cifrado`, como un `bytea` con el
formato del cifrador de la API: versión de clave, nonce y etiqueta de AES-GCM. La clave (`P4_ENCRYPTION_KEY`) no está
en la base y, por lo tanto, tampoco en el respaldo (HD-VT-PRIV-001). Se guarda aparte, en el gestor de secretos de la
plataforma: un respaldo sin su clave no deja leer P4, y una clave perdida deja ilegible la P4 de todos los respaldos.

`verificar_p4.py` lo comprueba sobre el volcado. Decodifica cada `p4_cifrado`, porque el volcado escribe los `bytea` en
hexadecimal y buscar el texto sin decodificar no encontraría nada. Exige el formato del cifrado y que ni los bytes ni
los demás campos de la fila traigan P4 en claro. `--autoprueba` verifica que el propio verificador rechace P4 en claro.

## Restaurar

```bash
infra/respaldos/restaurar.sh /mnt/respaldos/viajatu/viajatu-20261106T041700Z.dump
```

- La API debe tener la misma `P4_ENCRYPTION_KEY` que cuando se hizo el respaldo.
- Sin el `.sha256` junto al respaldo, no restaura salvo con `--sin-verificar`.
- Si `pg_restore` falla, la transacción deja la base como estaba y la API vuelve a levantarse.
- Si la API no queda sana después de restaurar, lo más probable es que el respaldo venga de una versión más nueva del
  código, cuyas migraciones no corren con esta: hay que desplegar esa versión.
- Si el disco de la base se perdió, se levanta el stack con una base vacía (`docker compose up -d --wait`) y se
  restaura sobre ella. El respaldo trae el catálogo, los perfiles, los itinerarios y la versión de las migraciones.

## Simulacro

`simulacro.sh` **borra la base del stack local**, por eso pide `--confirmo-borrar-la-base`. El respaldo queda en
`RESPALDOS_DIR` (por defecto `~/viajatu-respaldos`). Si algo falla después de borrar la base, el script dice cómo
recuperarla con `restaurar.sh`. Necesita el stack levantado con el catálogo cargado, `curl` y `python3`:

```bash
docker compose up -d --build --wait
docker compose exec -T api viajatu-catalogo cargar datos/catalogo_valdivia_sernatur.json
infra/respaldos/simulacro.sh --confirmo-borrar-la-base
```

### Evidencia

| Fecha | Entorno | Datos | Respaldo | Restauración | Recuperación completa | Resultado |
|---|---|---|---|---|---|---|
| 6-nov-2026 | Compose local, PostgreSQL 17.11 | Catálogo SERNATUR (40 servicios), perfiles de prueba con P4 y sus itinerarios | 17 KB | 7,1 s | 25,5 s | Correcto |

- La restauración mide solo `restaurar.sh`. La recuperación completa mide además bajar el stack, borrar el volumen y
  levantarlo con una base vacía.
- `verificar_p4.py` aceptó el respaldo, con P4 cifrada en cada fila, y su autoprueba rechazó P4 en claro.
- Con la base borrada, el perfil respondía `404`. Tras restaurar, el perfil (P4 incluida) y el itinerario, leídos con
  el token del dueño, eran idénticos a los de antes.
- También se probó que una suma dañada impide restaurar, que un respaldo ilegible deja la base intacta y la API sana, y
  que la retención borra solo los respaldos viejos.
- Son pocos datos: los tiempos no se extrapolan a una base grande, pero quedan muy por debajo de las 24 horas de
  RNF-08. Conviene repetir el simulacro con datos de producción cuando exista la plataforma.
