"""Regras puras do restaurante: o slug é o endereço público (mesa7.app/<slug>)."""

import re
import unicodedata
from collections.abc import Container
from itertools import count

from mesa7.core.erros import Conflito, Invalido

TAMANHO_MINIMO = 3
TAMANHO_MAXIMO = 50
NOME_TAMANHO_MINIMO = 2
NOME_TAMANHO_MAXIMO = 100

_FORMATO = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_NAO_ALFANUMERICO = re.compile(r"[^a-z0-9]+")
_COMPLEMENTO = "restaurante"

# Caminhos do próprio app que não podem virar endereço de restaurante.
SLUGS_RESERVADOS = frozenset(
    {
        "admin", "ajuda", "api", "app", "cadastro", "conta", "contato", "docs",
        "entrar", "entregador", "login", "logout", "mesa7", "painel", "pedido",
        "pedidos", "precos", "privacidade", "publico", "sair", "saude", "static",
        "suporte", "termos", "www",
    }
)  # fmt: skip


class SlugInvalido(Invalido):
    """O slug não pode ser usado como endereço do restaurante."""

    codigo = "slug_invalido"


class SlugIndisponivel(Conflito):
    """Outro restaurante já usa este endereço."""

    codigo = "slug_indisponivel"


class NomeInvalido(Invalido):
    codigo = "nome_invalido"


def normalizar_nome(nome: str) -> str:
    """Tira espaços sobrando (inclusive tabs e quebras de linha) e valida o tamanho."""
    nome = " ".join(nome.split())
    if not NOME_TAMANHO_MINIMO <= len(nome) <= NOME_TAMANHO_MAXIMO:
        raise NomeInvalido(
            f"O nome precisa ter entre {NOME_TAMANHO_MINIMO} e {NOME_TAMANHO_MAXIMO} caracteres."
        )
    return nome


def validar_slug(slug: str) -> None:
    if not TAMANHO_MINIMO <= len(slug) <= TAMANHO_MAXIMO:
        raise SlugInvalido(
            f"O endereço precisa ter entre {TAMANHO_MINIMO} e {TAMANHO_MAXIMO} caracteres."
        )
    if not _FORMATO.fullmatch(slug):
        raise SlugInvalido(
            "Use só letras minúsculas sem acento, números e hífens entre as palavras."
        )
    if slug in SLUGS_RESERVADOS:
        raise SlugInvalido(f"O endereço '{slug}' é reservado pelo Mesa 7.")


def gerar_slug(nome: str) -> str:
    """Sugere um slug válido a partir do nome do restaurante."""
    texto = nome.replace("&", " e ")
    # NFKD separa a letra do acento ("é" vira "e" + acento combinante); o ascii descarta o acento.
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    slug = _NAO_ALFANUMERICO.sub("-", texto.lower()).strip("-")
    if not slug:
        raise SlugInvalido("O nome precisa ter pelo menos uma letra ou número.")

    slug = _cortar(slug, TAMANHO_MAXIMO)
    if len(slug) < TAMANHO_MINIMO or slug in SLUGS_RESERVADOS:
        slug = _cortar(f"{slug}-{_COMPLEMENTO}", TAMANHO_MAXIMO)

    validar_slug(slug)
    return slug


def proximo_slug_disponivel(base: str, ocupados: Container[str]) -> str:
    """Devolve `base` ou, se ocupado, `base-2`, `base-3`... sem passar do tamanho máximo."""
    if base not in ocupados:
        return base
    for numero in count(2):
        sufixo = f"-{numero}"
        candidato = _cortar(base, TAMANHO_MAXIMO - len(sufixo)) + sufixo
        if candidato not in ocupados:
            return candidato
    raise AssertionError("inalcançável")  # pragma: no cover


def _cortar(slug: str, tamanho: int) -> str:
    return slug[:tamanho].rstrip("-")
