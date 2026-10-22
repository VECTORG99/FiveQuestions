"""Token anónimo del perfil (ADR-08).

Son 256 bits aleatorios que se entregan una sola vez al crear el perfil. La base guarda solo su SHA-256: con
esa entropía no hace falta un hash lento, y un volcado de la base no sirve para entrar a ningún perfil.
"""

import hashlib
import hmac
import secrets


def nuevo_token() -> str:
    return secrets.token_urlsafe(32)


def hash_del_token(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def token_valido(token: str, hash_guardado: bytes) -> bool:
    """Compara en tiempo constante."""
    return hmac.compare_digest(hash_del_token(token), hash_guardado)
