#!/usr/bin/env python3
"""Revisa la forma de un PR contra las políticas HD-VT del harness A-Dev.

Evalúa título, cuerpo, rama, commits y diff del PR:
- HD-VT-FLOW-001: rama `tipo/N-descripcion`, título y commits en Conventional Commits,
  y `Closes #N` con el mismo número de la rama.
- HD-VT-ATTR-001: sin trailers Co-Authored-By de una IA, líneas «generado con <IA>»,
  enlaces a sesiones de agentes ni agentes como autores.
- HD-VT-SEC-001: sin archivos .env, claves ni secretos en las líneas agregadas, y
  .env.example solo con nombres de variables.
- HD-VT-GOV-001: avisa qué rutas exigen una revisión explícita antes del merge.
- Trazabilidad y plantilla (SHOULD): requerimientos citados y secciones del PR.

Las violaciones MUST hacen fallar el check; lo demás solo se informa. El resumen se
escribe en Markdown en la salida estándar y en GITHUB_STEP_SUMMARY si existe.

Uso en CI:  revisar_pr.py --evento "$GITHUB_EVENT_PATH" --base origin/main
Uso local:  revisar_pr.py --titulo "feat: ..." --cuerpo-archivo cuerpo.md --rama feat/12-algo --base origin/main
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

TIPOS = ("feat", "fix", "test", "docs", "chore", "refactor")
RE_RAMA = re.compile(rf"^(?:{'|'.join(TIPOS)})/(\d+)-[a-z0-9]+(?:-[a-z0-9]+)*$")
RE_CONVENCIONAL = re.compile(rf"^(?:{'|'.join(TIPOS)})(?:\([a-z0-9-]+\))?!?: \S")
RE_CIERRE = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)\b", re.I)
RE_TRAZA = re.compile(r"\b(?:RNF|RF|RD|RN)(?:-5Q)?-\d{2}\b|\bADR-\d{2}\b|\bQ\d{1,2}\b|\bHD-VT-[A-Z]+-\d{3}\b|\bINT-\d{2}\b|\bERR-\d{2}\b")
SECCIONES_PR = ("## Qué cambia", "## Cómo probarlo", "## Requerimientos")

IA = (r"\b(?:claude|anthropic|openai|chatgpt|gpt-?\d|copilot|codex|gemini|bard|cursor|devin|aider|"
      r"hermes|mimo|opencode|windsurf|codeium|tabnine|codewhisperer|amazon\s+q|"
      r"(?:an?|la|una)\s+(?:ai|ia)|inteligencia\s+artificial)\b")
PATRONES_ATRIBUCION = (
    ("trailer Co-Authored-By de una IA", re.compile(rf"^\s*co-authored-by:.*{IA}", re.I | re.M)),
    ("línea «generado con» una IA",
     re.compile(rf"\b(?:generated|created|written|generado|creado|escrito)\s+(?:with|by|using|con|por|usando)\s+\[?{IA}", re.I)),
    ("enlace a una sesión de agente",
     re.compile(r"(?:claude\.ai/(?:code|chat|share)|chatgpt\.com/(?:share|c)/|chat\.openai\.com/share|"
                r"gemini\.google\.com/(?:share|app)|g\.co/gemini/share|copilot\.microsoft\.com/share)", re.I)),
    ("agente mencionado como autor",
     re.compile(rf"^\s*(?:autor(?:es)?|author(?:s)?|contribuidor(?:es)?|contributor(?:s)?)\s*:.*{IA}", re.I | re.M)),
)
PATRONES_SECRETO = (
    ("token de GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})")),
    ("clave de acceso de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("clave privada", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----")),
    ("clave de API sk-", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}")),
    ("token de Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("clave de API de Google", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("cadena de conexión con contraseña",
     re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^:\s/@]+:(?![$<{])[^@\s/]{3,}@", re.I)),
)
RUTAS_CON_APROBACION = (
    ("docs/adr/", "cambio a un ADR"),
    (".github/adev/", "cambio al harness A-Dev"),
    ("ADEV.md", "cambio al espejo de la doctrina"),
    (".github/workflows/", "cambio a la CI"),
    ("infra/github/", "cambio a la configuración o protección del repo"),
)
MANIFIESTOS = ("pyproject.toml", "requirements", "package.json", "uv.lock", "poetry.lock",
               "package-lock.json", "pnpm-lock.yaml", "yarn.lock")
# Los scripts del harness, que definen y prueban los patrones, y los espejos del upstream, que no se editan aquí
# (su sha256 lo verifica validar_harness.py). El resto de .github/adev se revisa.
EXCLUIDOS_DE_ATRIBUCION = (".github/adev/scripts/", "ADEV.md", ".github/adev/LICENSE-ADEV", ".github/adev/policy-schema.json",
                           ".github/adev/fixtures/")
# Formatos binarios: su contenido no se escanea (sí su nombre y su estado).
EXT_BINARIAS = (".pdf", ".xlsx", ".xls", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".gif", ".webp",
                ".ico", ".svgz", ".woff", ".woff2", ".ttf", ".otf", ".zip", ".gz", ".tgz")


@dataclass
class Resultado:
    politica: str
    nivel: str  # MUST, SHOULD o APROBACION
    ok: bool
    detalle: str


@dataclass
class Commit:
    sha: str
    mensaje: str


@dataclass
class DatosPR:
    titulo: str
    cuerpo: str
    rama: str
    commits: list[Commit] = field(default_factory=list)
    archivos: list[tuple[str, str]] = field(default_factory=list)  # (estado, ruta)
    lineas: dict[str, list[str]] = field(default_factory=dict)  # ruta → líneas agregadas


def hallazgos_atribucion(texto: str) -> list[str]:
    return [nombre for nombre, patron in PATRONES_ATRIBUCION if patron.search(texto or "")]


def hallazgos_secretos(texto: str) -> list[str]:
    return [nombre for nombre, patron in PATRONES_SECRETO if patron.search(texto or "")]


def archivo_prohibido(ruta: str) -> str | None:
    base = ruta.rsplit("/", 1)[-1]
    if base == ".env.example":
        return None
    if base == ".env" or base.startswith(".env."):
        return "archivo .env"
    if re.search(r"\.(?:pem|key|p12|pfx|jks|keystore)$", base, re.I):
        return "clave o certificado"
    if base in ("id_rsa", "id_ed25519", "id_ecdsa", "id_dsa"):
        return "clave SSH"
    return None


def evaluar(pr: DatosPR) -> list[Resultado]:
    r: list[Resultado] = []

    # HD-VT-FLOW-001
    rama = RE_RAMA.match(pr.rama)
    r.append(Resultado("HD-VT-FLOW-001", "MUST", bool(rama),
                       f"rama `{pr.rama}`" + ("" if rama else f": se espera `tipo/N-descripcion` con tipo en {', '.join(TIPOS)}")))
    titulo_ok = bool(RE_CONVENCIONAL.match(pr.titulo))
    r.append(Resultado("HD-VT-FLOW-001", "MUST", titulo_ok,
                       "título en Conventional Commits" if titulo_ok else f"título no convencional: «{pr.titulo}»"))
    cierres = {int(n) for n in RE_CIERRE.findall(pr.cuerpo or "")}
    if not cierres:
        r.append(Resultado("HD-VT-FLOW-001", "MUST", False, "el cuerpo no enlaza el issue con `Closes #N`"))
    elif rama and int(rama.group(1)) not in cierres:
        r.append(Resultado("HD-VT-FLOW-001", "MUST", False,
                           f"la rama es del issue #{rama.group(1)} pero el PR cierra {sorted(cierres)}"))
    else:
        r.append(Resultado("HD-VT-FLOW-001", "MUST", True, f"cierra {', '.join(f'#{n}' for n in sorted(cierres))}"))
    malos = [c.sha[:7] for c in pr.commits if not RE_CONVENCIONAL.match(c.mensaje.splitlines()[0] if c.mensaje else "")]
    r.append(Resultado("HD-VT-FLOW-001", "MUST", not malos,
                       f"{len(pr.commits)} commit(s) convencionales" if not malos
                       else f"commits sin Conventional Commits: {', '.join(malos)}"))

    # HD-VT-ATTR-001
    atribucion: list[str] = []
    for donde, texto in (("título", pr.titulo), ("cuerpo", pr.cuerpo)):
        atribucion += [f"{h} en el {donde}" for h in hallazgos_atribucion(texto)]
    for c in pr.commits:
        atribucion += [f"{h} en el commit {c.sha[:7]}" for h in hallazgos_atribucion(c.mensaje)]
    for ruta, lineas in pr.lineas.items():
        if ruta.startswith(EXCLUIDOS_DE_ATRIBUCION):
            continue
        atribucion += [f"{h} en {ruta}" for h in hallazgos_atribucion("\n".join(lineas))]
    r.append(Resultado("HD-VT-ATTR-001", "MUST", not atribucion,
                       "sin atribución a agentes" if not atribucion else "; ".join(atribucion)))

    # HD-VT-SEC-001
    secretos: list[str] = []
    for estado, ruta in pr.archivos:
        if estado[:1] in "AMRC" and (motivo := archivo_prohibido(ruta)):
            secretos.append(f"{motivo}: {ruta}")
    for ruta, lineas in pr.lineas.items():
        secretos += [f"{h} en {ruta}" for h in hallazgos_secretos("\n".join(lineas))]
        if ruta.rsplit("/", 1)[-1] == ".env.example":
            con_valor = [ln.split("=", 1)[0].strip() for ln in lineas
                         if re.match(r"^\s*[A-Za-z_][A-Za-z0-9_]*\s*=\s*\S", ln)]
            if con_valor:
                secretos.append(f".env.example con valores en {', '.join(con_valor)} (solo nombres)")
    r.append(Resultado("HD-VT-SEC-001", "MUST", not secretos,
                       "sin secretos ni archivos sensibles" if not secretos else "; ".join(secretos)))

    # HD-VT-GOV-001 (aviso: lo resuelve la revisión antes del merge)
    rutas = [ruta for _, ruta in pr.archivos]
    sensibles = sorted({motivo for ruta in rutas for prefijo, motivo in RUTAS_CON_APROBACION
                        if ruta == prefijo or ruta.startswith(prefijo)})
    if any(ruta.rsplit("/", 1)[-1].startswith(MANIFIESTOS) for ruta in rutas):
        sensibles.append("cambio en dependencias (revisar si son pesadas o de pago)")
    r.append(Resultado("HD-VT-GOV-001", "APROBACION", not sensibles,
                       "nada que requiera aprobación especial" if not sensibles
                       else "requiere revisión explícita antes del merge: " + "; ".join(sensibles)))

    # Trazabilidad y plantilla (SHOULD)
    trazas = sorted(set(RE_TRAZA.findall(pr.cuerpo or "")))
    r.append(Resultado("Trazabilidad", "SHOULD", bool(trazas),
                       f"cita {', '.join(trazas[:8])}{'…' if len(trazas) > 8 else ''}" if trazas
                       else "el cuerpo no cita requerimientos, ADR ni políticas"))
    faltan = [s for s in SECCIONES_PR if s.lower() not in (pr.cuerpo or "").lower()]
    r.append(Resultado("Plantilla del PR", "SHOULD", not faltan,
                       "secciones completas" if not faltan else f"faltan secciones: {', '.join(faltan)}"))
    return r


def resumen(resultados: list[Resultado]) -> str:
    def icono(x: Resultado) -> str:
        if x.ok:
            return "✅"
        return "❌" if x.nivel == "MUST" else "⚠️"
    filas = "\n".join(f"| {icono(x)} | {x.politica} | {x.nivel} | {x.detalle.replace('|', '/')} |" for x in resultados)
    fallas = sum(1 for x in resultados if x.nivel == "MUST" and not x.ok)
    veredicto = ("**Resultado:** cumple las políticas MUST." if not fallas
                 else f"**Resultado:** {fallas} violación(es) de políticas MUST.")
    return (f"### Harness A-Dev · revisión del PR\n\n| | Política | Nivel | Detalle |\n|---|---|---|---|\n{filas}\n\n"
            f"{veredicto} Este check no aprueba ni mergea: el merge sigue HD-VT-GOV-001.\n")


def git(*args: str) -> str:
    # Los archivos que git no reconoce como binarios pueden traer bytes que no son UTF-8.
    proceso = subprocess.run(["git", *args], capture_output=True, check=False, stdin=subprocess.DEVNULL)
    if proceso.returncode != 0:
        detalle = proceso.stderr.decode("utf-8", errors="replace").strip()
        raise SystemExit(f"git {' '.join(args)} falló con código {proceso.returncode}: {detalle}")
    return proceso.stdout.decode("utf-8", errors="replace")


def recolectar_git(base: str) -> tuple[list[Commit], list[tuple[str, str]], dict[str, list[str]]]:
    crudo = git("log", "--no-merges", "--format=%H%x1f%B%x1e", f"{base}..HEAD")
    commits = [Commit(*bloque.strip("\n").split("\x1f", 1)) for bloque in crudo.split("\x1e") if bloque.strip()]
    archivos = []
    for linea in git("diff", "--name-status", "-M", f"{base}...HEAD").splitlines():
        partes = linea.split("\t")
        if len(partes) >= 2:
            archivos.append((partes[0], partes[-1]))
    lineas: dict[str, list[str]] = {}
    actual: str | None = None
    en_cabecera = False
    for linea in git("diff", "-U0", "--no-color", "--no-ext-diff", f"{base}...HEAD").splitlines():
        if linea.startswith("diff --git "):
            actual, en_cabecera = None, True
        elif en_cabecera and linea.startswith("+++ "):
            # Solo dentro de la cabecera: en un hunk, «+++» es una línea agregada que empieza con «++».
            actual = linea[6:] if linea.startswith("+++ b/") else None
            if actual and actual.lower().endswith(EXT_BINARIAS):
                actual = None
        elif linea.startswith("@@"):
            en_cabecera = False
        elif not en_cabecera and actual and linea.startswith("+"):
            lineas.setdefault(actual, []).append(linea[1:])
    return commits, archivos, lineas


def main() -> int:
    parser = argparse.ArgumentParser(description="Revisa la forma de un PR contra las políticas HD-VT.")
    parser.add_argument("--evento", type=Path, help="JSON del evento pull_request de GitHub Actions")
    parser.add_argument("--titulo")
    parser.add_argument("--cuerpo-archivo", type=Path)
    parser.add_argument("--rama")
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args()

    if args.evento:
        pr = json.loads(args.evento.read_text(encoding="utf-8"))["pull_request"]
        titulo, cuerpo, rama = pr["title"], pr.get("body") or "", pr["head"]["ref"]
    else:
        if not (args.titulo and args.rama):
            parser.error("sin --evento hay que indicar --titulo y --rama")
        titulo, rama = args.titulo, args.rama
        cuerpo = args.cuerpo_archivo.read_text(encoding="utf-8") if args.cuerpo_archivo else ""

    commits, archivos, lineas = recolectar_git(args.base)
    resultados = evaluar(DatosPR(titulo, cuerpo, rama, commits, archivos, lineas))
    texto = resumen(resultados)
    print(texto)
    if destino := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto)
    return 1 if any(x.nivel == "MUST" and not x.ok for x in resultados) else 0


if __name__ == "__main__":
    sys.exit(main())
