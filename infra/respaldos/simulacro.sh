#!/usr/bin/env bash
# Simulacro de restauración (#39, RNF-08 y Q10): prueba de punta a punta que un respaldo real se restaura y que P4
# sigue cifrada dentro de él.
#
#   1. Con la API real, crea un perfil con P4 (alergia al gluten) y genera su itinerario.
#   2. Respalda la base con respaldar.sh y comprueba que la tabla de respuestas no trae P4 en claro.
#   3. Borra la base entera (el volumen de db) y levanta el stack con una base vacía.
#   4. Restaura el respaldo con restaurar.sh y mide cuánto tarda.
#   5. Con el token del perfil, el perfil y el itinerario deben ser los mismos de antes, P4 incluida.
#
# BORRA LA BASE DEL STACK LOCAL: por eso pide --confirmo-borrar-la-base. Necesita el stack levantado
# (docker compose up -d --wait), curl y python3. Variables: API_URL (por defecto http://127.0.0.1:8000) y COMPOSE.
set -euo pipefail

if [[ "${1:-}" != "--confirmo-borrar-la-base" ]]; then
  echo "Este simulacro borra la base del stack local. Para correrlo: $0 --confirmo-borrar-la-base" >&2
  exit 2
fi

aqui="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
raiz="$(cd "$aqui/../.." && pwd)"
api="${API_URL:-http://127.0.0.1:8000}"
read -r -a compose <<< "${COMPOSE:-docker compose}"
trabajo="$(mktemp -d)"
trap 'rm -rf "$trabajo"' EXIT
cd "$raiz"

paso() { printf '\n== %s\n' "$*"; }
falla() { echo "FALLA: $*" >&2; exit 1; }
json() { python3 -c "import json, sys; print(json.load(sys.stdin)$1)"; }

paso "1. Perfil con P4 e itinerario, con la API real"
perfil="$(curl -fsS -X POST "$api/api/v1/perfiles" -H 'Content-Type: application/json' -d '{
  "duracion": "2-dias", "p1": "dos-personas", "p2": "150000-a-400000", "p3": "comida-y-cerveza",
  "p4": "alergia-alimentaria", "alergenos": ["gluten"], "p5": "descansar", "consentimiento_salud": true}')"
id="$(json "['id']" <<< "$perfil")"
token="$(json "['token']" <<< "$perfil")"
autorizacion=(-H "Authorization: Bearer $token")
itinerario="$(curl -fsS -X POST "$api/api/v1/perfiles/$id/itinerarios" "${autorizacion[@]}" | json "['id']")"
curl -fsS "$api/api/v1/perfiles/$id" "${autorizacion[@]}" > "$trabajo/perfil-antes.json"
curl -fsS "$api/api/v1/itinerarios/$itinerario" "${autorizacion[@]}" > "$trabajo/itinerario-antes.json"
echo "perfil $id e itinerario $itinerario"

paso "2. Respaldo, y P4 cifrada dentro de él"
archivo="$(RESPALDOS_DIR="$trabajo/respaldos" "$aqui/respaldar.sh")"
echo "respaldo: $(basename "$archivo") ($(du -k "$archivo" | cut -f1) KB)"
"${compose[@]}" exec -T db pg_restore --data-only --table=perfil_version --file=- < "$archivo" > "$trabajo/respuestas.sql"
grep -q "$id" "$trabajo/respuestas.sql" || falla "el respaldo no trae las respuestas del perfil"
if grep -Eiq 'alergia|gluten' "$trabajo/respuestas.sql"; then
  falla "el respaldo trae P4 en claro"
fi
echo "las respuestas del perfil están en el respaldo, con P4 solo como texto cifrado"

paso "3. Se borra la base y el stack vuelve con una base vacía"
"${compose[@]}" down --volumes
"${compose[@]}" up -d --wait --wait-timeout 300
codigo="$(curl -s -o /dev/null -w '%{http_code}' "$api/api/v1/perfiles/$id" "${autorizacion[@]}")"
[[ "$codigo" == 404 ]] || falla "tras borrar la base, el perfil debería no existir (respondió $codigo)"
echo "el perfil ya no existe"

paso "4. Restauración"
inicio="$(date +%s.%N)"
"$aqui/restaurar.sh" "$archivo"
fin="$(date +%s.%N)"
segundos="$(python3 -c "print(f'{$fin - $inicio:.1f}')")"

paso "5. Perfil e itinerario iguales a los de antes, P4 incluida"
curl -fsS "$api/api/v1/perfiles/$id" "${autorizacion[@]}" > "$trabajo/perfil-despues.json"
curl -fsS "$api/api/v1/itinerarios/$itinerario" "${autorizacion[@]}" > "$trabajo/itinerario-despues.json"
for que in perfil itinerario; do
  python3 - "$trabajo/$que-antes.json" "$trabajo/$que-despues.json" <<'PY' || falla "el $que restaurado no es igual al de antes"
import json, sys
antes, despues = (json.load(open(ruta, encoding="utf-8")) for ruta in sys.argv[1:])
sys.exit(0 if antes == despues else 1)
PY
done
python3 - "$trabajo/perfil-despues.json" <<'PY' || falla "la P4 restaurada no es la que se guardó"
import json, sys
respuestas = json.load(open(sys.argv[1], encoding="utf-8"))["respuestas"]
sys.exit(0 if (respuestas["p4"], respuestas["alergenos"]) == ("alergia-alimentaria", ["gluten"]) else 1)
PY

paso "Resultado"
echo "Simulacro correcto: restauración en ${segundos} s; el perfil, su P4 y su itinerario volvieron intactos."
