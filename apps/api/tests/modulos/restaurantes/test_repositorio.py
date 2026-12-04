import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.restaurantes.regras import SlugIndisponivel
from mesa7.modulos.restaurantes.repositorio import RepositorioRestaurantes


@pytest.fixture
def repo(sessao: AsyncSession) -> RepositorioRestaurantes:
    return RepositorioRestaurantes(sessao)


async def test_adiciona_e_busca_por_slug(repo: RepositorioRestaurantes) -> None:
    await repo.adicionar(Restaurante(nome="Zé Lanches", slug="ze-lanches"))

    encontrado = await repo.buscar_ativo_por_slug("ze-lanches")

    assert encontrado is not None
    assert encontrado.nome == "Zé Lanches"
    assert encontrado.ativo is True


async def test_busca_slug_inexistente_devolve_none(repo: RepositorioRestaurantes) -> None:
    assert await repo.buscar_ativo_por_slug("nao-existe") is None


async def test_restaurante_inativo_nao_e_encontrado(repo: RepositorioRestaurantes) -> None:
    await repo.adicionar(Restaurante(nome="Fechou", slug="fechou", ativo=False))

    assert await repo.buscar_ativo_por_slug("fechou") is None


async def test_slug_duplicado_vira_conflito_de_dominio(repo: RepositorioRestaurantes) -> None:
    await repo.adicionar(Restaurante(nome="Zé Lanches", slug="ze-lanches"))

    with pytest.raises(SlugIndisponivel):
        await repo.adicionar(Restaurante(nome="Outro Zé", slug="ze-lanches"))

    # A sessão continua utilizável depois do conflito (o erro não "envenena" a transação).
    assert await repo.buscar_ativo_por_slug("ze-lanches") is not None


async def test_lista_slugs_da_mesma_familia(repo: RepositorioRestaurantes) -> None:
    for slug in ["ze-lanches", "ze-lanches-2", "ze-lanches-chapa", "zeca", "outro"]:
        await repo.adicionar(Restaurante(nome=slug, slug=slug))

    familia = await repo.slugs_da_familia("ze-lanches")

    assert familia == {"ze-lanches", "ze-lanches-2", "ze-lanches-chapa"}


async def test_banco_recusa_slug_invalido_mesmo_sem_passar_pela_regra(
    sessao: AsyncSession,
) -> None:
    with pytest.raises(IntegrityError, match="ck_restaurantes_slug_formato"):
        await sessao.execute(
            text("INSERT INTO restaurantes (nome, slug) VALUES ('X', 'Slug Inválido')")
        )
