"""Pruebas del revisor de PR. Los secretos y las firmas de IA se arman en tiempo de
ejecución para que el propio archivo no contenga los patrones que se detectan."""
import subprocess

import pytest
from dataclasses import replace

from revisar_pr import (Commit, DatosPR, archivo_prohibido, evaluar, hallazgos_atribucion, hallazgos_secretos,
                        recolectar_git)

CUERPO_OK = """Closes #12

## Qué cambia
Filtro de presupuesto.

## Cómo probarlo
pytest

## Requerimientos
RN-5Q-02, Q1
"""
IA_NOMBRE = "Cla" + "ude"


def pr(**cambios):
    base = DatosPR(titulo="feat: filtrar por presupuesto", cuerpo=CUERPO_OK, rama="feat/12-filtro-presupuesto",
                   commits=[Commit("a" * 40, "feat: filtrar por presupuesto\n")],
                   archivos=[("M", "apps/api/motor/filtros.py")], lineas={"apps/api/motor/filtros.py": ["x = 1"]})
    return replace(base, **cambios)


def fallas(datos):
    return [r for r in evaluar(datos) if r.nivel == "MUST" and not r.ok]


def test_pr_valido_cumple_todo():
    resultados = evaluar(pr())
    assert all(r.ok for r in resultados), [r for r in resultados if not r.ok]


def test_rama_sin_numero_o_con_tipo_invalido_falla():
    for rama in ("feature/12-filtro", "feat/filtro-presupuesto", "feat/12_Filtro", "main"):
        assert any("rama" in r.detalle for r in fallas(pr(rama=rama))), rama


def test_titulo_no_convencional_falla():
    assert fallas(pr(titulo="Filtro de presupuesto"))
    assert fallas(pr(titulo="ci: algo"))  # ci no es un tipo del plan


def test_cierre_ausente_o_de_otro_issue_falla():
    assert any("Closes" in r.detalle for r in fallas(pr(cuerpo=CUERPO_OK.replace("Closes #12", ""))))
    assert any("#12" in r.detalle for r in fallas(pr(cuerpo=CUERPO_OK.replace("#12", "#9"))))


def test_commit_no_convencional_falla():
    assert fallas(pr(commits=[Commit("b" * 40, "arreglo varias cosas")]))


def test_trailer_de_ia_en_commit_falla():
    mensaje = f"feat: algo\n\nCo-Authored-By: {IA_NOMBRE} <noreply@anthrop" + "ic.com>\n"
    detalle = " ".join(r.detalle for r in fallas(pr(commits=[Commit("c" * 40, mensaje)])))
    assert "Co-Authored-By" in detalle


def test_linea_generado_con_ia_y_enlace_de_sesion_fallan():
    assert hallazgos_atribucion(f"🤖 Generated with [{IA_NOMBRE} Code]")
    assert hallazgos_atribucion("https://" + "claude.ai/" + "code/session_123")
    assert fallas(pr(lineas={"README.md": [f"Escrito por {IA_NOMBRE}"]}))


def test_texto_legitimo_no_es_atribucion():
    for texto in ("Contrato OpenAPI generado por FastAPI", "Co-Authored-By: Ana Pérez <ana@example.com>",
                  "cursor: pointer;", "Autor: Diego"):
        assert not hallazgos_atribucion(texto), texto


def test_solo_los_scripts_del_harness_pueden_contener_los_patrones():
    assert not fallas(pr(lineas={".github/adev/scripts/revisar_pr.py": [f"Generado con {IA_NOMBRE}"]}))
    assert fallas(pr(lineas={".github/adev/policies/HD-VT-ATTR-001.json": [f"Generado con {IA_NOMBRE}"]}))
    assert fallas(pr(lineas={".github/adev/README.md": [f"Escrito por {IA_NOMBRE}"]}))


def test_secretos_en_lineas_agregadas_fallan():
    token = "gh" + "p_" + "A" * 36
    clave = "-----BEGIN " + "PRIVATE KEY-----"
    conexion = "postgresql://viajatu:" + "s3creta" + "@db:5432/viajatu"
    for linea in (token, clave, conexion):
        assert hallazgos_secretos(linea), linea
        assert fallas(pr(lineas={"apps/api/config.py": [linea]})), linea


def test_variables_de_entorno_en_cadenas_no_son_secretos():
    assert not hallazgos_secretos("postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/viajatu")


def test_archivos_sensibles_fallan_y_env_example_no():
    assert archivo_prohibido(".env") and archivo_prohibido("apps/api/.env.local")
    assert archivo_prohibido("infra/tls/privada.key") and archivo_prohibido("id_ed25519")
    assert archivo_prohibido(".env.example") is None
    assert fallas(pr(archivos=[("A", ".env")]))
    assert not fallas(pr(archivos=[("D", ".env")]))  # borrar un .env es bienvenido


def test_env_example_solo_admite_nombres():
    assert fallas(pr(lineas={".env.example": ["DATABASE_URL=postgresql://x"]}))
    assert not fallas(pr(lineas={".env.example": ["# Base de datos", "DATABASE_URL=", "P4_ENCRYPTION_KEY="]}))


def test_rutas_sensibles_piden_aprobacion_sin_fallar():
    datos = pr(archivos=[("M", "docs/adr/ADR-02-motor-hibrido.md"), ("M", "apps/api/pyproject.toml")])
    gov = [r for r in evaluar(datos) if r.politica == "HD-VT-GOV-001"][0]
    assert not gov.ok and gov.nivel == "APROBACION"
    assert "ADR" in gov.detalle and "dependencias" in gov.detalle
    assert not fallas(datos)


def test_trazabilidad_y_plantilla_son_avisos():
    resultados = evaluar(pr(cuerpo="Closes #12"))
    avisos = [r for r in resultados if not r.ok]
    assert avisos and all(r.nivel == "SHOULD" for r in avisos)


def test_recolectar_git_tolera_binarios_y_bytes_que_no_son_utf8(tmp_path, monkeypatch):
    def sh(*args):
        subprocess.run(["git", "-c", "user.name=Prueba", "-c", "user.email=prueba@example.com", *args],
                       cwd=tmp_path, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    sh("init", "-q", "-b", "main")
    (tmp_path / "base.txt").write_text("base\n", encoding="utf-8")
    sh("add", ".")
    sh("commit", "-q", "-m", "chore: base")
    sh("switch", "-q", "-c", "docs/2-documentos")
    (tmp_path / "informe.pdf").write_bytes(b"%PDF-1.4\n\xbf\xff\xfe contenido\n")  # PDF sin bytes nulos
    (tmp_path / "notas.md").write_bytes(b"hola\n\xbf\n")
    sh("add", ".")
    sh("commit", "-q", "-m", "docs: agrega documentos")
    monkeypatch.chdir(tmp_path)

    commits, archivos, lineas = recolectar_git("main")

    assert [c.mensaje.splitlines()[0] for c in commits] == ["docs: agrega documentos"]
    assert ("A", "informe.pdf") in archivos and "informe.pdf" not in lineas
    assert lineas["notas.md"][0] == "hola"


def _repo_con_rama(tmp_path, monkeypatch, archivos):
    def sh(*args):
        subprocess.run(["git", "-c", "user.name=Prueba", "-c", "user.email=prueba@example.com", *args],
                       cwd=tmp_path, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    sh("init", "-q", "-b", "main")
    (tmp_path / "base.txt").write_text("base\n", encoding="utf-8")
    sh("add", ".")
    sh("commit", "-q", "-m", "chore: base")
    sh("switch", "-q", "-c", "feat/1-algo")
    for nombre, contenido in archivos.items():
        (tmp_path / nombre).write_text(contenido, encoding="utf-8")
    sh("add", ".")
    sh("commit", "-q", "-m", "feat: algo")
    monkeypatch.chdir(tmp_path)


def test_una_linea_agregada_que_empieza_con_mas_se_escanea(tmp_path, monkeypatch):
    token = "gh" + "p_" + "B" * 36
    _repo_con_rama(tmp_path, monkeypatch, {"notas.md": f"++ {token}\nsigue\n", "otro.md": "hola\n"})

    _, _, lineas = recolectar_git("main")

    assert lineas["notas.md"] == [f"++ {token}", "sigue"]
    assert lineas["otro.md"] == ["hola"]
    assert hallazgos_secretos("\n".join(lineas["notas.md"]))


def test_git_que_falla_explica_que_revision_falto(tmp_path, monkeypatch):
    _repo_con_rama(tmp_path, monkeypatch, {"a.md": "a\n"})
    with pytest.raises(SystemExit, match="origin/no-existe"):
        recolectar_git("origin/no-existe")


def test_los_espejos_del_upstream_no_se_escanean_por_atribucion():
    assert not fallas(pr(lineas={"ADEV.md": [f"Generated with {IA_NOMBRE}"]}))
