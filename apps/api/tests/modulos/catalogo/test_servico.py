from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.tenancy import definir_tenant
from mesa7.modulos.autenticacao.servico import DadosDeCadastro, cadastrar
from mesa7.modulos.catalogo import regras
from mesa7.modulos.catalogo.regras import (
    LimiteDeCategorias,
    NomeDeCategoriaEmUso,
    NomeDeCategoriaInvalido,
    OrdemInvalida,
)
from mesa7.modulos.catalogo.repositorio import RepositorioCategorias
from mesa7.modulos.catalogo.servico import (
    CategoriaNaoEncontrada,
    criar_categoria,
    listar_categorias,
    remover_categoria,
    renomear_categoria,
    reordenar_categorias,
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


async def _nomes(sessao: AsyncSession, tenant: UUID) -> list[str]:
    return [c.nome for c in await listar_categorias(sessao, tenant)]


# ---------- criar e listar ----------


async def test_cria_no_fim_do_cardapio(sessao: AsyncSession, loja: UUID) -> None:
    for nome in ["Lanches", "  Bebidas ", "Sobremesas"]:
        await criar_categoria(sessao, loja, nome)

    categorias = await listar_categorias(sessao, loja)

    assert [(c.nome, c.posicao) for c in categorias] == [
        ("Lanches", 0),
        ("Bebidas", 1),
        ("Sobremesas", 2),
    ]


async def test_nome_invalido(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(NomeDeCategoriaInvalido):
        await criar_categoria(sessao, loja, " x ")


async def test_nome_repetido_ignora_maiusculas(sessao: AsyncSession, loja: UUID) -> None:
    await criar_categoria(sessao, loja, "Lanches")

    with pytest.raises(NomeDeCategoriaEmUso, match="esse nome"):
        await criar_categoria(sessao, loja, "LANCHES")

    # A sessão continua utilizável depois do conflito (savepoint).
    await criar_categoria(sessao, loja, "Bebidas")
    assert await _nomes(sessao, loja) == ["Lanches", "Bebidas"]


async def test_restaurantes_diferentes_podem_repetir_nome(sessao: AsyncSession) -> None:
    a = await _restaurante(sessao, "a")
    b = await _restaurante(sessao, "b")

    await definir_tenant(sessao, a)
    await criar_categoria(sessao, a, "Lanches")
    await definir_tenant(sessao, b)
    await criar_categoria(sessao, b, "Lanches")

    assert await _nomes(sessao, b) == ["Lanches"]


async def test_limite_de_categorias(
    sessao: AsyncSession, loja: UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(regras, "CATEGORIAS_MAXIMO", 2)
    await criar_categoria(sessao, loja, "Lanches")
    await criar_categoria(sessao, loja, "Bebidas")

    with pytest.raises(LimiteDeCategorias):
        await criar_categoria(sessao, loja, "Sobremesas")


# ---------- renomear ----------


async def test_renomeia(sessao: AsyncSession, loja: UUID) -> None:
    categoria = await criar_categoria(sessao, loja, "Lanche")

    await renomear_categoria(sessao, loja, categoria.id, "  Lanches  ")

    assert await _nomes(sessao, loja) == ["Lanches"]


async def test_renomear_so_mudando_maiusculas(sessao: AsyncSession, loja: UUID) -> None:
    categoria = await criar_categoria(sessao, loja, "lanches")

    await renomear_categoria(sessao, loja, categoria.id, "Lanches")

    assert await _nomes(sessao, loja) == ["Lanches"]


async def test_renomear_para_nome_de_outra(sessao: AsyncSession, loja: UUID) -> None:
    await criar_categoria(sessao, loja, "Lanches")
    bebidas = await criar_categoria(sessao, loja, "Bebidas")

    with pytest.raises(NomeDeCategoriaEmUso):
        await renomear_categoria(sessao, loja, bebidas.id, "lanches")


async def test_renomear_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(CategoriaNaoEncontrada):
        await renomear_categoria(sessao, loja, uuid4(), "Lanches")


# ---------- remover ----------


async def test_remove(sessao: AsyncSession, loja: UUID) -> None:
    lanches = await criar_categoria(sessao, loja, "Lanches")
    await criar_categoria(sessao, loja, "Bebidas")

    await remover_categoria(sessao, loja, lanches.id)

    assert await _nomes(sessao, loja) == ["Bebidas"]


async def test_remover_inexistente(sessao: AsyncSession, loja: UUID) -> None:
    with pytest.raises(CategoriaNaoEncontrada):
        await remover_categoria(sessao, loja, uuid4())


# ---------- reordenar ----------


async def test_reordena(sessao: AsyncSession, loja: UUID) -> None:
    a = await criar_categoria(sessao, loja, "Lanches")
    b = await criar_categoria(sessao, loja, "Bebidas")
    c = await criar_categoria(sessao, loja, "Sobremesas")

    resultado = await reordenar_categorias(sessao, loja, [c.id, a.id, b.id])

    assert [(x.nome, x.posicao) for x in resultado] == [
        ("Sobremesas", 0),
        ("Lanches", 1),
        ("Bebidas", 2),
    ]
    assert await _nomes(sessao, loja) == ["Sobremesas", "Lanches", "Bebidas"]


async def test_reordenar_depois_de_remover_fecha_os_buracos(
    sessao: AsyncSession, loja: UUID
) -> None:
    a = await criar_categoria(sessao, loja, "Lanches")
    b = await criar_categoria(sessao, loja, "Bebidas")
    c = await criar_categoria(sessao, loja, "Sobremesas")
    await remover_categoria(sessao, loja, b.id)

    resultado = await reordenar_categorias(sessao, loja, [c.id, a.id])

    assert [x.posicao for x in resultado] == [0, 1]


async def test_reordenar_com_lista_errada(sessao: AsyncSession, loja: UUID) -> None:
    a = await criar_categoria(sessao, loja, "Lanches")
    await criar_categoria(sessao, loja, "Bebidas")

    with pytest.raises(OrdemInvalida):
        await reordenar_categorias(sessao, loja, [a.id])


# ---------- isolamento ----------


async def test_nao_mexe_em_categoria_de_outro_restaurante(sessao: AsyncSession) -> None:
    a = await _restaurante(sessao, "a")
    b = await _restaurante(sessao, "b")
    await definir_tenant(sessao, a)
    da_loja_a = await criar_categoria(sessao, a, "Lanches")

    await definir_tenant(sessao, b)
    with pytest.raises(CategoriaNaoEncontrada):
        await renomear_categoria(sessao, b, da_loja_a.id, "Hackeado")
    with pytest.raises(CategoriaNaoEncontrada):
        await remover_categoria(sessao, b, da_loja_a.id)
    with pytest.raises(OrdemInvalida):
        await reordenar_categorias(sessao, b, [da_loja_a.id])
    assert await listar_categorias(sessao, b) == []


async def test_repositorio_exige_sessao_do_mesmo_restaurante(sessao: AsyncSession) -> None:
    a = await _restaurante(sessao, "a")
    b = await _restaurante(sessao, "b")
    await definir_tenant(sessao, a)

    # Sem esta trava, o RLS esconderia as linhas e o erro viraria um 404 confuso.
    with pytest.raises(RuntimeError, match="tenant"):
        RepositorioCategorias(sessao, b)
