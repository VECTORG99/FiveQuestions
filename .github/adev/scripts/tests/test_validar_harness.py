"""Pruebas del validador del harness sobre el repositorio real y sobre copias alteradas."""
import datetime as dt
import json
import shutil
from pathlib import Path

from validar_harness import RANGO_POR_NIVEL, niveles_del_schema, raiz_por_defecto, validar

RAIZ = raiz_por_defecto()


def copia(tmp_path: Path) -> Path:
    destino = tmp_path / "repo"
    (destino / ".github").mkdir(parents=True)
    shutil.copytree(RAIZ / ".github" / "adev", destino / ".github" / "adev",
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for archivo in ("AGENTS.md", "ADEV.md"):
        if (RAIZ / archivo).is_file():
            shutil.copy2(RAIZ / archivo, destino / archivo)
    return destino


def test_el_harness_del_repo_es_valido():
    errores, _ = validar(RAIZ)
    assert errores == []


def test_detecta_adev_alterado(tmp_path):
    repo = copia(tmp_path)
    with open(repo / "ADEV.md", "a", encoding="utf-8") as f:
        f.write("\n51. Regla local agregada a mano.\n")
    errores, _ = validar(repo)
    assert any("ADEV.md no coincide con el upstream" in e for e in errores)


def test_rechaza_politica_sin_owner_como_el_fixture(tmp_path):
    repo = copia(tmp_path)
    ruta = repo / ".github/adev/policies/HD-FQ-SEC-001.json"
    politica = json.loads(ruta.read_text(encoding="utf-8"))
    del politica["owner"]
    ruta.write_text(json.dumps(politica), encoding="utf-8")
    errores, _ = validar(repo)
    assert any("HD-FQ-SEC-001.json" in e and "owner" in e for e in errores)


def test_rechaza_rango_incoherente_e_id_distinto_al_archivo(tmp_path):
    repo = copia(tmp_path)
    ruta = repo / ".github/adev/policies/HD-FQ-LANG-001.json"
    politica = json.loads(ruta.read_text(encoding="utf-8"))
    politica["precedence"]["authorityRank"] = 5
    politica["id"] = "HD-FQ-IDIOMA-001"
    ruta.write_text(json.dumps(politica), encoding="utf-8")
    errores, _ = validar(repo)
    assert any("authorityRank 5" in e for e in errores)
    assert any("no coincide con el id" in e for e in errores)


def test_detecta_cita_a_politica_inexistente(tmp_path):
    repo = copia(tmp_path)
    with open(repo / ".github/adev/README.md", "a", encoding="utf-8") as f:
        f.write("\nVer HD-FQ-NOEXISTE-001.\n")
    errores, _ = validar(repo)
    assert any("HD-FQ-NOEXISTE-001" in e for e in errores)


def test_falta_un_archivo_de_entrada(tmp_path):
    repo = copia(tmp_path)
    (repo / ".github/adev/expectativas.md").unlink()
    errores, _ = validar(repo)
    assert errores == ["falta el archivo de entrada .github/adev/expectativas.md"]


def test_skill_sin_evaluaciones_falla(tmp_path):
    repo = copia(tmp_path)
    (repo / ".github/adev/skills/fq-inspeccion/evaluaciones.md").unlink()
    errores, _ = validar(repo)
    assert any("evaluaciones.md" in e for e in errores)


def test_politica_vencida_falla_y_revision_vencida_avisa():
    errores, avisos = validar(RAIZ, hoy=dt.date(2027, 6, 1))
    assert errores == [] and avisos  # pasó la revisión, no la expiración
    errores, _ = validar(RAIZ, hoy=dt.date(2027, 11, 1))
    assert any("expiró" in e for e in errores)


def test_rango_por_nivel_cubre_los_niveles_del_schema():
    schema = json.loads((RAIZ / ".github/adev/policy-schema.json").read_text(encoding="utf-8"))
    assert niveles_del_schema(schema) == set(RANGO_POR_NIVEL)


def test_una_politica_que_cita_otra_inexistente_falla(tmp_path):
    repo = copia(tmp_path)
    archivo = repo / ".github/adev/policies/HD-FQ-FASE-001.json"
    politica = json.loads(archivo.read_text(encoding="utf-8"))
    politica["rationale"] += " Ver HD-FQ-NOEXISTE-002."
    archivo.write_text(json.dumps(politica, ensure_ascii=False), encoding="utf-8")
    errores, _ = validar(repo)
    assert any("HD-FQ-NOEXISTE-002" in e for e in errores)
