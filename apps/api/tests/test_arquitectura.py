"""Criterio de #11: la prueba de arquitectura pasa en el árbol actual y falla con un import prohibido.

Los contratos de import-linter viven en `pyproject.toml` (HD-FQ-ARCH-001, ADR-01). Cada caso copia el
paquete a un directorio temporal, agrega un import prohibido y verifica que el contrato correcto falle.
"""

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

RAIZ_API = Path(__file__).resolve().parents[1]
PAQUETE = RAIZ_API / "src" / "fivequestions"
LINT_IMPORTS = Path(sys.executable).parent / "lint-imports"


def _contratos() -> list[dict[str, object]]:
    datos = tomllib.loads((RAIZ_API / "pyproject.toml").read_text(encoding="utf-8"))
    contratos: list[dict[str, object]] = datos["tool"]["importlinter"]["contracts"]
    return contratos


def _lint_imports(raiz_src: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(LINT_IMPORTS), "--config", str(RAIZ_API / "pyproject.toml"), "--no-cache", "--no-logo"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        stdin=subprocess.DEVNULL,
        env={**os.environ, "PYTHONPATH": str(raiz_src), "PYTHONIOENCODING": "utf-8"},
        cwd=raiz_src,
    )


def test_los_contratos_pasan_en_el_arbol_actual() -> None:
    resultado = _lint_imports(RAIZ_API / "src")
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


@pytest.mark.parametrize(
    ("archivo", "import_prohibido", "contrato"),
    [
        ("motor/aplicacion/_prohibido.py", "import fivequestions.catalogo.dominio", "solo-aplicacion-motor"),
        (
            "itinerario/adaptadores/_prohibido.py",
            "import fivequestions.perfil.adaptadores",
            "solo-aplicacion-itinerario",
        ),
        ("perfil/dominio/_prohibido.py", "import sqlalchemy", "dominio-puro"),
        ("catalogo/dominio/_prohibido.py", "import fivequestions.catalogo.aplicacion", "capas"),
        ("shared/_prohibido.py", "import fivequestions.perfil", "shared-independiente"),
        ("vocabulario.py", "import fivequestions.catalogo", "vocabulario-puro"),
    ],
)
def test_un_import_prohibido_rompe_su_contrato(
    tmp_path: Path, archivo: str, import_prohibido: str, contrato: str
) -> None:
    copia = tmp_path / "src" / "fivequestions"
    shutil.copytree(PAQUETE, copia, ignore=shutil.ignore_patterns("__pycache__"))
    destino = copia / archivo
    previo = destino.read_text(encoding="utf-8") if destino.exists() else ""
    destino.write_text(f"{previo}\n{import_prohibido}\n", encoding="utf-8")

    resultado = _lint_imports(tmp_path / "src")

    salida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 1, salida
    nombre = next(c["name"] for c in _contratos() if c["id"] == contrato)
    # Resumen de lint-imports: una línea «<contrato> KEPT|BROKEN» por contrato y el total al final.
    assert re.search(rf"^{re.escape(str(nombre))} BROKEN$", resultado.stdout, re.MULTILINE), salida
    assert re.search(r"^Contracts: \d+ kept, 1 broken\.$", resultado.stdout, re.MULTILINE), salida


def test_cada_modulo_queda_cubierto_por_los_contratos() -> None:
    modulos = {p.name for p in PAQUETE.iterdir() if (p / "__init__.py").is_file() and p.name != "shared"}
    contratos = {str(c["id"]): c for c in _contratos()}

    capas = contratos["capas"]["containers"]
    assert isinstance(capas, list)
    assert {c.removeprefix("fivequestions.") for c in capas} == modulos
    assert {i.removeprefix("solo-aplicacion-") for i in contratos if i.startswith("solo-aplicacion-")} == modulos
    puros = contratos["dominio-puro"]["source_modules"]
    assert isinstance(puros, list)
    assert {m.removeprefix("fivequestions.").removesuffix(".dominio") for m in puros} == modulos
    assert contratos["shared-independiente"]["source_modules"] == ["fivequestions.shared"]
    for modulo in modulos:
        for capa in ("dominio", "aplicacion", "adaptadores"):
            assert (PAQUETE / modulo / capa / "__init__.py").is_file(), f"falta la capa {capa} en {modulo}"
