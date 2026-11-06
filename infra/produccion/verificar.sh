#!/usr/bin/env bash
# Verificación del despliegue (#40): comprueba desde fuera lo que exige RNF-12 en un entorno desplegado.
#
#   infra/produccion/verificar.sh fivequestions.cl
#   infra/produccion/verificar.sh localhost --ca caddy-local.crt   # ensayo local, con la CA interna de Caddy
#
#   - Por HTTP plano solo hay una redirección permanente a HTTPS, en la raíz y en la API.
#   - Por HTTPS, con un certificado válido, responden la web (es-CL), la API y /health con la base conectada.
#   - Las respuestas llevan HSTS.
#   - Los puertos internos (web 3000, api 8000, db 5432) y la administración de Caddy (2019) no aceptan conexiones
#     desde fuera. Se prueba la conexión TCP, porque PostgreSQL no habla HTTP.
#
# El primer pedido por HTTPS se reintenta hasta un minuto: en el primer despliegue, Let's Encrypt puede tardar en
# emitir el certificado. Sale con 0 si todo se cumple y con 1 al primer incumplimiento.
set -euo pipefail

dominio="${1:?Uso: verificar.sh <dominio> [--ca archivo.crt]}"
tls=()
if [[ "${2:-}" == "--ca" ]]; then
  tls=(--cacert "${3:?Falta el archivo de la CA}")
fi

bien() { echo "ok  $*"; }
acepta_conexiones() { timeout 3 bash -c ": > /dev/tcp/$1/$2" 2> /dev/null; }
falla() {
  echo "FALLA  $*" >&2
  exit 1
}

for ruta in / /api/v1/cuestionario; do
  read -r codigo destino < <(curl -sS -o /dev/null -w '%{http_code} %{redirect_url}\n' "http://$dominio$ruta")
  [[ "$codigo" =~ ^30[18]$ && "$destino" == "https://$dominio$ruta" ]] \
    || falla "http://$dominio$ruta responde $codigo $destino, y debía redirigir de forma permanente a HTTPS"
  bien "http://$dominio$ruta redirige a $destino ($codigo)"
done

salud=""
for _ in $(seq 30); do
  if salud="$(curl -fsS "${tls[@]}" "https://$dominio/health" 2> /dev/null)"; then
    break
  fi
  sleep 2
done
[[ -n "$salud" ]] || falla "https://$dominio/health no responde con TLS válido después de un minuto"
grep -q '"base_de_datos":"ok"' <<< "$salud" || falla "/health no reporta la base conectada: $salud"
bien "https://$dominio/health con TLS válido y la base conectada"

cabeceras="$(curl -fsS -D - -o /dev/null "${tls[@]}" "https://$dominio/")" || falla "la web no responde por HTTPS"
grep -qi '^strict-transport-security: max-age=[1-9]' <<< "$cabeceras" || falla "la web no envía HSTS"
bien "la web envía HSTS"
pagina="$(curl -fsS "${tls[@]}" "https://$dominio/")" || falla "la web no responde por HTTPS"
grep -q 'lang="es-CL"' <<< "$pagina" || falla "la web no sirve la página en es-CL"
bien "la web responde por HTTPS en es-CL"
curl -fsS -o /dev/null "${tls[@]}" "https://$dominio/api/v1/cuestionario" || falla "la API no responde en el mismo origen"
bien "la API responde en https://$dominio/api/v1"

for puerto in 3000 8000 5432 2019; do
  if acepta_conexiones "$dominio" "$puerto"; then
    falla "el puerto interno $puerto acepta conexiones desde fuera"
  fi
  bien "el puerto interno $puerto no acepta conexiones desde fuera"
done

echo "Despliegue verificado en https://$dominio"
