from typing import Any
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.usuarios.regras import Papel
from tests.modulos.catalogo.ajudantes import cadastrar, criar_categoria, entrar_como

URL = "/catalogo/itens"


async def _criar_item(
    cliente: AsyncClient, categoria_id: str, nome: str, **extra: Any
) -> dict[str, Any]:
    corpo = {"categoria_id": categoria_id, "nome": nome, "preco_centavos": 2590, **extra}
    resposta = await cliente.post(URL, json=corpo)
    assert resposta.status_code == 201, resposta.text
    dados: dict[str, Any] = resposta.json()
    return dados


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("GET", URL),
        ("POST", URL),
        ("PUT", f"{URL}/{uuid4()}"),
        ("PATCH", f"{URL}/{uuid4()}/disponibilidade"),
        ("DELETE", f"{URL}/{uuid4()}"),
        ("PUT", f"/catalogo/categorias/{uuid4()}/itens/ordem"),
    ],
)
async def test_exige_login(cliente: AsyncClient, metodo: str, caminho: str) -> None:
    assert (await cliente.request(metodo, caminho, json={})).status_code == 401


async def test_fluxo_completo(cliente: AsyncClient, commits: list[None]) -> None:
    await cadastrar(cliente)
    lanches = await criar_categoria(cliente, "Lanches")
    bebidas = await criar_categoria(cliente, "Bebidas")
    commits.clear()

    burger = await _criar_item(cliente, lanches["id"], "X-Burger", descricao="Pão e carne")
    bacon = await _criar_item(cliente, lanches["id"], "X-Bacon", preco_centavos=2990)
    assert burger == {
        "id": burger["id"],
        "categoria_id": lanches["id"],
        "nome": "X-Burger",
        "descricao": "Pão e carne",
        "preco_centavos": 2590,
        "disponivel": True,
        "posicao": 0,
    }

    editado = await cliente.put(
        f"{URL}/{burger['id']}",
        json={"categoria_id": lanches["id"], "nome": "X-Burger", "preco_centavos": 2790},
    )
    assert editado.status_code == 200
    assert (editado.json()["preco_centavos"], editado.json()["descricao"]) == (2790, None)

    pausado = await cliente.patch(
        f"{URL}/{bacon['id']}/disponibilidade", json={"disponivel": False}
    )
    assert pausado.json()["disponivel"] is False

    ordem = await cliente.put(
        f"/catalogo/categorias/{lanches['id']}/itens/ordem",
        json={"ids": [bacon["id"], burger["id"]]},
    )
    assert [i["nome"] for i in ordem.json()] == ["X-Bacon", "X-Burger"]

    movido = await cliente.put(
        f"{URL}/{burger['id']}",
        json={"categoria_id": bebidas["id"], "nome": "X-Burger", "preco_centavos": 2790},
    )
    assert (movido.json()["categoria_id"], movido.json()["posicao"]) == (bebidas["id"], 0)

    assert (await cliente.delete(f"{URL}/{bacon['id']}")).status_code == 204
    assert len(commits) == 7, "toda escrita precisa confirmar a transação"

    lista = await cliente.get(URL)
    assert [i["nome"] for i in lista.json()] == ["X-Burger"]
    filtrada = await cliente.get(URL, params={"categoria_id": lanches["id"]})
    assert filtrada.json() == []


async def test_atendente_pausa_mas_nao_edita(cliente: AsyncClient, sessao: AsyncSession) -> None:
    tenant = await cadastrar(cliente)
    lanches = await criar_categoria(cliente, "Lanches")
    item = await _criar_item(cliente, lanches["id"], "X-Burger")
    await entrar_como(cliente, sessao, tenant, Papel.ATENDENTE)

    pausa = await cliente.patch(f"{URL}/{item['id']}/disponibilidade", json={"disponivel": False})
    assert pausa.status_code == 200
    assert (await cliente.get(URL)).status_code == 200
    edicao = await cliente.put(
        f"{URL}/{item['id']}",
        json={"categoria_id": lanches["id"], "nome": "Barato", "preco_centavos": 1},
    )
    assert edicao.status_code == 403
    assert (await cliente.post(URL, json={})).status_code == 403
    assert (await cliente.delete(f"{URL}/{item['id']}")).status_code == 403


async def test_entregador_nao_ve_itens(cliente: AsyncClient, sessao: AsyncSession) -> None:
    tenant: UUID = await cadastrar(cliente)
    await entrar_como(cliente, sessao, tenant, Papel.ENTREGADOR)

    assert (await cliente.get(URL)).status_code == 403


async def test_erros_de_validacao(cliente: AsyncClient) -> None:
    await cadastrar(cliente)
    lanches = await criar_categoria(cliente, "Lanches")

    preco = await cliente.post(
        URL, json={"categoria_id": lanches["id"], "nome": "X-Burger", "preco_centavos": 0}
    )
    categoria = await cliente.post(
        URL, json={"categoria_id": str(uuid4()), "nome": "X-Burger", "preco_centavos": 100}
    )

    assert (preco.status_code, preco.json()["erro"]["codigo"]) == (422, "preco_invalido")
    assert (categoria.status_code, categoria.json()["erro"]["codigo"]) == (
        404,
        "categoria_nao_encontrada",
    )


async def test_categoria_com_itens_responde_409(cliente: AsyncClient) -> None:
    await cadastrar(cliente)
    lanches = await criar_categoria(cliente, "Lanches")
    await _criar_item(cliente, lanches["id"], "X-Burger")

    resposta = await cliente.delete(f"/catalogo/categorias/{lanches['id']}")

    assert resposta.status_code == 409
    assert resposta.json()["erro"]["codigo"] == "categoria_com_itens"


async def test_item_de_outro_restaurante_responde_404(cliente: AsyncClient) -> None:
    await cadastrar(cliente, "a")
    lanches_a = await criar_categoria(cliente, "Lanches")
    item_a = await _criar_item(cliente, lanches_a["id"], "X-Burger")
    cliente.cookies.clear()
    await cadastrar(cliente, "b")
    lanches_b = await criar_categoria(cliente, "Lanches")

    alvo = f"{URL}/{item_a['id']}"
    respostas = [
        await cliente.put(
            alvo, json={"categoria_id": lanches_b["id"], "nome": "Hack", "preco_centavos": 1}
        ),
        await cliente.patch(f"{alvo}/disponibilidade", json={"disponivel": False}),
        await cliente.delete(alvo),
    ]

    assert [r.status_code for r in respostas] == [404, 404, 404]
    assert (await cliente.get(URL)).json() == []
