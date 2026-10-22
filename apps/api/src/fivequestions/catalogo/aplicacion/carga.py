"""Carga del catálogo (#15): valida todo antes de escribir y deja la base intacta si algo falla."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from fivequestions.catalogo.aplicacion.consulta import RepositorioCatalogo
from fivequestions.catalogo.dominio.servicio import Destino, ServicioTuristico
from fivequestions.catalogo.dominio.validacion import ErrorDeRegistro, validar_registro


@dataclass(frozen=True, slots=True)
class ResultadoCarga:
    destinos: int
    servicios: int
    de_ejemplo: int


class CargaRechazada(Exception):
    """La carga no escribió nada: trae todos los errores encontrados, con fila, campo y motivo."""

    def __init__(self, errores: Sequence[ErrorDeRegistro]) -> None:
        self.errores = list(errores)
        super().__init__(f"{len(self.errores)} error(es) en el catálogo; no se cargó nada")


class DatosDeEjemploNoPermitidos(Exception):
    """El archivo trae servicios marcados como datos de ejemplo y la carga no los admitió."""

    def __init__(self, cantidad: int) -> None:
        self.cantidad = cantidad
        super().__init__(f"{cantidad} servicio(s) de ejemplo; se cargan solo si se permiten de forma explícita")


class CargarCatalogo:
    """Carga idempotente: un servicio con el mismo id se actualiza en vez de duplicarse."""

    def __init__(self, repositorio: RepositorioCatalogo) -> None:
        self._repositorio = repositorio

    def ejecutar(
        self,
        destinos: Iterable[Mapping[str, object]],
        servicios: Iterable[Mapping[str, object]],
        *,
        permitir_ejemplo: bool = False,
    ) -> ResultadoCarga:
        """Valida todo y guarda en una transacción.

        Los servicios marcados `es_ejemplo` solo entran con `permitir_ejemplo`, así los datos ilustrativos no
        llegan por descuido a una base real.
        """
        errores: list[ErrorDeRegistro] = []
        lista_destinos = self._destinos(destinos, errores)
        ids_destino = {d.id for d in lista_destinos} | {d.id for d in self._repositorio.destinos()}

        lista: list[ServicioTuristico] = []
        vistos: dict[str, int] = {}
        for fila, registro in enumerate(servicios, start=1):
            resultado = validar_registro(registro, fila)
            if isinstance(resultado, list):
                errores.extend(resultado)
                continue
            if resultado.destino not in ids_destino:
                motivo = f"el destino «{resultado.destino}» no existe en la carga ni en la base"
                errores.append(ErrorDeRegistro(fila, "destino", motivo))
                continue
            if resultado.id in vistos:
                motivo = f"repite el id «{resultado.id}» de la fila {vistos[resultado.id]}"
                errores.append(ErrorDeRegistro(fila, "id", motivo))
                continue
            vistos[resultado.id] = fila
            lista.append(resultado)

        if errores:
            raise CargaRechazada(errores)
        de_ejemplo = sum(1 for s in lista if s.es_ejemplo)
        if de_ejemplo and not permitir_ejemplo:
            raise DatosDeEjemploNoPermitidos(de_ejemplo)
        self._repositorio.guardar(lista_destinos, lista)
        return ResultadoCarga(len(lista_destinos), len(lista), de_ejemplo)

    @staticmethod
    def _destinos(registros: Iterable[Mapping[str, object]], errores: list[ErrorDeRegistro]) -> list[Destino]:
        lista: list[Destino] = []
        vistos: dict[str, int] = {}
        for fila, registro in enumerate(registros, start=1):
            id_destino, nombre = registro.get("id"), registro.get("nombre")
            if not isinstance(id_destino, str) or not id_destino.strip():
                errores.append(ErrorDeRegistro(fila, "id", "el destino necesita un identificador", hoja="destinos"))
            elif not isinstance(nombre, str) or not nombre.strip():
                errores.append(ErrorDeRegistro(fila, "nombre", "el destino necesita un nombre", hoja="destinos"))
            elif id_destino.strip() in vistos:
                motivo = f"repite el destino «{id_destino.strip()}» de la fila {vistos[id_destino.strip()]}"
                errores.append(ErrorDeRegistro(fila, "id", motivo, hoja="destinos"))
            else:
                vistos[id_destino.strip()] = fila
                lista.append(Destino(id_destino.strip(), nombre.strip()))
        return lista
