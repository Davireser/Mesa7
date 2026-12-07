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


# ---------- adicionais e variações ----------

NOME_GRUPO_MINIMO = 2
NOME_GRUPO_MAXIMO = 60
NOME_OPCAO_MINIMO = 1  # tamanhos "P", "M", "G"
NOME_OPCAO_MAXIMO = 60
ESCOLHAS_MAXIMO = 50
GRUPOS_MAXIMO = 100
OPCOES_POR_GRUPO_MAXIMO = 50
GRUPOS_POR_ITEM_MAXIMO = 20


class NomeDeGrupoInvalido(Invalido):
    codigo = "nome_invalido"


class NomeDeGrupoEmUso(Conflito):
    codigo = "grupo_em_uso"


class LimitesDeEscolhaInvalidos(Invalido):
    codigo = "limites_de_escolha_invalidos"


class LimiteDeGrupos(Conflito):
    codigo = "limite_de_grupos"


class GrupoLigadoAItens(Conflito):
    codigo = "grupo_ligado_a_itens"


class NomeDeOpcaoInvalido(Invalido):
    codigo = "nome_invalido"


class NomeDeOpcaoEmUso(Conflito):
    codigo = "opcao_em_uso"


class LimiteDeOpcoes(Conflito):
    codigo = "limite_de_opcoes"


class GruposDoItemInvalidos(Invalido):
    codigo = "grupos_do_item_invalidos"


def normalizar_nome_grupo(nome: str) -> str:
    nome = " ".join(nome.split())
    if not NOME_GRUPO_MINIMO <= len(nome) <= NOME_GRUPO_MAXIMO:
        raise NomeDeGrupoInvalido(
            f"O nome do grupo precisa ter entre {NOME_GRUPO_MINIMO} e {NOME_GRUPO_MAXIMO} "
            "caracteres."
        )
    return nome


def validar_limites_de_escolha(minimo: int, maximo: int) -> None:
    """Quantas opções o cliente escolhe no grupo. Ex.: ponto da carne = 1 e 1 (obrigatório)."""
    if minimo < 0:
        raise LimitesDeEscolhaInvalidos("O mínimo de escolhas não pode ser negativo.")
    if not 1 <= maximo <= ESCOLHAS_MAXIMO:
        raise LimitesDeEscolhaInvalidos(
            f"O máximo de escolhas precisa ficar entre 1 e {ESCOLHAS_MAXIMO}."
        )
    if minimo > maximo:
        raise LimitesDeEscolhaInvalidos("O mínimo de escolhas não pode ser maior que o máximo.")


def normalizar_nome_opcao(nome: str) -> str:
    nome = " ".join(nome.split())
    if not NOME_OPCAO_MINIMO <= len(nome) <= NOME_OPCAO_MAXIMO:
        raise NomeDeOpcaoInvalido(
            f"O nome da opção precisa ter entre {NOME_OPCAO_MINIMO} e {NOME_OPCAO_MAXIMO} "
            "caracteres."
        )
    return nome


def validar_preco_opcao(preco_centavos: int) -> None:
    # Diferente do item: R$ 0,00 é comum ("mal passado", "sem cebola").
    if not 0 <= preco_centavos <= PRECO_MAXIMO_CENTAVOS:
        raise PrecoInvalido("O preço da opção precisa ficar entre R$ 0,00 e R$ 10.000,00.")


def verificar_limite_de_grupos(quantidade_atual: int) -> None:
    if quantidade_atual >= GRUPOS_MAXIMO:
        raise LimiteDeGrupos(f"O cardápio pode ter no máximo {GRUPOS_MAXIMO} grupos.")


def verificar_limite_de_opcoes(quantidade_atual: int) -> None:
    if quantidade_atual >= OPCOES_POR_GRUPO_MAXIMO:
        raise LimiteDeOpcoes(f"Um grupo pode ter no máximo {OPCOES_POR_GRUPO_MAXIMO} opções.")


def validar_grupos_do_item(grupo_ids: Sequence[UUID]) -> None:
    if len(grupo_ids) != len(set(grupo_ids)):
        raise GruposDoItemInvalidos("Um grupo aparece mais de uma vez no item.")
    if len(grupo_ids) > GRUPOS_POR_ITEM_MAXIMO:
        raise GruposDoItemInvalidos(
            f"Um item pode ter no máximo {GRUPOS_POR_ITEM_MAXIMO} grupos de adicionais."
        )
