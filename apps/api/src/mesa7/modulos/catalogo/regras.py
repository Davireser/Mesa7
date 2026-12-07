"""Regras puras do catálogo."""

from collections.abc import Collection, Sequence
from uuid import UUID

from mesa7.core.erros import Conflito, Invalido

NOME_CATEGORIA_MINIMO = 2
NOME_CATEGORIA_MAXIMO = 60
# Barreira contra abuso; um cardápio real raramente passa de 20 categorias.
CATEGORIAS_MAXIMO = 100


class NomeDeCategoriaInvalido(Invalido):
    codigo = "nome_invalido"


class NomeDeCategoriaEmUso(Conflito):
    codigo = "categoria_em_uso"


class LimiteDeCategorias(Conflito):
    codigo = "limite_de_categorias"


class OrdemInvalida(Invalido):
    codigo = "ordem_invalida"


def normalizar_nome_categoria(nome: str) -> str:
    """Tira espaços sobrando (inclusive tabs e quebras de linha) e valida o tamanho."""
    nome = " ".join(nome.split())
    if not NOME_CATEGORIA_MINIMO <= len(nome) <= NOME_CATEGORIA_MAXIMO:
        raise NomeDeCategoriaInvalido(
            f"O nome da categoria precisa ter entre {NOME_CATEGORIA_MINIMO} e "
            f"{NOME_CATEGORIA_MAXIMO} caracteres."
        )
    return nome


def verificar_limite_de_categorias(quantidade_atual: int) -> None:
    if quantidade_atual >= CATEGORIAS_MAXIMO:
        raise LimiteDeCategorias(f"O cardápio pode ter no máximo {CATEGORIAS_MAXIMO} categorias.")


def validar_nova_ordem(existentes: Collection[UUID], nova: Sequence[UUID]) -> None:
    """A nova ordem precisa conter cada categoria do restaurante exatamente uma vez."""
    if len(nova) != len(set(nova)) or set(nova) != set(existentes):
        raise OrdemInvalida(
            "A ordem enviada não bate com as categorias do cardápio. Recarregue a página."
        )
