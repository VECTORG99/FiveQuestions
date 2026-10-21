"""Comando de carga del catálogo: `fq-catalogo cargar RUTA [--destino id=Nombre ...]`.

Usa DATABASE_URL. Sale con código 0 si cargó todo, 1 si rechazó el archivo (sin escribir nada) y 2 por uso
incorrecto. Los mensajes van en español, con fila, campo y motivo.
"""

import argparse
import sys
from pathlib import Path

from fivequestions.catalogo.adaptadores.archivos import ArchivoInvalido, leer_archivo
from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.aplicacion.carga import CargarCatalogo, CargaRechazada
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import crear_engine


def _destino(valor: str) -> dict[str, object]:
    id_destino, separador, nombre = valor.partition("=")
    if not separador or not id_destino.strip() or not nombre.strip():
        raise argparse.ArgumentTypeError(f"«{valor}» debe tener la forma id=Nombre, por ejemplo valdivia=Valdivia")
    return {"id": id_destino.strip(), "nombre": nombre.strip()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fq-catalogo", description="Carga el catálogo turístico desde JSON o CSV.")
    sub = parser.add_subparsers(dest="comando", required=True)
    cargar = sub.add_parser("cargar", help="valida y carga un archivo; si algo falla no escribe nada")
    cargar.add_argument("ruta", type=Path)
    cargar.add_argument("--destino", type=_destino, action="append", default=[], help="destino extra: id=Nombre")
    args = parser.parse_args(argv)

    try:
        destinos, servicios = leer_archivo(args.ruta)
    except ArchivoInvalido as exc:
        print(f"No se pudo leer el catálogo: {exc}", file=sys.stderr)
        return 1

    engine = crear_engine(Configuracion().database_url)
    try:
        resultado = CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar([*destinos, *args.destino], servicios)
    except CargaRechazada as exc:
        print(f"Catálogo rechazado: {len(exc.errores)} error(es); no se cargó nada.", file=sys.stderr)
        for error in exc.errores:
            print(f"- {error}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()

    print(
        f"Catálogo cargado: {resultado.destinos} destino(s) y {resultado.servicios} servicio(s), "
        f"{resultado.de_ejemplo} marcados como datos de ejemplo."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
