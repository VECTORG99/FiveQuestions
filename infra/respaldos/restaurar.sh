#!/usr/bin/env bash
# Restauración de la base de FiveQuestions (#39, RNF-08): reemplaza la base por la de un respaldo de respaldar.sh.
#
#   infra/respaldos/restaurar.sh /mnt/respaldos/fivequestions/fivequestions-20261106T041700Z.dump
#
# Antes de tocar la base verifica la suma SHA-256 que respaldar.sh deja junto al respaldo; sin ella no restaura,
# salvo con --sin-verificar. Detiene la API mientras restaura, para que nadie escriba a medias, y la vuelve a levantar.
# La restauración corre en una sola transacción: si falla, la base queda como estaba y la API vuelve a levantarse. La
# API debe arrancar con la misma P4_ENCRYPTION_KEY que tenía cuando se hizo el respaldo; sin ella, P4 queda ilegible.
#
# Variables: COMPOSE, la orden de Compose, por defecto «docker compose». Las rutas de -f se leen desde la raíz del
# repositorio.
set -euo pipefail

uso="Uso: restaurar.sh <respaldo .dump> [--sin-verificar]"
archivo="${1:?$uso}"
sin_verificar="${2:-}"
[[ -z "$sin_verificar" || "$sin_verificar" == "--sin-verificar" ]] || { echo "$uso" >&2; exit 2; }
[[ -f "$archivo" ]] || { echo "No existe el respaldo: $archivo" >&2; exit 2; }
archivo="$(cd "$(dirname "$archivo")" && pwd)/$(basename "$archivo")"
read -r -a compose <<< "${COMPOSE:-docker compose}"
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

suma() { # sha256sum en Linux, shasum en macOS
  if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}

if [[ -f "$archivo.sha256" ]]; then
  if [[ "$(suma "$archivo")" != "$(cut -d' ' -f1 < "$archivo.sha256")" ]]; then
    echo "La suma SHA-256 no coincide: el respaldo está dañado y no se restaura." >&2
    exit 1
  fi
elif [[ "$sin_verificar" != "--sin-verificar" ]]; then
  echo "No hay suma SHA-256 junto al respaldo. Para restaurarlo igual: $0 $archivo --sin-verificar" >&2
  exit 1
fi

cd "$raiz" # Compose lee compose.yaml y .env desde la raíz del repositorio
restaurada=0
al_salir() {
  local estado=$?
  if ((estado == 0)); then
    return
  fi
  if ((restaurada)); then
    echo "La base se restauró, pero la API no quedó sana. Revisa «${compose[*]} logs api»: si el respaldo viene de" \
      "una versión más nueva del código, sus migraciones no corren con esta; despliega esa versión." >&2
  else
    echo "La restauración falló y la base quedó como estaba. Se vuelve a levantar la API." >&2
    "${compose[@]}" up -d --wait api || echo "La API no pudo levantarse: revisa «${compose[*]} logs api»." >&2
  fi
}
trap al_salir EXIT

"${compose[@]}" stop api
# Las comillas simples son a propósito: las variables se expanden dentro del contenedor db, no aquí.
# shellcheck disable=SC2016
"${compose[@]}" exec -T db sh -c \
  'pg_restore --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges \
     --single-transaction --exit-on-error' \
  < "$archivo"
restaurada=1
"${compose[@]}" up -d --wait api
echo "Base restaurada desde $(basename "$archivo")."
