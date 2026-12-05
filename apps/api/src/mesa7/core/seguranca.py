"""Primitivas de segurança: hash de senha (argon2id) e tokens de sessão."""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Parâmetros padrão do argon2-cffi (perfil RFC 9106 de baixo consumo de memória).
_hasher = PasswordHasher()


def gerar_hash_senha(senha: str) -> str:
    return _hasher.hash(senha)


def verificar_senha(senha: str, hash_: str) -> bool:
    """Compara em tempo constante. Hash inválido/corrompido conta como senha errada."""
    try:
        return _hasher.verify(hash_, senha)
    except (VerificationError, InvalidHashError):
        return False


def precisa_novo_hash(hash_: str) -> bool:
    """True se o hash foi gerado com parâmetros antigos e deve ser refeito no próximo login."""
    return _hasher.check_needs_rehash(hash_)


def gerar_token_de_sessao() -> str:
    """Token opaco com 256 bits de entropia, seguro para ir no cookie."""
    return secrets.token_urlsafe(32)


def hash_do_token(token: str) -> str:
    """O banco guarda só o hash: vazar a tabela de sessões não entrega sessões válidas.

    SHA-256 basta aqui (sem salt/argon2) porque o token já é aleatório e longo.
    """
    return hashlib.sha256(token.encode()).hexdigest()


# Hash de uma senha qualquer, usado para gastar o mesmo tempo quando o e-mail não existe.
HASH_FICTICIO = gerar_hash_senha(secrets.token_urlsafe(16))
