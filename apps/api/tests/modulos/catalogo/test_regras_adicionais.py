from uuid import uuid4

import pytest

from mesa7.modulos.catalogo.regras import (
    ESCOLHAS_MAXIMO,
    GRUPOS_POR_ITEM_MAXIMO,
    GruposDoItemInvalidos,
    LimitesDeEscolhaInvalidos,
    NomeDeGrupoInvalido,
    NomeDeOpcaoInvalido,
    PrecoInvalido,
    normalizar_nome_grupo,
    normalizar_nome_opcao,
    validar_grupos_do_item,
    validar_limites_de_escolha,
    validar_preco_opcao,
)

# ---------- grupo ----------


def test_normaliza_nome_do_grupo() -> None:
    assert normalizar_nome_grupo("  Ponto   da carne ") == "Ponto da carne"


@pytest.mark.parametrize("nome", ["", "X", "g" * 61])
def test_rejeita_nome_do_grupo(nome: str) -> None:
    with pytest.raises(NomeDeGrupoInvalido, match="entre 2 e 60"):
        normalizar_nome_grupo(nome)


@pytest.mark.parametrize(
    ("minimo", "maximo"),
    [(0, 1), (1, 1), (0, 5), (2, 3), (ESCOLHAS_MAXIMO, ESCOLHAS_MAXIMO)],
)
def test_aceita_limites_de_escolha(minimo: int, maximo: int) -> None:
    validar_limites_de_escolha(minimo, maximo)


@pytest.mark.parametrize(
    ("minimo", "maximo", "trecho"),
    [
        (-1, 1, "mínimo"),
        (0, 0, "máximo"),
        (3, 2, "maior que o máximo"),
        (0, ESCOLHAS_MAXIMO + 1, "máximo"),
    ],
)
def test_rejeita_limites_de_escolha(minimo: int, maximo: int, trecho: str) -> None:
    with pytest.raises(LimitesDeEscolhaInvalidos, match=trecho):
        validar_limites_de_escolha(minimo, maximo)


# ---------- opção ----------


@pytest.mark.parametrize(
    ("nome", "esperado"), [("P", "P"), ("  Bacon ", "Bacon"), ("Sem  cebola", "Sem cebola")]
)
def test_normaliza_nome_da_opcao(nome: str, esperado: str) -> None:
    # Uma letra é válida: tamanhos P, M, G.
    assert normalizar_nome_opcao(nome) == esperado


@pytest.mark.parametrize("nome", ["", "   ", "o" * 61])
def test_rejeita_nome_da_opcao(nome: str) -> None:
    with pytest.raises(NomeDeOpcaoInvalido, match="entre 1 e 60"):
        normalizar_nome_opcao(nome)


@pytest.mark.parametrize("preco", [0, 400, 1_000_000])
def test_aceita_preco_da_opcao(preco: int) -> None:
    # 0 é normal aqui: "mal passado", "sem cebola".
    validar_preco_opcao(preco)


@pytest.mark.parametrize("preco", [-1, 1_000_001])
def test_rejeita_preco_da_opcao(preco: int) -> None:
    with pytest.raises(PrecoInvalido, match=r"R\$ 0,00 e R\$ 10\.000,00"):
        validar_preco_opcao(preco)


# ---------- grupos de um item ----------


def test_grupos_do_item_validos() -> None:
    validar_grupos_do_item([uuid4(), uuid4()])
    validar_grupos_do_item([])


def test_grupos_do_item_repetidos() -> None:
    grupo = uuid4()
    with pytest.raises(GruposDoItemInvalidos, match="mais de uma vez"):
        validar_grupos_do_item([grupo, grupo])


def test_grupos_do_item_demais() -> None:
    with pytest.raises(GruposDoItemInvalidos, match=str(GRUPOS_POR_ITEM_MAXIMO)):
        validar_grupos_do_item([uuid4() for _ in range(GRUPOS_POR_ITEM_MAXIMO + 1)])
