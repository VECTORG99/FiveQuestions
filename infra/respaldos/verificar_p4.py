"""Verifica que P4 siga cifrada dentro de un respaldo (#39, HD-FQ-PRIV-001).

Lee de la entrada estándar los datos de `perfil_version` tal como los escribe
`pg_restore --data-only --table=perfil_version --file=-` y revisa cada fila:

- `p4_cifrado` tiene el formato del cifrador de la API (perfil/adaptadores/cifrado.py): un byte de versión de clave
  0x01, un nonce de 12 bytes y la etiqueta de 16 bytes de AES-GCM.
- Ningún campo de la fila trae en claro los términos de P4 que se pasan como argumentos, tampoco dentro de los bytes de
  `p4_cifrado`. En el volcado, un bytea sale en hexadecimal (`\\x616c...`): buscar el texto sin decodificarlo no
  encontraría nada, por eso se decodifica.

    pg_restore ... | python3 verificar_p4.py --perfil <id> alergia-alimentaria gluten

`--autoprueba` corre el control negativo: el verificador debe aceptar un valor cifrado y rechazar uno en claro.
Sale con 0 si todo está bien y con 1 si encuentra un problema, sin imprimir nunca el contenido de P4.
"""

import argparse
import sys
from collections.abc import Iterable

VERSION_DE_CLAVE = 0x01
LARGO_MINIMO = 1 + 12 + 16  # versión, nonce y etiqueta de AES-GCM


def _filas(lineas: Iterable[str]) -> tuple[list[str], list[list[str]]]:
    """Las columnas y las filas del bloque COPY de perfil_version, en el formato de texto de PostgreSQL."""
    columnas: list[str] = []
    filas: list[list[str]] = []
    dentro = False
    for linea in lineas:
        linea = linea.rstrip("\n")
        if linea.startswith("COPY ") and "perfil_version (" in linea:
            columnas = [c.strip() for c in linea.split("(", 1)[1].split(")", 1)[0].split(",")]
            dentro = True
        elif dentro and linea == "\\.":
            dentro = False
        elif dentro:
            filas.append(linea.split("\t"))
    return columnas, filas


def _bytea(valor: str) -> bytes | None:
    """Un bytea del COPY de texto: `\\x` (la barra va escapada) seguido de hexadecimal."""
    for prefijo in ("\\\\x", "\\x"):
        if valor.startswith(prefijo):
            try:
                return bytes.fromhex(valor[len(prefijo) :])
            except ValueError:
                return None
    return None


def problemas(lineas: Iterable[str], terminos: list[str], perfil: str | None) -> list[str]:
    columnas, filas = _filas(lineas)
    if "p4_cifrado" not in columnas:
        return ["el respaldo no trae la tabla perfil_version con su columna p4_cifrado"]
    indice = columnas.index("p4_cifrado")
    claves = [t.lower().encode("utf-8") for t in terminos]
    encontrados: list[str] = []
    ids = set()
    for numero, fila in enumerate(filas, start=1):
        ids.add(fila[0])
        cifrado = _bytea(fila[indice]) if indice < len(fila) else None
        if cifrado is None:
            encontrados.append(f"fila {numero}: p4_cifrado no es un bytea")
            continue
        if len(cifrado) < LARGO_MINIMO or cifrado[0] != VERSION_DE_CLAVE:
            encontrados.append(f"fila {numero}: p4_cifrado no tiene el formato del cifrado AES-GCM de la API")
        en_claro = [c for c in claves if c in cifrado.lower()]
        en_texto = [t for t in terminos if any(t.lower() in campo.lower() for campo in fila)]
        if en_claro or en_texto:
            encontrados.append(f"fila {numero}: trae P4 en claro")  # sin repetir cuál, para no imprimir P4
    if perfil and perfil not in ids:
        encontrados.append("el respaldo no trae las respuestas del perfil del simulacro")
    if not filas:
        encontrados.append("el respaldo no trae respuestas de ningún perfil")
    return encontrados


def _autoprueba() -> list[str]:
    """Control negativo: sin él, un verificador que nunca encuentra nada parecería correcto."""
    encabezado = "COPY public.perfil_version (perfil_id, version, p4_cifrado) FROM stdin;"
    cifrado = "\\\\x01" + "ab" * 40
    en_claro = "\\\\x" + b'{"p4": "alergia-alimentaria", "alergenos": ["gluten"]}'.hex()
    terminos = ["alergia-alimentaria", "gluten"]
    fallas = []
    if problemas([encabezado, f"p-1\t1\t{cifrado}", "\\."], terminos, "p-1"):
        fallas.append("rechazó un valor cifrado")
    if not problemas([encabezado, f"p-1\t1\t{en_claro}", "\\."], terminos, "p-1"):
        fallas.append("aceptó P4 en claro guardada como bytea")
    if not problemas([encabezado, "p-1\t1\talergia-alimentaria", "\\."], terminos, "p-1"):
        fallas.append("aceptó P4 en claro como texto")
    if not problemas([encabezado, "p-1\t1\t\\\\x", "\\."], terminos, "p-1"):
        fallas.append("aceptó un p4_cifrado vacío")
    return fallas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("terminos", nargs="*", help="valores de P4 que no deben aparecer en claro")
    parser.add_argument("--perfil", help="id de un perfil que debe estar en el respaldo")
    parser.add_argument("--autoprueba", action="store_true", help="corre solo el control negativo")
    args = parser.parse_args(argv)
    if args.autoprueba:
        fallas = _autoprueba()
        for falla in fallas:
            print(f"autoprueba: el verificador {falla}", file=sys.stderr)
        return 1 if fallas else 0
    if not args.terminos:
        parser.error("indica al menos un valor de P4 que buscar")
    encontrados = problemas(sys.stdin, args.terminos, args.perfil)
    for problema in encontrados:
        print(problema, file=sys.stderr)
    return 1 if encontrados else 0


if __name__ == "__main__":
    sys.exit(main())
