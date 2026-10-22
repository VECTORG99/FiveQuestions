"""Validador del catálogo (#14): ningún servicio entra sin las etiquetas que sostienen las reglas duras.

Rechaza servicios sin precio, capacidad, intensidad o información explícita de alérgenos (arc42 §11.1: sin
etiquetas confiables, los filtros de salud fallan en silencio). Acepta valores nativos (JSON) o texto (CSV): en
CSV, las listas se separan con «|» y «ninguno» declara de forma explícita que no hay alérgenos.
"""

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio

SIN_ALERGENOS = "ninguno"
_RE_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VERDADERO = {"si", "sí", "true", "1", "verdadero"}
_FALSO = {"no", "false", "0", "falso"}


@dataclass(frozen=True, slots=True)
class ErrorDeRegistro:
    fila: int
    campo: str
    motivo: str
    hoja: str = "servicios"

    def __str__(self) -> str:
        return f"{self.hoja}, fila {self.fila}, campo «{self.campo}»: {self.motivo}"


def _vacio(valor: object) -> bool:
    return valor is None or (isinstance(valor, str) and not valor.strip())


def _opciones[E: StrEnum](tipo: type[E]) -> str:
    return ", ".join(e.value for e in tipo)


class _Lector:
    """Lee y convierte cada campo; acumula un error por campo en vez de fallar al primero."""

    def __init__(self, registro: Mapping[str, object], fila: int) -> None:
        self.registro = registro
        self.fila = fila
        self.errores: list[ErrorDeRegistro] = []

    def error(self, campo: str, motivo: str) -> None:
        self.errores.append(ErrorDeRegistro(self.fila, campo, motivo))

    def texto(self, campo: str, *, obligatorio: bool = True, falta: str = "falta el valor: es obligatorio") -> str:
        valor = self.registro.get(campo)
        if _vacio(valor):
            if obligatorio:
                self.error(campo, falta)
            return ""
        if not isinstance(valor, str):
            self.error(campo, "debe ser texto")
            return ""
        return valor.strip()

    def entero(self, campo: str, *, minimo: int, falta: str) -> int | None:
        valor = self.registro.get(campo)
        if _vacio(valor):
            self.error(campo, falta)
            return None
        if isinstance(valor, float) and valor.is_integer():
            valor = int(valor)  # JSON y planillas entregan 16000.0
        if isinstance(valor, bool) or not isinstance(valor, int | str):
            self.error(campo, "debe ser un número entero")
            return None
        texto = str(valor).strip()
        if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", texto):
            texto = texto.replace(".", "")  # separador de miles chileno: 16.000
        if not re.fullmatch(r"-?\d+", texto):
            self.error(campo, f"«{valor}» no es un número entero")
            return None
        numero = int(texto)
        if numero < minimo:
            self.error(campo, f"debe ser {minimo} o más, y vale {numero}")
            return None
        return numero

    def decimal(self, campo: str, *, minimo: float, maximo: float) -> float | None:
        valor = self.registro.get(campo)
        if _vacio(valor):
            self.error(campo, "falta la coordenada")
            return None
        try:
            numero = float(str(valor).replace(",", ".")) if not isinstance(valor, bool) else math.nan
        except ValueError:
            numero = math.nan
        if math.isnan(numero):
            self.error(campo, f"«{valor}» no es un número")
            return None
        if not minimo <= numero <= maximo:
            self.error(campo, f"debe estar entre {minimo:g} y {maximo:g}, y vale {numero:g}")
            return None
        return numero

    def booleano(self, campo: str) -> bool | None:
        valor = self.registro.get(campo)
        if isinstance(valor, bool):
            return valor
        if isinstance(valor, str) and valor.strip().lower() in _VERDADERO | _FALSO:
            return valor.strip().lower() in _VERDADERO
        self.error(campo, "falta el valor o no es sí/no" if _vacio(valor) else f"«{valor}» no es sí ni no")
        return None

    def opcion[E: StrEnum](self, campo: str, tipo: type[E], *, falta: str) -> E | None:
        valor = self.registro.get(campo)
        if _vacio(valor):
            self.error(campo, falta)
            return None
        try:
            return tipo(str(valor).strip().lower())
        except ValueError:
            self.error(campo, f"«{valor}» no es válido; usa: {_opciones(tipo)}")
            return None

    def conjunto[E: StrEnum](
        self, campo: str, tipo: type[E], *, obligatorio: bool, falta: str, admite_ninguno: bool = False
    ) -> frozenset[E] | None:
        valor = self.registro.get(campo)
        if _vacio(valor):
            if obligatorio:
                self.error(campo, falta)
                return None
            return frozenset()
        if isinstance(valor, str):
            partes = [p.strip().lower() for p in valor.split("|") if p.strip()]
            if not partes:  # «|||» o « | »: vacía en sustancia
                if obligatorio:
                    self.error(campo, falta)
                    return None
                return frozenset()
        elif isinstance(valor, list | tuple):
            partes = [str(p).strip().lower() for p in valor]
        else:
            self.error(campo, "debe ser una lista")
            return None
        # En JSON, una lista vacía declara que no hay alérgenos.
        # En CSV, una celda vacía se rechaza y se escribe «ninguno».
        if admite_ninguno and partes == [SIN_ALERGENOS]:
            return frozenset()
        validos: set[E] = set()
        for parte in partes:
            try:
                validos.add(tipo(parte))
            except ValueError:
                self.error(campo, f"«{parte}» no es válido; usa: {_opciones(tipo)}")
                return None
        return frozenset(validos)


def validar_registro(registro: Mapping[str, object], fila: int) -> ServicioTuristico | list[ErrorDeRegistro]:
    """Devuelve el servicio validado, o todos los errores del registro con fila, campo y motivo."""
    lector = _Lector(registro, fila)
    id_ = lector.texto("id")
    if id_ and not _RE_ID.match(id_):
        lector.error("id", f"«{id_}» debe usar solo minúsculas, números y guiones")
    destino = lector.texto("destino")
    tipo = lector.opcion("tipo", TipoServicio, falta=f"falta el tipo; usa: {_opciones(TipoServicio)}")
    nombre = lector.texto("nombre")
    descripcion = lector.texto("descripcion", obligatorio=False)
    zona = lector.texto("zona", falta="falta la zona: el motor agrupa el día por zona")
    latitud = lector.decimal("latitud", minimo=-90, maximo=90)
    longitud = lector.decimal("longitud", minimo=-180, maximo=180)
    precio = lector.entero(
        "precio_por_persona", minimo=0, falta="falta el precio por persona; escribe 0 si es sin costo"
    )
    cap_min = lector.entero("capacidad_min", minimo=1, falta="falta la capacidad mínima del grupo")
    cap_max = lector.entero("capacidad_max", minimo=1, falta="falta la capacidad máxima del grupo")
    if cap_min is not None and cap_max is not None and cap_max < cap_min:
        lector.error("capacidad_max", f"la capacidad máxima ({cap_max}) es menor que la mínima ({cap_min})")
    intensidad = lector.opcion(
        "intensidad", Intensidad, falta=f"falta la intensidad física; usa: {_opciones(Intensidad)}"
    )
    accesible = lector.booleano("accesible")
    falta_alergenos = f"falta la información de alérgenos: lístalos separados por «|» o escribe «{SIN_ALERGENOS}»"
    alergenos = lector.conjunto("alergenos", Alergeno, obligatorio=True, falta=falta_alergenos, admite_ninguno=True)
    opciones_sin = lector.conjunto("opciones_sin", Alergeno, obligatorio=False, falta="", admite_ninguno=True)
    categorias = lector.conjunto("categorias", Categoria, obligatorio=False, falta="")
    motivos = lector.conjunto("motivos", Motivo, obligatorio=False, falta="")
    es_ejemplo = lector.booleano("es_ejemplo")
    fuente = lector.texto("fuente", falta="falta la fuente del dato")

    if (
        lector.errores
        or tipo is None
        or latitud is None
        or longitud is None
        or precio is None
        or cap_min is None
        or cap_max is None
        or intensidad is None
        or accesible is None
        or alergenos is None
        or opciones_sin is None
        or categorias is None
        or motivos is None
        or es_ejemplo is None
    ):
        return lector.errores
    return ServicioTuristico(
        id=id_,
        destino=destino,
        tipo=tipo,
        nombre=nombre,
        descripcion=descripcion,
        zona=zona,
        latitud=latitud,
        longitud=longitud,
        precio_por_persona=precio,
        capacidad_min=cap_min,
        capacidad_max=cap_max,
        intensidad=intensidad,
        accesible=accesible,
        alergenos=alergenos,
        opciones_sin=opciones_sin,
        categorias=categorias,
        motivos=motivos,
        es_ejemplo=es_ejemplo,
        fuente=fuente,
    )
