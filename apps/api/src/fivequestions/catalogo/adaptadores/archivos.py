"""Lectura de archivos del catálogo en JSON o CSV.

- JSON: `{"destinos": [{"id", "nombre"}], "servicios": [{...}]}` con valores nativos.
- CSV: una fila por servicio con encabezados iguales a los campos; las listas se separan con «|».
  Los destinos se pasan aparte (`--destino id=Nombre`) o ya deben existir en la base.
"""

import csv
import json
from pathlib import Path


class ArchivoInvalido(Exception):
    """El archivo no se puede leer como catálogo."""


Registros = list[dict[str, object]]


def leer_archivo(ruta: Path) -> tuple[Registros, Registros]:
    """Devuelve (destinos, servicios) sin validar: la validación es del dominio."""
    if not ruta.is_file():
        raise ArchivoInvalido(f"no existe el archivo {ruta}")
    sufijo = ruta.suffix.lower()
    if sufijo == ".json":
        return _leer_json(ruta)
    if sufijo == ".csv":
        return [], _leer_csv(ruta)
    raise ArchivoInvalido(f"formato no soportado «{ruta.suffix}»: usa .json o .csv")


def _leer_json(ruta: Path) -> tuple[Registros, Registros]:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ArchivoInvalido(f"{ruta.name}: JSON inválido en la línea {exc.lineno} ({exc.msg})") from exc
    if not isinstance(datos, dict) or not isinstance(datos.get("servicios"), list):
        raise ArchivoInvalido(f"{ruta.name}: se espera un objeto con la lista «servicios» (y opcionalmente «destinos»)")
    destinos = datos.get("destinos", [])
    if not isinstance(destinos, list) or not all(isinstance(d, dict) for d in destinos):
        raise ArchivoInvalido(f"{ruta.name}: «destinos» debe ser una lista de objetos")
    servicios = datos["servicios"]
    if not all(isinstance(s, dict) for s in servicios):
        raise ArchivoInvalido(f"{ruta.name}: cada servicio debe ser un objeto")
    return destinos, servicios


def _leer_csv(ruta: Path) -> Registros:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if not lector.fieldnames or "id" not in lector.fieldnames:
            raise ArchivoInvalido(f"{ruta.name}: falta la fila de encabezados con la columna «id»")
        return [{k: v for k, v in fila.items() if k is not None} for fila in lector]
