#!/usr/bin/env python3
"""Valida el harness A-Dev del repositorio.

Comprueba, sin red y sin efectos:
1. Que el validador de políticas funciona: el fixture válido del upstream pasa y el
   inválido (sin `owner`) falla.
2. Que cada política `.github/adev/policies/HD-FQ-*.json` cumple el schema del upstream
   y las reglas locales: id igual al nombre del archivo, ids únicos, rango de autoridad
   coherente con su nivel, y fechas de revisión y expiración vigentes.
3. Que los espejos del upstream (ADEV.md, schema, fixtures y licencia) no tienen
   ediciones locales: su sha256 coincide con `.github/adev/upstream.json`.
4. Que cada skill tiene frontmatter (`name` igual a su carpeta y `description`),
   un `evaluaciones.md`, y que los documentos solo citan políticas que existen.
5. Que existen los archivos de entrada del harness. `AGENTS.md` es opcional: si existe,
   sus citas de políticas también se validan.

Uso: python .github/adev/scripts/validar_harness.py [--raiz RUTA]
Sale con código 1 si hay errores.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft7Validator, FormatChecker

RANGO_POR_NIVEL = {"safety": 1, "user": 2, "repository": 3, "overlay": 4, "skill": 5, "general": 6}
ENTRADAS = ("ADEV.md", ".github/adev/README.md", ".github/adev/expectativas.md",
            ".github/adev/upstream.json", ".github/adev/policy-schema.json")
# AGENTS.md es opcional hasta que el dueño lo apruebe (#46); si existe, sus citas se validan.
DOCS_QUE_CITAN = ("AGENTS.md", ".github/adev/README.md", ".github/adev/expectativas.md")
RE_POLITICA = re.compile(r"\bHD-FQ-[A-Z]+-\d{3}\b")


def raiz_por_defecto() -> Path:
    return Path(__file__).resolve().parents[3]


def errores_de_schema(validador: Draft7Validator, registro: Any) -> list[str]:
    return [f"{'/'.join(map(str, e.absolute_path)) or '(raíz)'}: {e.message}"
            for e in sorted(validador.iter_errors(registro), key=lambda e: [str(p) for p in e.absolute_path])]


def niveles_del_schema(schema: dict[str, Any]) -> set[str]:
    """Niveles de autoridad que admite el schema del upstream (authority.level)."""
    return set(schema["properties"]["authority"]["properties"]["level"]["enum"])


def validar(raiz: Path, hoy: dt.date | None = None) -> tuple[list[str], list[str]]:
    """Devuelve (errores, avisos)."""
    hoy = hoy or dt.date.today()
    errores: list[str] = []
    avisos: list[str] = []
    adev = raiz / ".github" / "adev"

    for ruta in ENTRADAS:
        if not (raiz / ruta).is_file():
            errores.append(f"falta el archivo de entrada {ruta}")
    if errores:
        return errores, avisos

    schema = json.loads((adev / "policy-schema.json").read_text(encoding="utf-8"))
    validador = Draft7Validator(schema, format_checker=FormatChecker())
    if niveles_del_schema(schema) != set(RANGO_POR_NIVEL):
        errores.append("los niveles de autoridad del schema cambiaron: actualiza RANGO_POR_NIVEL en validar_harness.py")

    # 1. El validador detecta lo que debe detectar.
    valido = json.loads((adev / "fixtures" / "valid-policy.json").read_text(encoding="utf-8"))
    invalido = json.loads((adev / "fixtures" / "invalid-policy-missing-owner.json").read_text(encoding="utf-8"))
    if errores_de_schema(validador, valido):
        errores.append("el fixture válido del upstream no pasa el schema")
    if not errores_de_schema(validador, invalido):
        errores.append("el fixture inválido del upstream pasa el schema: el validador no detecta violaciones")

    # 2. Políticas locales.
    ids: dict[str, str] = {}
    for archivo in sorted((adev / "policies").glob("*.json")):
        nombre = archivo.relative_to(raiz).as_posix()
        try:
            politica = json.loads(archivo.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errores.append(f"{nombre}: JSON inválido ({exc.msg})")
            continue
        for err in errores_de_schema(validador, politica):
            errores.append(f"{nombre}: {err}")
        if not isinstance(politica, dict) or "id" not in politica:
            continue
        pid = politica["id"]
        if not pid.startswith("HD-FQ-"):
            errores.append(f"{nombre}: el id {pid} no usa el prefijo del proyecto HD-FQ-")
        if archivo.stem != pid:
            errores.append(f"{nombre}: el nombre del archivo no coincide con el id {pid}")
        if pid in ids:
            errores.append(f"{nombre}: id {pid} repetido (también en {ids[pid]})")
        ids[pid] = nombre
        nivel = politica.get("authority", {}).get("level")
        rango = politica.get("precedence", {}).get("authorityRank")
        if nivel in RANGO_POR_NIVEL and rango != RANGO_POR_NIVEL[nivel]:
            errores.append(f"{nombre}: authorityRank {rango} no corresponde al nivel «{nivel}» "
                           f"(debe ser {RANGO_POR_NIVEL[nivel]})")
        try:
            revision = dt.date.fromisoformat(politica["review"]["dueOn"])
            expira = dt.date.fromisoformat(politica["expiry"]["expiresOn"])
        except (KeyError, TypeError, ValueError):
            continue  # el schema ya lo reportó
        if revision > expira:
            errores.append(f"{nombre}: la revisión ({revision}) es posterior a la expiración ({expira})")
        if hoy > expira:
            errores.append(f"{nombre}: la política expiró el {expira}; revísala o retírala")
        elif hoy > revision:
            avisos.append(f"{nombre}: la revisión venció el {revision}")
    if not ids:
        errores.append("no hay políticas en .github/adev/policies")

    # 3. Espejos del upstream sin ediciones locales.
    upstream = json.loads((adev / "upstream.json").read_text(encoding="utf-8"))
    for ruta, meta in upstream.get("espejos", {}).items():
        destino = raiz / ruta
        if not destino.is_file():
            errores.append(f"falta el espejo {ruta}")
            continue
        sha = hashlib.sha256(destino.read_bytes()).hexdigest()
        if sha != meta.get("sha256"):
            errores.append(f"{ruta} no coincide con el upstream fijado ({upstream.get('commit', '?')[:7]}): "
                           "los cambios locales van en políticas HD-FQ, no en el espejo")

    # 4. Skills.
    skills = sorted(p for p in (adev / "skills").glob("*") if p.is_dir())
    if not skills:
        errores.append("no hay skills en .github/adev/skills")
    citas: list[Path] = [raiz / d for d in DOCS_QUE_CITAN]
    citas += sorted((adev / "policies").glob("*.json"))  # una política puede citar a otra
    for carpeta in skills:
        skill = carpeta / "SKILL.md"
        nombre = carpeta.relative_to(raiz).as_posix()
        if not skill.is_file():
            errores.append(f"{nombre}: falta SKILL.md")
            continue
        citas.append(skill)
        texto = skill.read_text(encoding="utf-8")
        partes = texto.split("---", 2)
        if not texto.startswith("---") or len(partes) < 3:
            errores.append(f"{nombre}/SKILL.md: falta el frontmatter")
        else:
            nombre_fm = re.search(r"^name:\s*(\S+)\s*$", partes[1], re.M)
            descripcion = re.search(r"^description:\s*\S", partes[1], re.M)
            if not nombre_fm or nombre_fm.group(1) != carpeta.name:
                errores.append(f"{nombre}/SKILL.md: `name` debe ser «{carpeta.name}»")
            if not descripcion:
                errores.append(f"{nombre}/SKILL.md: falta `description`")
        if not (carpeta / "evaluaciones.md").is_file():
            errores.append(f"{nombre}: falta evaluaciones.md")

    for doc in citas:
        if not doc.is_file():
            continue
        for cita in sorted(set(RE_POLITICA.findall(doc.read_text(encoding="utf-8")))):
            if cita not in ids:
                errores.append(f"{doc.relative_to(raiz).as_posix()}: cita la política inexistente {cita}")

    return errores, avisos


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida el harness A-Dev del repositorio.")
    parser.add_argument("--raiz", type=Path, default=raiz_por_defecto())
    args = parser.parse_args()
    errores, avisos = validar(args.raiz.resolve())
    for aviso in avisos:
        print(f"AVISO: {aviso}")
    for error in errores:
        print(f"ERROR: {error}")
    if errores:
        print(f"Harness inválido: {len(errores)} error(es).")
        return 1
    politicas = len(list((args.raiz / '.github/adev/policies').glob('*.json')))
    print(f"Harness válido: {politicas} políticas, espejos del upstream intactos, skills completas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
