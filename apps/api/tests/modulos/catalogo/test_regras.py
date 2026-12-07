from uuid import uuid4

import pytest

from mesa7.modulos.catalogo.regras import (
    CATEGORIAS_MAXIMO,
    LimiteDeCategorias,
    NomeDeCategoriaInvalido,
    OrdemInvalida,
    normalizar_nome_categoria,
    validar_nova_ordem,
    verificar_limite_de_categorias,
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
