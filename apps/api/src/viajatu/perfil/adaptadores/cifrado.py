"""Cifrado autenticado de P4 con AES-256-GCM (ADR-03).

La clave llega por la variable P4_ENCRYPTION_KEY y nunca se guarda en la base. Cada valor cifrado lleva un
byte de versión de clave, un nonce aleatorio de 12 bytes y la etiqueta de autenticación.
"""

import base64
import binascii
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_VERSION_DE_CLAVE = b"\x01"
_NONCE = 12
_ETIQUETA = 16
COMO_GENERAR = 'genera una con: python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"'


class ClaveInvalida(ValueError):
    """La clave falta o no tiene el formato esperado. El mensaje nunca incluye la clave."""


class DatosIlegibles(ValueError):
    """El valor cifrado no corresponde a esta clave o a este perfil, o fue alterado."""


class CifradorAESGCM:
    def __init__(self, clave: bytes) -> None:
        if len(clave) != 32:
            raise ClaveInvalida("P4_ENCRYPTION_KEY debe tener 32 bytes")
        self._aead = AESGCM(clave)

    @classmethod
    def desde_entorno(cls, valor: str | None) -> "CifradorAESGCM":
        if not valor:
            raise ClaveInvalida(f"Falta P4_ENCRYPTION_KEY, la clave que cifra P4 fuera de la base; {COMO_GENERAR}")
        try:
            clave = base64.urlsafe_b64decode(valor.strip() + "=" * (-len(valor.strip()) % 4))
        except (binascii.Error, ValueError):
            clave = b""
        if len(clave) != 32:
            raise ClaveInvalida(f"P4_ENCRYPTION_KEY debe ser una clave de 32 bytes en base64url; {COMO_GENERAR}")
        return cls(clave)

    def cifrar(self, datos: bytes, contexto: bytes) -> bytes:
        nonce = os.urandom(_NONCE)
        return _VERSION_DE_CLAVE + nonce + self._aead.encrypt(nonce, datos, contexto)

    def descifrar(self, cifrado: bytes, contexto: bytes) -> bytes:
        if cifrado[:1] != _VERSION_DE_CLAVE or len(cifrado) < 1 + _NONCE + _ETIQUETA:
            raise DatosIlegibles("formato de P4 cifrado desconocido")
        try:
            return self._aead.decrypt(cifrado[1 : 1 + _NONCE], cifrado[1 + _NONCE :], contexto)
        except InvalidTag:
            raise DatosIlegibles("P4 no corresponde a esta clave o a este perfil") from None
