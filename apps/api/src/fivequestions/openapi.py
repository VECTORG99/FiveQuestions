"""Contrato OpenAPI de la API (#22).

`docs/api/openapi.json` es la copia publicada que consume la web (cliente tipado de F6), y una prueba falla si la
API cambia sin actualizarla. Para regenerarla, desde `apps/api`:

    uv run python -m fivequestions.openapi --salida ../../docs/api/openapi.json
"""

import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Any

from fivequestions.main import create_app
from fivequestions.shared.configuracion import Configuracion


def generar() -> dict[str, Any]:
    """Arma el contrato sin conectarse a la base: solo se instancia la aplicación."""
    configuracion = Configuracion(
        database_url="postgresql+psycopg://contrato@localhost/contrato",
        p4_encryption_key=base64.urlsafe_b64encode(bytes(32)).decode(),  # de relleno: el contrato no cifra nada
    )
    contrato: dict[str, Any] = create_app(configuracion).openapi()
    return contrato


def serializar(contrato: dict[str, Any]) -> str:
    return json.dumps(contrato, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fivequestions.openapi", description="Genera el contrato OpenAPI de la API.")
    parser.add_argument(
        "--salida", type=Path, help="archivo de destino; sin esta opción, se escribe en la salida estándar"
    )
    args = parser.parse_args(argv)
    texto = serializar(generar())
    if args.salida:
        args.salida.write_text(texto, encoding="utf-8")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
