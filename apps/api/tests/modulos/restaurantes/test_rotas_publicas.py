from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.restaurantes.repositorio import RepositorioRestaurantes
from mesa7.modulos.restaurantes.servico import criar_restaurante


async def test_mostra_dados_publicos_do_restaurante(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await criar_restaurante(sessao, nome="Zé Lanches")

    resposta = await cliente.get("/publico/restaurantes/ze-lanches")

    assert resposta.status_code == 200
    # Só campos públicos: nada de id interno, status ou datas.
    assert resposta.json() == {"nome": "Zé Lanches", "slug": "ze-lanches"}


async def test_slug_com_maiusculas_encontra_o_restaurante(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await criar_restaurante(sessao, nome="Zé Lanches")

    resposta = await cliente.get("/publico/restaurantes/Ze-Lanches")

    assert resposta.status_code == 200


async def test_restaurante_inexistente_responde_404(cliente: AsyncClient) -> None:
    resposta = await cliente.get("/publico/restaurantes/nao-existe")

    assert resposta.status_code == 404
    assert resposta.json() == {
        "erro": {
            "codigo": "restaurante_nao_encontrado",
            "mensagem": "Restaurante não encontrado.",
        }
    }


async def test_restaurante_inativo_parece_inexistente(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await RepositorioRestaurantes(sessao).adicionar(
        Restaurante(nome="Fechou", slug="fechou", ativo=False)
    )

    resposta = await cliente.get("/publico/restaurantes/fechou")

    assert resposta.status_code == 404
