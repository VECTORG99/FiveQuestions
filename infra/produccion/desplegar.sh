#!/usr/bin/env bash
# Despliegue reproducible desde main (#40): construye y levanta exactamente el último commit de origin/main, y verifica
# el resultado con verificar.sh.
#
#   DOMINIO=fivequestions.cl infra/produccion/desplegar.sh
#
# Variables:
#   DOMINIO          obligatoria: el nombre del sitio. Su DNS debe apuntar a este servidor, con 80 y 443 abiertos.
#   DESPLEGAR_REF    qué desplegar; origin/main por defecto. Otro valor sirve para ensayar en staging.
#   COMPOSE          la orden de Compose; por defecto, compose.yaml con infra/compose.produccion.yml.
#
# Con DOMINIO=localhost es un ensayo local: Caddy firma con su CA interna y la verificación confía en ella.
#
# Los secretos (POSTGRES_PASSWORD, P4_ENCRYPTION_KEY) llegan como variables de entorno desde el gestor de secretos de
# la plataforma, o en un archivo fuera del repositorio con --env-file en COMPOSE. Nunca se commitean.
set -euo pipefail

# Todo va en una función: bash la lee completa antes de ejecutarla, así que el checkout de otro commit no cambia
# este script a mitad de camino.
desplegar() {
  dominio="${DOMINIO:?Define DOMINIO, el nombre del sitio}"
  ref="${DESPLEGAR_REF:-origin/main}"
  read -r -a compose <<< "${COMPOSE:-docker compose -f compose.yaml -f infra/compose.produccion.yml}"
  aqui="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  raiz="$(cd "$aqui/../.." && pwd)"
  cd "$raiz"

  if [[ -n "$(git status --porcelain)" ]]; then
    echo "Hay cambios sin commitear: se despliega un commit tal cual, no un árbol modificado." >&2
    exit 1
  fi
  git fetch --quiet origin
  git checkout --quiet --detach "$ref"
  commit="$(git rev-parse --short HEAD)"
  echo "Desplegando $commit ($ref) en https://$dominio"

  "${compose[@]}" up -d --build --remove-orphans --wait --wait-timeout 300

  verificacion=("$dominio")
  if [[ "$dominio" == localhost ]]; then
    ca="$(mktemp)"
    trap 'rm -f "$ca"' EXIT
    "${compose[@]}" exec -T proxy cat /data/caddy/pki/authorities/local/root.crt > "$ca"
    verificacion+=(--ca "$ca")
  fi
  "$raiz/infra/produccion/verificar.sh" "${verificacion[@]}"
  echo "Desplegado $commit en https://$dominio"
}

desplegar "$@"
exit
