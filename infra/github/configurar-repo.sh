#!/usr/bin/env bash
# Configura el repositorio en GitHub con gh CLI: etiquetas, milestones,
# opciones de merge y protección de main.
#
# Es idempotente: correrlo de nuevo corrige la deriva sin duplicar nada.
# No borra etiquetas ni milestones existentes. Nunca pide credenciales por
# terminal: usa la sesión de `gh auth` y corre con stdin cerrado.
#
# Uso: infra/github/configurar-repo.sh [etiquetas|milestones|opciones|proteccion|todo]
# Variable opcional: REPO (por defecto VECTORG99/FiveQuestions).
set -euo pipefail

for herramienta in gh jq; do
  command -v "$herramienta" >/dev/null || { echo "Falta $herramienta: instálalo antes de correr este script." >&2; exit 1; }
done

REPO="${REPO:-VECTORG99/FiveQuestions}"
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export GIT_TERMINAL_PROMPT=0 GH_PROMPT_DISABLED=1

etiquetas() {
  jq -c '.[]' "$DIR/etiquetas.json" | while read -r etiqueta; do
    gh label create "$(jq -r .name <<<"$etiqueta")" --repo "$REPO" --force \
      --color "$(jq -r .color <<<"$etiqueta")" \
      --description "$(jq -r .description <<<"$etiqueta")" </dev/null
  done
}

milestones() {
  local existentes
  existentes="$(gh api "repos/$REPO/milestones?state=all&per_page=100" </dev/null)"
  jq -c '.[]' "$DIR/milestones.json" | while read -r milestone; do
    local titulo descripcion numero
    titulo="$(jq -r .title <<<"$milestone")"
    descripcion="$(jq -r .description <<<"$milestone")"
    numero="$(jq -r --arg t "$titulo" '.[] | select(.title == $t) | .number' <<<"$existentes")"
    if [[ -n "$numero" ]]; then
      gh api -X PATCH "repos/$REPO/milestones/$numero" -f description="$descripcion" </dev/null >/dev/null
      echo "Milestone actualizado: $titulo"
    else
      gh api -X POST "repos/$REPO/milestones" -f title="$titulo" -f description="$descripcion" </dev/null >/dev/null
      echo "Milestone creado: $titulo"
    fi
  done
}

opciones() {
  # Solo squash: un commit por PR con el título del PR (Conventional Commits).
  # Sin auto-merge: el merge sigue HD-FQ-GOV-001. Sin wiki: la documentación vive en docs/.
  gh api -X PATCH "repos/$REPO" \
    -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
    -F allow_auto_merge=false -F delete_branch_on_merge=true -F allow_update_branch=true \
    -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=COMMIT_MESSAGES \
    -F has_wiki=false </dev/null >/dev/null
  echo "Opciones de merge aplicadas"
}

proteccion() {
  gh api -X PUT "repos/$REPO/branches/main/protection" \
    --input "$DIR/proteccion-main.json" </dev/null >/dev/null
  gh api "repos/$REPO/branches/main/protection" </dev/null | jq '{
    pr_obligatorio: (.required_pull_request_reviews != null),
    checks_requeridos: .required_status_checks.contexts,
    al_dia_con_main: .required_status_checks.strict,
    incluye_admins: .enforce_admins.enabled,
    force_push: .allow_force_pushes.enabled,
    borrado: .allow_deletions.enabled,
    conversaciones_resueltas: .required_conversation_resolution.enabled
  }'
}

case "${1:-todo}" in
  etiquetas) etiquetas ;;
  milestones) milestones ;;
  opciones) opciones ;;
  proteccion) proteccion ;;
  todo) etiquetas; milestones; opciones; proteccion ;;
  *) echo "Uso: $0 [etiquetas|milestones|opciones|proteccion|todo]" >&2; exit 2 ;;
esac
