from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.tenancy import definir_tenant
from mesa7.modulos.catalogo import regras
from mesa7.modulos.catalogo.models import Item
from mesa7.modulos.catalogo.regras import (
    GrupoLigadoAItens,
    GruposDoItemInvalidos,
    LimiteDeGrupos,
    LimiteDeOpcoes,
    LimitesDeEscolhaInvalidos,
    NomeDeGrupoEmUso,
    NomeDeOpcaoEmUso,
    OrdemInvalida,
)
from mesa7.modulos.catalogo.servico import (
    DadosDaOpcao,
    DadosDoGrupo,
    DadosDoItem,
    GrupoNaoEncontrado,
    ItemNaoEncontrado,
    OpcaoNaoEncontrada,
    atualizar_grupo,
    atualizar_opcao,
    criar_categoria,
    criar_grupo,
    criar_item,
    criar_opcao,
    definir_disponibilidade_da_opcao,
    definir_grupos_do_item,
    grupos_do_item,
    listar_grupos,
    remover_grupo,
    remover_item,
    remover_opcao,
    reordenar_opcoes,
)
from tests.modulos.catalogo.ajudantes import criar_restaurante

PONTO = DadosDoGrupo(nome="Ponto da carne", minimo=1, maximo=1)
EXTRAS = DadosDoGrupo(nome="Adicionais", minimo=0, maximo=5)


@pytest.fixture
async def burger(sessao: AsyncSession, loja: UUID) -> Item:
    lanches = await criar_categoria(sessao, loja, "Lanches")
    dados = DadosDoItem(categoria_id=lanches.id, nome="X-Burger", preco_centavos=2590)
    return await criar_item(sessao, loja, dados)


async def _nomes_das_opcoes(sessao: AsyncSession, loja: UUID, grupo_id: UUID) -> list[str]:
    grupos = {g.grupo.id: g for g in await listar_grupos(sessao, loja)}
    return [o.nome for o in grupos[grupo_id].opcoes]


# ---------- grupos ----------


async def test_cria_e_lista_grupos_com_opcoes(sessao: AsyncSession, loja: UUID) -> None:
    ponto = await criar_grupo(sessao, loja, DadosDoGrupo(" Ponto  da carne ", 1, 1))
    extras = await criar_grupo(sessao, loja, EXTRAS)
    await criar_opcao(sessao, loja, ponto.id, DadosDaOpcao("Mal passado", 0))
    await criar_opcao(sessao, loja, ponto.id, DadosDaOpcao("Ao ponto", 0))
    bacon = await criar_opcao(sessao, loja, extras.id, DadosDaOpcao(" Bacon ", 400))

    grupos = await listar_grupos(sessao, loja)

    # Ordem alfabética: é o que facilita achar o grupo no painel.
    assert [g.grupo.nome for g in grupos] == ["Adicionais", "Ponto da carne"]
    assert [(o.nome, o.posicao) for o in grupos[1].opcoes] == [
        ("Mal passado", 0),
        ("Ao ponto", 1),
    ]
    assert (bacon.nome, bacon.preco_centavos, bacon.disponivel) == ("Bacon", 400, True)


async def test_nome_de_grupo_repetido(sessao: AsyncSession, loja: UUID) -> None:
    await criar_grupo(sessao, loja, EXTRAS)

    with pytest.raises(NomeDeGrupoEmUso):
        await criar_grupo(sessao, loja, DadosDoGrupo("ADICIONAIS", 0, 3))

    # A sessão continua utilizável depois do conflito.
    assert len(await listar_grupos(sessao, loja)) == 1


async def test_limites_invalidos(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(LimitesDeEscolhaInvalidos):
        await criar_grupo(sessao, loja, DadosDoGrupo("Ponto", 2, 1))


async def test_limite_de_grupos(
    sessao: AsyncSession, loja: UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(regras, "GRUPOS_MAXIMO", 1)
    await criar_grupo(sessao, loja, EXTRAS)

    with pytest.raises(LimiteDeGrupos):
        await criar_grupo(sessao, loja, PONTO)


async def test_atualiza_grupo(sessao: AsyncSession, loja: UUID) -> None:
    grupo = await criar_grupo(sessao, loja, EXTRAS)

    await atualizar_grupo(sessao, loja, grupo.id, DadosDoGrupo("Turbine seu lanche", 1, 3))

    atualizado = (await listar_grupos(sessao, loja))[0].grupo
    assert (atualizado.nome, atualizado.minimo, atualizado.maximo) == ("Turbine seu lanche", 1, 3)


async def test_renomear_para_nome_em_uso(sessao: AsyncSession, loja: UUID) -> None:
    await criar_grupo(sessao, loja, PONTO)
    extras = await criar_grupo(sessao, loja, EXTRAS)

    with pytest.raises(NomeDeGrupoEmUso):
        await atualizar_grupo(sessao, loja, extras.id, PONTO)


async def test_grupo_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(GrupoNaoEncontrado):
        await atualizar_grupo(sessao, loja, uuid4(), EXTRAS)
    with pytest.raises(GrupoNaoEncontrado):
        await criar_opcao(sessao, loja, uuid4(), DadosDaOpcao("Bacon", 400))


async def test_remover_grupo_leva_as_opcoes(sessao: AsyncSession, loja: UUID) -> None:
    grupo = await criar_grupo(sessao, loja, EXTRAS)
    await criar_opcao(sessao, loja, grupo.id, DadosDaOpcao("Bacon", 400))

    await remover_grupo(sessao, loja, grupo.id)

    assert await listar_grupos(sessao, loja) == []


async def test_grupo_usado_por_item_nao_pode_ser_removido(
    sessao: AsyncSession, loja: UUID, burger: Item
) -> None:
    grupo = await criar_grupo(sessao, loja, EXTRAS)
    await definir_grupos_do_item(sessao, loja, burger.id, [grupo.id])

    with pytest.raises(GrupoLigadoAItens):
        await remover_grupo(sessao, loja, grupo.id)

    assert len(await listar_grupos(sessao, loja)) == 1


# ---------- opções ----------


async def test_nome_de_opcao_repetido_no_mesmo_grupo(sessao: AsyncSession, loja: UUID) -> None:
    extras = await criar_grupo(sessao, loja, EXTRAS)
    outro = await criar_grupo(sessao, loja, DadosDoGrupo("Adicionais da porção", 0, 3))
    await criar_opcao(sessao, loja, extras.id, DadosDaOpcao("Bacon", 400))

    # Em outro grupo pode (e o preço pode até ser diferente).
    await criar_opcao(sessao, loja, outro.id, DadosDaOpcao("Bacon", 600))
    with pytest.raises(NomeDeOpcaoEmUso):
        await criar_opcao(sessao, loja, extras.id, DadosDaOpcao("bacon", 500))


async def test_limite_de_opcoes(
    sessao: AsyncSession, loja: UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(regras, "OPCOES_POR_GRUPO_MAXIMO", 1)
    extras = await criar_grupo(sessao, loja, EXTRAS)
    outro = await criar_grupo(sessao, loja, PONTO)
    await criar_opcao(sessao, loja, extras.id, DadosDaOpcao("Bacon", 400))

    # O limite é por grupo.
    await criar_opcao(sessao, loja, outro.id, DadosDaOpcao("Ao ponto", 0))
    with pytest.raises(LimiteDeOpcoes):
        await criar_opcao(sessao, loja, extras.id, DadosDaOpcao("Ovo", 300))


async def test_atualiza_pausa_e_remove_opcao(sessao: AsyncSession, loja: UUID) -> None:
    extras = await criar_grupo(sessao, loja, EXTRAS)
    bacon = await criar_opcao(sessao, loja, extras.id, DadosDaOpcao("Bacon", 400))
    ovo = await criar_opcao(sessao, loja, extras.id, DadosDaOpcao("Ovo", 300))

    await atualizar_opcao(sessao, loja, bacon.id, DadosDaOpcao("Bacon crocante", 500))
    await definir_disponibilidade_da_opcao(sessao, loja, bacon.id, disponivel=False)
    await remover_opcao(sessao, loja, ovo.id)

    opcoes = (await listar_grupos(sessao, loja))[0].opcoes
    assert [(o.nome, o.preco_centavos, o.disponivel) for o in opcoes] == [
        ("Bacon crocante", 500, False)
    ]


async def test_opcao_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(OpcaoNaoEncontrada):
        await atualizar_opcao(sessao, loja, uuid4(), DadosDaOpcao("Bacon", 400))
    with pytest.raises(OpcaoNaoEncontrada):
        await remover_opcao(sessao, loja, uuid4())


async def test_reordena_opcoes(sessao: AsyncSession, loja: UUID) -> None:
    ponto = await criar_grupo(sessao, loja, PONTO)
    mal = await criar_opcao(sessao, loja, ponto.id, DadosDaOpcao("Mal passado", 0))
    bem = await criar_opcao(sessao, loja, ponto.id, DadosDaOpcao("Bem passado", 0))

    await reordenar_opcoes(sessao, loja, ponto.id, [bem.id, mal.id])

    assert await _nomes_das_opcoes(sessao, loja, ponto.id) == ["Bem passado", "Mal passado"]


async def test_reordenar_opcoes_com_lista_errada(sessao: AsyncSession, loja: UUID) -> None:
    ponto = await criar_grupo(sessao, loja, PONTO)
    mal = await criar_opcao(sessao, loja, ponto.id, DadosDaOpcao("Mal passado", 0))
    await criar_opcao(sessao, loja, ponto.id, DadosDaOpcao("Bem passado", 0))

    with pytest.raises(OrdemInvalida):
        await reordenar_opcoes(sessao, loja, ponto.id, [mal.id])


# ---------- grupos de um item ----------


async def test_define_grupos_do_item_na_ordem(
    sessao: AsyncSession, loja: UUID, burger: Item
) -> None:
    ponto = await criar_grupo(sessao, loja, PONTO)
    extras = await criar_grupo(sessao, loja, EXTRAS)

    await definir_grupos_do_item(sessao, loja, burger.id, [ponto.id, extras.id])
    assert [g.nome for g in await grupos_do_item(sessao, loja, burger.id)] == [
        "Ponto da carne",
        "Adicionais",
    ]

    # Substitui a lista inteira: tirar um grupo é mandar a lista sem ele.
    await definir_grupos_do_item(sessao, loja, burger.id, [extras.id])
    assert [g.nome for g in await grupos_do_item(sessao, loja, burger.id)] == ["Adicionais"]

    await definir_grupos_do_item(sessao, loja, burger.id, [])
    assert await grupos_do_item(sessao, loja, burger.id) == []


async def test_grupos_do_item_repetidos(sessao: AsyncSession, loja: UUID, burger: Item) -> None:
    extras = await criar_grupo(sessao, loja, EXTRAS)

    with pytest.raises(GruposDoItemInvalidos):
        await definir_grupos_do_item(sessao, loja, burger.id, [extras.id, extras.id])


async def test_grupo_do_item_inexistente(sessao: AsyncSession, loja: UUID, burger: Item) -> None:
    extras = await criar_grupo(sessao, loja, EXTRAS)

    with pytest.raises(GrupoNaoEncontrado):
        await definir_grupos_do_item(sessao, loja, burger.id, [extras.id, uuid4()])
    # Nada foi gravado pela metade.
    assert await grupos_do_item(sessao, loja, burger.id) == []


async def test_item_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(ItemNaoEncontrado):
        await definir_grupos_do_item(sessao, loja, uuid4(), [])
    with pytest.raises(ItemNaoEncontrado):
        await grupos_do_item(sessao, loja, uuid4())


async def test_remover_item_solta_o_grupo(sessao: AsyncSession, loja: UUID, burger: Item) -> None:
    extras = await criar_grupo(sessao, loja, EXTRAS)
    await definir_grupos_do_item(sessao, loja, burger.id, [extras.id])

    await remover_item(sessao, loja, burger.id)

    # Sem o item, o grupo não está mais em uso e pode ser apagado.
    await remover_grupo(sessao, loja, extras.id)
    assert await listar_grupos(sessao, loja) == []


# ---------- isolamento ----------


async def test_nao_mexe_em_grupo_de_outro_restaurante(sessao: AsyncSession) -> None:
    a = await criar_restaurante(sessao, "a")
    b = await criar_restaurante(sessao, "b")
    await definir_tenant(sessao, a)
    grupo_a = await criar_grupo(sessao, a, EXTRAS)
    opcao_a = await criar_opcao(sessao, a, grupo_a.id, DadosDaOpcao("Bacon", 400))

    await definir_tenant(sessao, b)
    lanches_b = await criar_categoria(sessao, b, "Lanches")
    item_b = await criar_item(sessao, b, DadosDoItem(lanches_b.id, "X-Burger", 2590))
    with pytest.raises(GrupoNaoEncontrado):
        await atualizar_grupo(sessao, b, grupo_a.id, PONTO)
    with pytest.raises(GrupoNaoEncontrado):
        await criar_opcao(sessao, b, grupo_a.id, DadosDaOpcao("Intrusa", 0))
    with pytest.raises(OpcaoNaoEncontrada):
        await atualizar_opcao(sessao, b, opcao_a.id, DadosDaOpcao("Hack", 0))
    with pytest.raises(GrupoNaoEncontrado):
        await definir_grupos_do_item(sessao, b, item_b.id, [grupo_a.id])
    assert await listar_grupos(sessao, b) == []
