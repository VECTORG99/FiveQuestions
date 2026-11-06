#!/usr/bin/env bash
# Respaldo de la base de FiveQuestions (#39, RNF-07): un volcado de PostgreSQL con fecha y suma SHA-256.
#
#   RESPALDOS_DIR=/mnt/respaldos/fivequestions infra/respaldos/respaldar.sh
#
# Variables:
#   RESPALDOS_DIR   obligatoria: carpeta en almacenamiento externo (otro disco o un montaje remoto), nunca el volumen
#                   de la base. Si es un montaje, debe estar montado: si no, mkdir la crea en el disco local.
#   RESPALDOS_DIAS  días que se guardan los respaldos; 14 por defecto. Se cuentan por la fecha de modificación.
#   COMPOSE         la orden de Compose, por defecto «docker compose»; por ejemplo, «podman compose» o una con -f.
#                   Las rutas de -f se leen desde la raíz del repositorio.
#
# pg_dump corre dentro del contenedor db, así que tiene la misma versión que el servidor. P4 queda cifrada en el
# volcado, y su clave (P4_ENCRYPTION_KEY) no está en la base: el respaldo no la contiene y se guarda aparte. Un volcado
# que pg_restore no puede leer, o que no trae las respuestas de los perfiles, no cuenta como respaldo.
# Imprime la ruta del respaldo creado.
set -euo pipefail
umask 077 # el respaldo trae datos personales, P4 cifrada incluida: solo lo lee quien lo crea

destino="${RESPALDOS_DIR:?Define RESPALDOS_DIR: la carpeta donde quedan los respaldos}"
dias="${RESPALDOS_DIAS:-14}"
[[ "$dias" =~ ^[0-9]+$ ]] || { echo "RESPALDOS_DIAS debe ser un número de días" >&2; exit 2; }
read -r -a compose <<< "${COMPOSE:-docker compose}"
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

suma() { # sha256sum en Linux, shasum en macOS
  if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}

mkdir -p "$destino"
destino="$(cd "$destino" && pwd)"
nombre="fivequestions-$(date -u +%Y%m%dT%H%M%SZ).dump"
if [[ -e "$destino/$nombre" ]]; then
  echo "Ya existe $nombre: espera un segundo y vuelve a correrlo." >&2
  exit 1
fi
parcial="$destino/.$nombre.parcial"
trap 'rm -f "$parcial" "$parcial.sha256"' EXIT

cd "$raiz" # Compose lee compose.yaml y .env desde la raíz del repositorio
# Las comillas simples son a propósito: las variables se expanden dentro del contenedor db, no aquí.
# shellcheck disable=SC2016
"${compose[@]}" exec -T db sh -c \
  'pg_dump --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --format=custom --no-owner --no-privileges' \
  > "$parcial"

if ! contenido="$("${compose[@]}" exec -T db pg_restore --list < "$parcial")"; then
  echo "pg_restore no puede leer el volcado: no se guarda como respaldo." >&2
  exit 1
fi
if ! grep -q "TABLE DATA public perfil_version " <<< "$contenido"; then
  echo "El volcado no trae las respuestas de los perfiles: no se guarda como respaldo." >&2
  exit 1
fi

# La suma llega antes que el volcado: un .dump con su nombre final siempre tiene su .sha256.
printf '%s  %s\n' "$(suma "$parcial")" "$nombre" > "$parcial.sha256"
mv "$parcial.sha256" "$destino/$nombre.sha256"
mv "$parcial" "$destino/$nombre"

# Retención: se borran los respaldos, sus sumas y los volcados a medias de más de RESPALDOS_DIAS días.
find "$destino" -maxdepth 1 -type f \
  \( -name 'fivequestions-*.dump' -o -name 'fivequestions-*.dump.sha256' -o -name '.fivequestions-*.parcial*' \) \
  -mtime +"$dias" -delete

echo "$destino/$nombre"
