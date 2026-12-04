import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.restaurantes.regras import NomeInvalido, SlugIndisponivel, SlugInvalido
from mesa7.modulos.restaurantes.servico import criar_restaurante


async def test_cria_com_slug_gerado_do_nome(sessao: AsyncSession) -> None:
    restaurante = await criar_restaurante(sessao, nome="  Lanchonete do Zé  ")

    assert restaurante.nome == "Lanchonete do Zé"
    assert restaurante.slug == "lanchonete-do-ze"
    assert restaurante.id is not None


async def test_nomes_iguais_ganham_slugs_numerados(sessao: AsyncSession) -> None:
    primeiro = await criar_restaurante(sessao, nome="Zé Lanches")
    segundo = await criar_restaurante(sessao, nome="Zé Lanches")
    terceiro = await criar_restaurante(sessao, nome="ZÉ LANCHES!")

    assert [primeiro.slug, segundo.slug, terceiro.slug] == [
        "ze-lanches",
        "ze-lanches-2",
        "ze-lanches-3",
    ]


async def test_usa_slug_escolhido_pelo_dono(sessao: AsyncSession) -> None:
    restaurante = await criar_restaurante(sessao, nome="Lanchonete do Zé", slug="zeburguer")

    assert restaurante.slug == "zeburguer"


async def test_slug_escolhido_invalido_e_recusado(sessao: AsyncSession) -> None:
    with pytest.raises(SlugInvalido):
        await criar_restaurante(sessao, nome="Zé", slug="Zé Burguer")


async def test_slug_escolhido_ocupado_nao_ganha_numero(sessao: AsyncSession) -> None:
    # Se o dono escolheu o endereço, avisamos do conflito em vez de trocar por "-2" escondido.
    await criar_restaurante(sessao, nome="Zé", slug="zeburguer")

    with pytest.raises(SlugIndisponivel):
        await criar_restaurante(sessao, nome="Outro", slug="zeburguer")


@pytest.mark.parametrize("nome", ["", "   ", "A", "x" * 101])
async def test_nome_invalido_e_recusado(sessao: AsyncSession, nome: str) -> None:
    with pytest.raises(NomeInvalido):
        await criar_restaurante(sessao, nome=nome)
