"""Comando de catálogo: `fq-catalogo cargar RUTA ...` o `fq-catalogo sernatur ...`.

Usa DATABASE_URL para escribir en base de datos. Sale con código 0 si completó la tarea, 1 si rechazó el archivo
(sin escribir nada), 2 por uso incorrecto y 3 si no pudo usar la base. Los mensajes van en español.
"""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from fivequestions.catalogo.adaptadores.archivos import ArchivoInvalido, leer_archivo
from fivequestions.catalogo.adaptadores.repositorio_sql import RepositorioCatalogoSQL
from fivequestions.catalogo.adaptadores.sernatur import extraer_catalogo_sernatur
from fivequestions.catalogo.aplicacion.carga import CargarCatalogo, CargaRechazada, DatosDeEjemploNoPermitidos
from fivequestions.shared.configuracion import Configuracion
from fivequestions.shared.db import crear_engine

SIN_BASE = "No se pudo usar la base de datos: revisa DATABASE_URL y que PostgreSQL responda."


def _destino(valor: str) -> dict[str, object]:
    id_destino, separador, nombre = valor.partition("=")
    if not separador or not id_destino.strip() or not nombre.strip():
        raise argparse.ArgumentTypeError(f"«{valor}» debe tener la forma id=Nombre, por ejemplo valdivia=Valdivia")
    return {"id": id_destino.strip(), "nombre": nombre.strip()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fq-catalogo", description="Gestiona el catálogo turístico.")
    sub = parser.add_subparsers(dest="comando", required=True)

    cargar = sub.add_parser("cargar", help="valida y carga un archivo; si algo falla no escribe nada")
    cargar.add_argument("ruta", type=Path)
    cargar.add_argument("--destino", type=_destino, action="append", default=[], help="destino extra: id=Nombre")
    cargar.add_argument(
        "--ejemplo", action="store_true", help="admite servicios marcados como datos de ejemplo; nunca en producción"
    )

    sernatur_cmd = sub.add_parser(
        "sernatur", help="descarga, normaliza y valida prestadores y atractivos desde SERNATUR"
    )
    sernatur_cmd.add_argument("--comuna", default="Valdivia", help="comuna a consultar (por defecto: Valdivia)")
    sernatur_cmd.add_argument(
        "--paginas", type=int, default=2, help="número de páginas a consultar (20 servicios por página)"
    )
    sernatur_cmd.add_argument(
        "--salida", type=Path, default=None, help="guarda los servicios extraídos en un archivo JSON"
    )
    sernatur_cmd.add_argument(
        "--cargar", action="store_true", help="guarda los servicios extraídos directamente en la base PostgreSQL"
    )

    args = parser.parse_args(argv)

    if args.comando == "sernatur":
        return _ejecutar_sernatur(args)
    return _ejecutar_cargar(args)


def _ejecutar_sernatur(args: argparse.Namespace) -> int:
    print(f"Consultando SERNATUR para la comuna «{args.comuna}» ({args.paginas} página(s))...")
    try:
        destinos, servicios = extraer_catalogo_sernatur(comuna=args.comuna, paginas=args.paginas)
    except Exception as exc:
        print(f"Error al consultar SERNATUR: {exc}", file=sys.stderr)
        return 1

    print(f"SERNATUR: {len(servicios)} servicio(s) extraídos y validados correctamente.")

    ruta_salida = args.salida
    if not ruta_salida and not args.cargar:
        ruta_salida = Path("datos/catalogo_valdivia_sernatur.json")

    if ruta_salida:
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        contenido = {
            "destinos": destinos,
            "servicios": servicios,
        }
        ruta_salida.write_text(json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Catálogo guardado en {ruta_salida}")

    if args.cargar:
        try:
            engine = crear_engine(Configuracion().database_url)
        except (ValidationError, SQLAlchemyError):
            print(SIN_BASE, file=sys.stderr)
            return 3
        try:
            resultado = CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(
                destinos, servicios, permitir_ejemplo=False
            )
            print(f"Catálogo cargado en base: {resultado.servicios} servicios de SERNATUR guardados.")
        except CargaRechazada as exc:
            print(f"Carga rechazada: {len(exc.errores)} error(es).", file=sys.stderr)
            return 1
        finally:
            engine.dispose()

    return 0


def _ejecutar_cargar(args: argparse.Namespace) -> int:
    try:
        destinos, servicios = leer_archivo(args.ruta)
    except ArchivoInvalido as exc:
        print(f"No se pudo leer el catálogo: {exc}", file=sys.stderr)
        return 1

    try:
        engine = crear_engine(Configuracion().database_url)
    except ValidationError as exc:
        variables = ", ".join(sorted({str(e["loc"][0]).upper() for e in exc.errors() if e.get("loc")}))
        print(f"Configuración inválida: revisa {variables} (ver apps/api/README.md).", file=sys.stderr)
        return 3
    except SQLAlchemyError:
        print(SIN_BASE, file=sys.stderr)
        return 3
    try:
        resultado = CargarCatalogo(RepositorioCatalogoSQL(engine)).ejecutar(
            [*destinos, *args.destino], servicios, permitir_ejemplo=args.ejemplo
        )
    except CargaRechazada as exc:
        print(f"Catálogo rechazado: {len(exc.errores)} error(es); no se cargó nada.", file=sys.stderr)
        for error in exc.errores:
            print(f"- {error}", file=sys.stderr)
        return 1
    except DatosDeEjemploNoPermitidos as exc:
        print(
            f"Catálogo rechazado: trae {exc.cantidad} servicio(s) marcados como datos de ejemplo; no se cargó nada. "
            "Para cargarlos en un entorno local, usa --ejemplo.",
            file=sys.stderr,
        )
        return 1
    except SQLAlchemyError:
        print(SIN_BASE, file=sys.stderr)
        return 3
    finally:
        engine.dispose()

    print(
        f"Catálogo cargado: {resultado.destinos} destino(s) y {resultado.servicios} servicio(s), "
        f"{resultado.de_ejemplo} marcados como datos de ejemplo."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
