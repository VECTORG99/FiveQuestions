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


class CargarCatalogo:
    """Carga idempotente: un servicio con el mismo id se actualiza en vez de duplicarse."""

    def __init__(self, repositorio: RepositorioCatalogo) -> None:
        self._repositorio = repositorio

    def ejecutar(
        self, destinos: Iterable[Mapping[str, object]], servicios: Iterable[Mapping[str, object]]
    ) -> ResultadoCarga:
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
                errores.append(
                    ErrorDeRegistro(fila, "id", f"repite el id «{resultado.id}» de la fila {vistos[resultado.id]}")
                )
                continue
            vistos[resultado.id] = fila
            lista.append(resultado)

        if errores:
            raise CargaRechazada(errores)
        self._repositorio.guardar(lista_destinos, lista)
        return ResultadoCarga(len(lista_destinos), len(lista), sum(1 for s in lista if s.es_ejemplo))

    @staticmethod
    def _destinos(registros: Iterable[Mapping[str, object]], errores: list[ErrorDeRegistro]) -> list[Destino]:
        lista: list[Destino] = []
        for fila, registro in enumerate(registros, start=1):
            id_destino, nombre = registro.get("id"), registro.get("nombre")
            if not isinstance(id_destino, str) or not id_destino.strip():
                errores.append(ErrorDeRegistro(fila, "id", "el destino necesita un identificador", hoja="destinos"))
            elif not isinstance(nombre, str) or not nombre.strip():
                errores.append(ErrorDeRegistro(fila, "nombre", "el destino necesita un nombre", hoja="destinos"))
            else:
                lista.append(Destino(id_destino.strip(), nombre.strip()))
        return lista
