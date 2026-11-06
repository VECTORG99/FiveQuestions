#!/usr/bin/env bash
# Restauración de la base de FiveQuestions (#39, RNF-08): reemplaza la base por la de un respaldo de respaldar.sh.
#
#   infra/respaldos/restaurar.sh /mnt/respaldos/fivequestions/fivequestions-20261106T040000Z.dump
#
# Antes de tocar la base verifica la suma SHA-256 del respaldo, si está junto a él. Detiene la API mientras restaura,
# para que nadie escriba a medias, y la vuelve a levantar al terminar. La restauración corre en una sola transacción:
# si algo falla, la base queda como estaba. La API debe arrancar con la misma P4_ENCRYPTION_KEY que tenía cuando se
# hizo el respaldo; sin ella, P4 queda ilegible.
#
# Variables: COMPOSE, la orden de Compose, por defecto «docker compose».
set -euo pipefail

archivo="${1:?Uso: restaurar.sh <respaldo .dump>}"
[[ -f "$archivo" ]] || { echo "No existe el respaldo: $archivo" >&2; exit 2; }
archivo="$(cd "$(dirname "$archivo")" && pwd)/$(basename "$archivo")"
read -r -a compose <<< "${COMPOSE:-docker compose}"
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [[ -f "$archivo.sha256" ]]; then
  (cd "$(dirname "$archivo")" && sha256sum --check --quiet "$(basename "$archivo").sha256") \
    || { echo "La suma SHA-256 no coincide: el respaldo está dañado y no se restaura." >&2; exit 1; }
else
  echo "Aviso: no hay suma SHA-256 junto al respaldo; se restaura sin verificarlo." >&2
fi

cd "$raiz" # Compose lee compose.yaml y .env desde la raíz del repositorio
"${compose[@]}" stop api
# Las comillas simples son a propósito: las variables se expanden dentro del contenedor db, no aquí.
# shellcheck disable=SC2016
"${compose[@]}" exec -T db sh -c \
  'pg_restore --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges \
     --single-transaction --exit-on-error' \
  < "$archivo"
"${compose[@]}" up -d --wait api
echo "Base restaurada desde $(basename "$archivo")."
