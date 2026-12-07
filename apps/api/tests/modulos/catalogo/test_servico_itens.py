from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.tenancy import definir_tenant
from mesa7.modulos.autenticacao.servico import DadosDeCadastro, cadastrar
from mesa7.modulos.catalogo import regras
from mesa7.modulos.catalogo.models import Categoria
from mesa7.modulos.catalogo.regras import (
    CategoriaComItens,
    LimiteDeItens,
    OrdemInvalida,
    PrecoInvalido,
)
from mesa7.modulos.catalogo.servico import (
    CategoriaNaoEncontrada,
    DadosDoItem,
    ItemNaoEncontrado,
    atualizar_item,
    criar_categoria,
    criar_item,
    definir_disponibilidade,
    listar_categorias,
    listar_itens,
    remover_categoria,
    remover_item,
    reordenar_categorias,
    reordenar_itens,
)


async def _restaurante(sessao: AsyncSession, letra: str) -> UUID:
    _, restaurante = await cadastrar(
        sessao,
        DadosDeCadastro(
            restaurante_nome=f"Loja {letra}",
            nome=f"Dono {letra}",
            email=f"{letra}@loja-{letra}.com.br",
            senha="senha-forte-123",
        ),
    )
    return restaurante.id


@pytest.fixture
async def loja(sessao: AsyncSession) -> UUID:
    tenant = await _restaurante(sessao, "a")
    await definir_tenant(sessao, tenant)
    return tenant


@pytest.fixture
async def lanches(sessao: AsyncSession, loja: UUID) -> Categoria:
    return await criar_categoria(sessao, loja, "Lanches")


@pytest.fixture
async def bebidas(sessao: AsyncSession, loja: UUID) -> Categoria:
    return await criar_categoria(sessao, loja, "Bebidas")


def _item(categoria: Categoria, nome: str, preco: int = 2590, descricao: str | None = None):  # type: ignore[no-untyped-def]
    return DadosDoItem(
        categoria_id=categoria.id, nome=nome, preco_centavos=preco, descricao=descricao
    )


# ---------- criar e listar ----------


async def test_cria_item_no_fim_da_categoria(
    sessao: AsyncSession, loja: UUID, lanches: Categoria, bebidas: Categoria
) -> None:
    await criar_item(sessao, loja, _item(lanches, "X-Burger"))
    await criar_item(sessao, loja, _item(bebidas, "Refrigerante lata", 600))
    x_salada = await criar_item(
        sessao, loja, _item(lanches, "  X  Salada ", 2890, "  Pão, carne e salada  ")
    )

    assert (x_salada.nome, x_salada.descricao, x_salada.posicao) == (
        "X Salada",
        "Pão, carne e salada",
        1,
    )
    assert x_salada.disponivel is True
    # Cada categoria tem a própria contagem de posição.
    assert [(i.nome, i.posicao) for i in await listar_itens(sessao, loja, bebidas.id)] == [
        ("Refrigerante lata", 0)
    ]


async def test_lista_na_ordem_do_cardapio(
    sessao: AsyncSession, loja: UUID, lanches: Categoria, bebidas: Categoria
) -> None:
    await criar_item(sessao, loja, _item(bebidas, "Suco"))
    await criar_item(sessao, loja, _item(lanches, "X-Burger"))
    await criar_item(sessao, loja, _item(lanches, "X-Bacon"))
    await reordenar_categorias(sessao, loja, [bebidas.id, lanches.id])

    nomes = [i.nome for i in await listar_itens(sessao, loja)]

    assert nomes == ["Suco", "X-Burger", "X-Bacon"]


async def test_preco_invalido(sessao: AsyncSession, loja: UUID, lanches: Categoria) -> None:
    with pytest.raises(PrecoInvalido):
        await criar_item(sessao, loja, _item(lanches, "X-Burger", 0))


async def test_categoria_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    dados = DadosDoItem(categoria_id=uuid4(), nome="X-Burger", preco_centavos=2590)
    with pytest.raises(CategoriaNaoEncontrada):
        await criar_item(sessao, loja, dados)


async def test_limite_de_itens(
    sessao: AsyncSession, loja: UUID, lanches: Categoria, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(regras, "ITENS_MAXIMO", 1)
    await criar_item(sessao, loja, _item(lanches, "X-Burger"))

    with pytest.raises(LimiteDeItens):
        await criar_item(sessao, loja, _item(lanches, "X-Bacon"))


# ---------- atualizar ----------


async def test_atualiza_dados(sessao: AsyncSession, loja: UUID, lanches: Categoria) -> None:
    item = await criar_item(sessao, loja, _item(lanches, "X-Burguer", 2500, "antigo"))

    await atualizar_item(sessao, loja, item.id, _item(lanches, "X-Burger", 2790, None))

    atualizado = (await listar_itens(sessao, loja))[0]
    assert (atualizado.nome, atualizado.preco_centavos, atualizado.descricao) == (
        "X-Burger",
        2790,
        None,
    )
    assert atualizado.posicao == 0


async def test_mudar_de_categoria_vai_para_o_fim(
    sessao: AsyncSession, loja: UUID, lanches: Categoria, bebidas: Categoria
) -> None:
    await criar_item(sessao, loja, _item(bebidas, "Suco"))
    milkshake = await criar_item(sessao, loja, _item(lanches, "Milkshake"))

    await atualizar_item(sessao, loja, milkshake.id, _item(bebidas, "Milkshake"))

    assert [(i.nome, i.posicao) for i in await listar_itens(sessao, loja, bebidas.id)] == [
        ("Suco", 0),
        ("Milkshake", 1),
    ]


async def test_atualizar_inexistente(sessao: AsyncSession, loja: UUID, lanches: Categoria) -> None:
    with pytest.raises(ItemNaoEncontrado):
        await atualizar_item(sessao, loja, uuid4(), _item(lanches, "X-Burger"))


# ---------- disponibilidade e remoção ----------


async def test_pausa_e_volta(sessao: AsyncSession, loja: UUID, lanches: Categoria) -> None:
    item = await criar_item(sessao, loja, _item(lanches, "X-Burger"))

    await definir_disponibilidade(sessao, loja, item.id, disponivel=False)
    assert (await listar_itens(sessao, loja))[0].disponivel is False

    await definir_disponibilidade(sessao, loja, item.id, disponivel=True)
    assert (await listar_itens(sessao, loja))[0].disponivel is True


async def test_remove_item(sessao: AsyncSession, loja: UUID, lanches: Categoria) -> None:
    item = await criar_item(sessao, loja, _item(lanches, "X-Burger"))

    await remover_item(sessao, loja, item.id)

    assert await listar_itens(sessao, loja) == []


async def test_categoria_com_itens_nao_pode_ser_removida(
    sessao: AsyncSession, loja: UUID, lanches: Categoria
) -> None:
    await criar_item(sessao, loja, _item(lanches, "X-Burger"))

    with pytest.raises(CategoriaComItens):
        await remover_categoria(sessao, loja, lanches.id)

    # Nada se perdeu e a sessão continua utilizável.
    assert [c.nome for c in await listar_categorias(sessao, loja)] == ["Lanches"]
    assert len(await listar_itens(sessao, loja)) == 1


# ---------- reordenar ----------


async def test_reordena_itens_da_categoria(
    sessao: AsyncSession, loja: UUID, lanches: Categoria
) -> None:
    a = await criar_item(sessao, loja, _item(lanches, "X-Burger"))
    b = await criar_item(sessao, loja, _item(lanches, "X-Bacon"))

    resultado = await reordenar_itens(sessao, loja, lanches.id, [b.id, a.id])

    assert [(i.nome, i.posicao) for i in resultado] == [("X-Bacon", 0), ("X-Burger", 1)]


async def test_reordenar_com_item_de_outra_categoria(
    sessao: AsyncSession, loja: UUID, lanches: Categoria, bebidas: Categoria
) -> None:
    a = await criar_item(sessao, loja, _item(lanches, "X-Burger"))
    suco = await criar_item(sessao, loja, _item(bebidas, "Suco"))

    with pytest.raises(OrdemInvalida):
        await reordenar_itens(sessao, loja, lanches.id, [a.id, suco.id])


async def test_reordenar_categoria_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(CategoriaNaoEncontrada):
        await reordenar_itens(sessao, loja, uuid4(), [])


# ---------- isolamento ----------


async def test_nao_mexe_em_item_de_outro_restaurante(sessao: AsyncSession) -> None:
    a = await _restaurante(sessao, "a")
    b = await _restaurante(sessao, "b")
    await definir_tenant(sessao, a)
    categoria_a = await criar_categoria(sessao, a, "Lanches")
    item_a = await criar_item(sessao, a, _item(categoria_a, "X-Burger"))

    await definir_tenant(sessao, b)
    categoria_b = await criar_categoria(sessao, b, "Lanches")
    with pytest.raises(ItemNaoEncontrado):
        await atualizar_item(sessao, b, item_a.id, _item(categoria_b, "Hackeado"))
    with pytest.raises(ItemNaoEncontrado):
        await definir_disponibilidade(sessao, b, item_a.id, disponivel=False)
    with pytest.raises(ItemNaoEncontrado):
        await remover_item(sessao, b, item_a.id)
    # Nem usar a categoria do outro restaurante para criar item.
    with pytest.raises(CategoriaNaoEncontrada):
        await criar_item(sessao, b, _item(categoria_a, "Intruso"))
    assert await listar_itens(sessao, b) == []
