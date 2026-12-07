from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.usuarios.regras import Papel
from tests.modulos.catalogo.ajudantes import cadastrar, criar_categoria, entrar_como

GRUPOS = "/catalogo/grupos"
OPCOES = "/catalogo/opcoes"


async def _post(cliente: AsyncClient, url: str, corpo: dict[str, Any]) -> dict[str, Any]:
    resposta = await cliente.post(url, json=corpo)
    assert resposta.status_code == 201, resposta.text
    dados: dict[str, Any] = resposta.json()
    return dados


async def _item(cliente: AsyncClient) -> dict[str, Any]:
    lanches = await criar_categoria(cliente, "Lanches")
    corpo = {"categoria_id": lanches["id"], "nome": "X-Burger", "preco_centavos": 2590}
    return await _post(cliente, "/catalogo/itens", corpo)


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("GET", GRUPOS),
        ("POST", GRUPOS),
        ("PUT", f"{GRUPOS}/{uuid4()}"),
        ("DELETE", f"{GRUPOS}/{uuid4()}"),
        ("POST", f"{GRUPOS}/{uuid4()}/opcoes"),
        ("PUT", f"{GRUPOS}/{uuid4()}/opcoes/ordem"),
        ("PUT", f"{OPCOES}/{uuid4()}"),
        ("PATCH", f"{OPCOES}/{uuid4()}/disponibilidade"),
        ("DELETE", f"{OPCOES}/{uuid4()}"),
        ("GET", f"/catalogo/itens/{uuid4()}/grupos"),
        ("PUT", f"/catalogo/itens/{uuid4()}/grupos"),
    ],
)
async def test_exige_login(cliente: AsyncClient, metodo: str, caminho: str) -> None:
    assert (await cliente.request(metodo, caminho, json={})).status_code == 401


async def test_fluxo_completo(cliente: AsyncClient, commits: list[None]) -> None:
    await cadastrar(cliente)
    burger = await _item(cliente)
    commits.clear()

    ponto = await _post(cliente, GRUPOS, {"nome": "Ponto da carne", "minimo": 1, "maximo": 1})
    extras = await _post(cliente, GRUPOS, {"nome": "Adicionais", "minimo": 0, "maximo": 5})
    assert ponto == {"id": ponto["id"], "nome": "Ponto da carne", "minimo": 1, "maximo": 1}

    mal = await _post(
        cliente, f"{GRUPOS}/{ponto['id']}/opcoes", {"nome": "Mal passado", "preco_centavos": 0}
    )
    bem = await _post(
        cliente, f"{GRUPOS}/{ponto['id']}/opcoes", {"nome": "Bem passado", "preco_centavos": 0}
    )
    bacon = await _post(
        cliente, f"{GRUPOS}/{extras['id']}/opcoes", {"nome": "Bacon", "preco_centavos": 400}
    )
    assert bacon == {
        "id": bacon["id"],
        "grupo_id": extras["id"],
        "nome": "Bacon",
        "preco_centavos": 400,
        "disponivel": True,
        "posicao": 0,
    }

    editado = await cliente.put(
        f"{GRUPOS}/{extras['id']}", json={"nome": "Adicionais", "minimo": 0, "maximo": 3}
    )
    assert editado.json()["maximo"] == 3
    opcao = await cliente.put(
        f"{OPCOES}/{bacon['id']}", json={"nome": "Bacon", "preco_centavos": 500}
    )
    assert opcao.json()["preco_centavos"] == 500
    pausa = await cliente.patch(
        f"{OPCOES}/{bacon['id']}/disponibilidade", json={"disponivel": False}
    )
    assert pausa.json()["disponivel"] is False
    ordem = await cliente.put(
        f"{GRUPOS}/{ponto['id']}/opcoes/ordem", json={"ids": [bem["id"], mal["id"]]}
    )
    assert [o["nome"] for o in ordem.json()] == ["Bem passado", "Mal passado"]

    ligados = await cliente.put(
        f"/catalogo/itens/{burger['id']}/grupos", json={"ids": [ponto["id"], extras["id"]]}
    )
    assert [g["nome"] for g in ligados.json()] == ["Ponto da carne", "Adicionais"]

    sobra = await _post(cliente, GRUPOS, {"nome": "Sobra", "minimo": 0, "maximo": 1})
    assert (await cliente.delete(f"{GRUPOS}/{sobra['id']}")).status_code == 204
    assert (await cliente.delete(f"{OPCOES}/{mal['id']}")).status_code == 204
    assert len(commits) == 13, "toda escrita precisa confirmar a transação"

    grupos = (await cliente.get(GRUPOS)).json()
    assert [(g["nome"], [o["nome"] for o in g["opcoes"]]) for g in grupos] == [
        ("Adicionais", ["Bacon"]),
        ("Ponto da carne", ["Bem passado"]),
    ]
    do_item = await cliente.get(f"/catalogo/itens/{burger['id']}/grupos")
    assert [g["nome"] for g in do_item.json()] == ["Ponto da carne", "Adicionais"]


async def test_atendente_pausa_opcao_mas_nao_edita(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    tenant = await cadastrar(cliente)
    burger = await _item(cliente)
    grupo = await _post(cliente, GRUPOS, {"nome": "Adicionais", "minimo": 0, "maximo": 5})
    bacon = await _post(
        cliente, f"{GRUPOS}/{grupo['id']}/opcoes", {"nome": "Bacon", "preco_centavos": 400}
    )
    await entrar_como(cliente, sessao, tenant, Papel.ATENDENTE)

    pausa = await cliente.patch(
        f"{OPCOES}/{bacon['id']}/disponibilidade", json={"disponivel": False}
    )
    assert pausa.status_code == 200
    assert (await cliente.get(GRUPOS)).status_code == 200
    assert (await cliente.get(f"/catalogo/itens/{burger['id']}/grupos")).status_code == 200
    proibidas = [
        await cliente.post(GRUPOS, json={"nome": "X", "minimo": 0, "maximo": 1}),
        await cliente.put(f"{GRUPOS}/{grupo['id']}", json={"nome": "X", "minimo": 0, "maximo": 1}),
        await cliente.delete(f"{GRUPOS}/{grupo['id']}"),
        await cliente.post(
            f"{GRUPOS}/{grupo['id']}/opcoes", json={"nome": "X", "preco_centavos": 0}
        ),
        await cliente.put(f"{OPCOES}/{bacon['id']}", json={"nome": "Bacon", "preco_centavos": 1}),
        await cliente.delete(f"{OPCOES}/{bacon['id']}"),
        await cliente.put(f"/catalogo/itens/{burger['id']}/grupos", json={"ids": []}),
    ]
    assert [r.status_code for r in proibidas] == [403] * len(proibidas)


async def test_entregador_nao_ve_grupos(cliente: AsyncClient, sessao: AsyncSession) -> None:
    tenant = await cadastrar(cliente)
    await entrar_como(cliente, sessao, tenant, Papel.ENTREGADOR)

    assert (await cliente.get(GRUPOS)).status_code == 403


async def test_erros(cliente: AsyncClient) -> None:
    await cadastrar(cliente)
    burger = await _item(cliente)
    grupo = await _post(cliente, GRUPOS, {"nome": "Adicionais", "minimo": 0, "maximo": 5})
    await cliente.put(f"/catalogo/itens/{burger['id']}/grupos", json={"ids": [grupo["id"]]})

    respostas = {
        "limites": await cliente.post(GRUPOS, json={"nome": "Ponto", "minimo": 2, "maximo": 1}),
        "nome": await cliente.post(GRUPOS, json={"nome": "adicionais", "minimo": 0, "maximo": 1}),
        "preco": await cliente.post(
            f"{GRUPOS}/{grupo['id']}/opcoes", json={"nome": "Bacon", "preco_centavos": -1}
        ),
        "em uso": await cliente.delete(f"{GRUPOS}/{grupo['id']}"),
        "repetido": await cliente.put(
            f"/catalogo/itens/{burger['id']}/grupos", json={"ids": [grupo["id"], grupo["id"]]}
        ),
        "inexistente": await cliente.put(
            f"/catalogo/itens/{burger['id']}/grupos", json={"ids": [str(uuid4())]}
        ),
    }

    assert {k: (r.status_code, r.json()["erro"]["codigo"]) for k, r in respostas.items()} == {
        "limites": (422, "limites_de_escolha_invalidos"),
        "nome": (409, "grupo_em_uso"),
        "preco": (422, "preco_invalido"),
        "em uso": (409, "grupo_ligado_a_itens"),
        "repetido": (422, "grupos_do_item_invalidos"),
        "inexistente": (404, "grupo_nao_encontrado"),
    }


async def test_grupo_de_outro_restaurante_responde_404(cliente: AsyncClient) -> None:
    await cadastrar(cliente, "a")
    grupo_a = await _post(cliente, GRUPOS, {"nome": "Adicionais", "minimo": 0, "maximo": 5})
    bacon_a = await _post(
        cliente, f"{GRUPOS}/{grupo_a['id']}/opcoes", {"nome": "Bacon", "preco_centavos": 400}
    )
    cliente.cookies.clear()
    await cadastrar(cliente, "b")
    burger_b = await _item(cliente)

    respostas = [
        await cliente.put(
            f"{GRUPOS}/{grupo_a['id']}", json={"nome": "Hack", "minimo": 0, "maximo": 1}
        ),
        await cliente.delete(f"{GRUPOS}/{grupo_a['id']}"),
        await cliente.post(
            f"{GRUPOS}/{grupo_a['id']}/opcoes", json={"nome": "X", "preco_centavos": 0}
        ),
        await cliente.put(f"{OPCOES}/{bacon_a['id']}", json={"nome": "Hack", "preco_centavos": 0}),
        await cliente.patch(
            f"{OPCOES}/{bacon_a['id']}/disponibilidade", json={"disponivel": False}
        ),
        await cliente.delete(f"{OPCOES}/{bacon_a['id']}"),
        await cliente.put(
            f"/catalogo/itens/{burger_b['id']}/grupos", json={"ids": [grupo_a["id"]]}
        ),
    ]

    assert [r.status_code for r in respostas] == [404] * len(respostas)
    assert (await cliente.get(GRUPOS)).json() == []
