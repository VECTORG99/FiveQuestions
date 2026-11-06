#!/usr/bin/env bash
# Respaldo de la base de FiveQuestions (#39, RNF-07): un volcado de PostgreSQL con fecha y suma SHA-256.
#
#   RESPALDOS_DIR=/mnt/respaldos/fivequestions infra/respaldos/respaldar.sh
#
# Variables:
#   RESPALDOS_DIR   obligatoria: carpeta en almacenamiento externo (otro disco o un montaje remoto), nunca el volumen
#                   de la base.
#   RESPALDOS_DIAS  días que se guardan los respaldos; 14 por defecto.
#   COMPOSE         la orden de Compose, por defecto «docker compose»; por ejemplo, «podman compose» o una con -f.
#
# pg_dump corre dentro del contenedor db, así que tiene la misma versión que el servidor. P4 queda cifrada en el
# volcado, y su clave (P4_ENCRYPTION_KEY) no está en la base: el respaldo no la contiene y se guarda aparte.
# Imprime la ruta del respaldo creado.
set -euo pipefail

destino="${RESPALDOS_DIR:?Define RESPALDOS_DIR: la carpeta donde quedan los respaldos}"
dias="${RESPALDOS_DIAS:-14}"
[[ "$dias" =~ ^[0-9]+$ ]] || { echo "RESPALDOS_DIAS debe ser un número de días" >&2; exit 2; }
read -r -a compose <<< "${COMPOSE:-docker compose}"
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

mkdir -p "$destino"
destino="$(cd "$destino" && pwd)"
nombre="fivequestions-$(date -u +%Y%m%dT%H%M%SZ).dump"
parcial="$destino/.$nombre.parcial"
trap 'rm -f "$parcial"' EXIT

cd "$raiz" # Compose lee compose.yaml y .env desde la raíz del repositorio
# Las comillas simples son a propósito: las variables se expanden dentro del contenedor db, no aquí.
# shellcheck disable=SC2016
"${compose[@]}" exec -T db sh -c \
  'pg_dump --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --format=custom --no-owner --no-privileges' \
  > "$parcial"
mv "$parcial" "$destino/$nombre" # un volcado a medias nunca queda con el nombre final
(cd "$destino" && sha256sum "$nombre" > "$nombre.sha256")

# Retención: se borran los respaldos, y sus sumas, de más de RESPALDOS_DIAS días.
find "$destino" -maxdepth 1 -type f -name 'fivequestions-*.dump*' -mtime +"$dias" -delete

echo "$destino/$nombre"
