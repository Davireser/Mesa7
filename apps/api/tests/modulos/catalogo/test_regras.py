from uuid import uuid4

import pytest

from mesa7.modulos.catalogo.regras import (
    CATEGORIAS_MAXIMO,
    ITENS_MAXIMO,
    DescricaoInvalida,
    LimiteDeCategorias,
    LimiteDeItens,
    NomeDeCategoriaInvalido,
    NomeDeItemInvalido,
    OrdemInvalida,
    PrecoInvalido,
    normalizar_descricao,
    normalizar_nome_categoria,
    normalizar_nome_item,
    validar_nova_ordem,
    validar_preco_centavos,
    verificar_limite_de_categorias,
    verificar_limite_de_itens,
)

# ---------- nome ----------


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Lanches", "Lanches"),
        ("  Bebidas  ", "Bebidas"),
        ("Porções\t para \n dividir", "Porções para dividir"),
        ("Xs", "Xs"),
        ("x" * 60, "x" * 60),
    ],
)
def test_normaliza_nome(entrada: str, esperado: str) -> None:
    assert normalizar_nome_categoria(entrada) == esperado


@pytest.mark.parametrize("entrada", ["", "   ", "X", " X ", "x" * 61])
def test_rejeita_nome_fora_do_tamanho(entrada: str) -> None:
    with pytest.raises(NomeDeCategoriaInvalido, match="entre 2 e 60 caracteres"):
        normalizar_nome_categoria(entrada)


# ---------- limite ----------


def test_aceita_ate_o_limite() -> None:
    verificar_limite_de_categorias(CATEGORIAS_MAXIMO - 1)


def test_barra_acima_do_limite() -> None:
    with pytest.raises(LimiteDeCategorias, match=str(CATEGORIAS_MAXIMO)):
        verificar_limite_de_categorias(CATEGORIAS_MAXIMO)


# ---------- ordem ----------


def test_nova_ordem_valida_e_uma_permutacao() -> None:
    a, b, c = uuid4(), uuid4(), uuid4()
    validar_nova_ordem({a, b, c}, [c, a, b])


def test_ordem_vazia_sem_categorias() -> None:
    validar_nova_ordem(set(), [])


def test_ordem_com_categoria_faltando() -> None:
    a, b = uuid4(), uuid4()
    with pytest.raises(OrdemInvalida):
        validar_nova_ordem({a, b}, [a])


def test_ordem_com_categoria_desconhecida() -> None:
    # Ex.: id de outro restaurante. Não pode entrar na ordem.
    a = uuid4()
    with pytest.raises(OrdemInvalida):
        validar_nova_ordem({a}, [a, uuid4()])


def test_ordem_com_repeticao() -> None:
    a, b = uuid4(), uuid4()
    with pytest.raises(OrdemInvalida):
        validar_nova_ordem({a, b}, [a, b, a])


# ---------- itens ----------


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [("X-Burger", "X-Burger"), ("  X  Salada ", "X Salada"), ("y" * 80, "y" * 80)],
)
def test_normaliza_nome_do_item(entrada: str, esperado: str) -> None:
    assert normalizar_nome_item(entrada) == esperado


@pytest.mark.parametrize("entrada", ["", "X", "y" * 81])
def test_rejeita_nome_do_item(entrada: str) -> None:
    with pytest.raises(NomeDeItemInvalido, match="entre 2 e 80 caracteres"):
        normalizar_nome_item(entrada)


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (None, None),
        ("", None),
        ("   \n ", None),
        ("  Pão, carne e queijo  ", "Pão, carne e queijo"),
        ("Linha 1\nLinha 2", "Linha 1\nLinha 2"),  # quebra de linha é intencional
        ("d" * 500, "d" * 500),
    ],
)
def test_normaliza_descricao(entrada: str | None, esperado: str | None) -> None:
    assert normalizar_descricao(entrada) == esperado


def test_rejeita_descricao_longa() -> None:
    with pytest.raises(DescricaoInvalida, match="500"):
        normalizar_descricao("d" * 501)


@pytest.mark.parametrize("preco", [1, 2590, 1_000_000])
def test_aceita_preco(preco: int) -> None:
    validar_preco_centavos(preco)


@pytest.mark.parametrize("preco", [0, -1, 1_000_001])
def test_rejeita_preco(preco: int) -> None:
    with pytest.raises(PrecoInvalido, match=r"R\$ 0,01 e R\$ 10\.000,00"):
        validar_preco_centavos(preco)


def test_limite_de_itens() -> None:
    verificar_limite_de_itens(ITENS_MAXIMO - 1)
    with pytest.raises(LimiteDeItens):
        verificar_limite_de_itens(ITENS_MAXIMO)
