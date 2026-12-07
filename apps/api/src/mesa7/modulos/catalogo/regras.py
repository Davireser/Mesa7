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
        raise OrdemInvalida("A ordem enviada não bate com o cardápio atual. Recarregue a página.")


# ---------- itens ----------

NOME_ITEM_MINIMO = 2
NOME_ITEM_MAXIMO = 80
DESCRICAO_MAXIMO = 500
PRECO_MINIMO_CENTAVOS = 1
# R$ 10.000,00: acima disso é quase certo erro de digitação (vírgula esquecida).
PRECO_MAXIMO_CENTAVOS = 1_000_000
ITENS_MAXIMO = 1000


class NomeDeItemInvalido(Invalido):
    codigo = "nome_invalido"


class DescricaoInvalida(Invalido):
    codigo = "descricao_invalida"


class PrecoInvalido(Invalido):
    codigo = "preco_invalido"


class LimiteDeItens(Conflito):
    codigo = "limite_de_itens"


def normalizar_nome_item(nome: str) -> str:
    nome = " ".join(nome.split())
    if not NOME_ITEM_MINIMO <= len(nome) <= NOME_ITEM_MAXIMO:
        raise NomeDeItemInvalido(
            f"O nome do item precisa ter entre {NOME_ITEM_MINIMO} e {NOME_ITEM_MAXIMO} caracteres."
        )
    return nome


def normalizar_descricao(descricao: str | None) -> str | None:
    """Descrição vazia vira None. Quebras de linha internas ficam (o dono pode querer listar)."""
    if descricao is None or not descricao.strip():
        return None
    descricao = descricao.strip()
    if len(descricao) > DESCRICAO_MAXIMO:
        raise DescricaoInvalida(f"A descrição pode ter no máximo {DESCRICAO_MAXIMO} caracteres.")
    return descricao


def validar_preco_centavos(preco_centavos: int) -> None:
    # Item grátis entra como adicional; aqui um 0 é mais provável de ser engano.
    if not PRECO_MINIMO_CENTAVOS <= preco_centavos <= PRECO_MAXIMO_CENTAVOS:
        raise PrecoInvalido("O preço precisa ficar entre R$ 0,01 e R$ 10.000,00.")


def verificar_limite_de_itens(quantidade_atual: int) -> None:
    if quantidade_atual >= ITENS_MAXIMO:
        raise LimiteDeItens(f"O cardápio pode ter no máximo {ITENS_MAXIMO} itens.")


class CategoriaComItens(Conflito):
    codigo = "categoria_com_itens"
