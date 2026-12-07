from typing import Any
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.seguranca import gerar_hash_senha
from mesa7.modulos.usuarios.models import Usuario
from mesa7.modulos.usuarios.regras import Papel
from mesa7.modulos.usuarios.repositorio import RepositorioUsuarios

URL = "/catalogo/categorias"


async def _cadastrar(cliente: AsyncClient, letra: str = "a") -> UUID:
    resposta = await cliente.post(
        "/cadastro",
        json={
            "restaurante_nome": f"Loja {letra}",
            "nome": f"Dono {letra}",
            "email": f"dono@loja-{letra}.com.br",
            "senha": "senha-forte-123",
        },
    )
    assert resposta.status_code == 201, resposta.text
    return UUID(resposta.json()["restaurante"]["id"])


async def _entrar_como(
    cliente: AsyncClient, sessao: AsyncSession, tenant: UUID, papel: Papel
) -> None:
    email = f"{papel.value}@equipe.com.br"
    await RepositorioUsuarios(sessao).adicionar(
        Usuario(
            tenant_id=tenant,
            nome=f"Pessoa {papel.value}",
            email=email,
            senha_hash=gerar_hash_senha("senha-da-equipe-1"),
            papel=papel,
        )
    )
    cliente.cookies.clear()
    resposta = await cliente.post(
        "/auth/login", json={"email": email, "senha": "senha-da-equipe-1"}
    )
    assert resposta.status_code == 200, resposta.text


async def _criar(cliente: AsyncClient, nome: str) -> dict[str, Any]:
    resposta = await cliente.post(URL, json={"nome": nome})
    assert resposta.status_code == 201, resposta.text
    dados: dict[str, Any] = resposta.json()
    return dados


# ---------- autenticação e papéis ----------


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("GET", URL),
        ("POST", URL),
        ("PATCH", f"{URL}/{uuid4()}"),
        ("DELETE", f"{URL}/{uuid4()}"),
        ("PUT", f"{URL}/ordem"),
    ],
)
async def test_exige_login(cliente: AsyncClient, metodo: str, caminho: str) -> None:
    resposta = await cliente.request(metodo, caminho, json={})

    assert resposta.status_code == 401


async def test_atendente_ve_mas_nao_edita(cliente: AsyncClient, sessao: AsyncSession) -> None:
    tenant = await _cadastrar(cliente)
    await _criar(cliente, "Lanches")
    await _entrar_como(cliente, sessao, tenant, Papel.ATENDENTE)

    assert (await cliente.get(URL)).status_code == 200
    resposta = await cliente.post(URL, json={"nome": "Bebidas"})
    assert resposta.status_code == 403
    assert resposta.json()["erro"]["codigo"] == "sem_permissao"


async def test_gerente_edita(cliente: AsyncClient, sessao: AsyncSession) -> None:
    tenant = await _cadastrar(cliente)
    await _entrar_como(cliente, sessao, tenant, Papel.GERENTE)

    assert (await cliente.post(URL, json={"nome": "Bebidas"})).status_code == 201


async def test_entregador_nao_ve_o_catalogo(cliente: AsyncClient, sessao: AsyncSession) -> None:
    tenant = await _cadastrar(cliente)
    await _entrar_como(cliente, sessao, tenant, Papel.ENTREGADOR)

    assert (await cliente.get(URL)).status_code == 403


# ---------- caminho feliz ----------


async def test_fluxo_completo(cliente: AsyncClient, commits: list[None]) -> None:
    await _cadastrar(cliente)
    commits.clear()

    lanches = await _criar(cliente, "Lanches")
    bebidas = await _criar(cliente, "Bebidas")
    assert lanches == {"id": lanches["id"], "nome": "Lanches", "posicao": 0}
    assert len(commits) == 2, "cada criação precisa confirmar a transação"

    renomeada = await cliente.patch(f"{URL}/{bebidas['id']}", json={"nome": "Bebidas geladas"})
    assert renomeada.status_code == 200
    assert renomeada.json()["nome"] == "Bebidas geladas"

    ordem = await cliente.put(f"{URL}/ordem", json={"ids": [bebidas["id"], lanches["id"]]})
    assert ordem.status_code == 200
    assert [c["nome"] for c in ordem.json()] == ["Bebidas geladas", "Lanches"]

    assert (await cliente.delete(f"{URL}/{lanches['id']}")).status_code == 204
    assert len(commits) == 5

    lista = await cliente.get(URL)
    assert [(c["nome"], c["posicao"]) for c in lista.json()] == [("Bebidas geladas", 0)]


# ---------- erros ----------


async def test_nome_repetido_responde_409(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    await _criar(cliente, "Lanches")

    resposta = await cliente.post(URL, json={"nome": "lanches"})

    assert resposta.status_code == 409
    assert resposta.json()["erro"]["codigo"] == "categoria_em_uso"


async def test_nome_invalido_responde_422(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)

    resposta = await cliente.post(URL, json={"nome": "x"})

    assert resposta.status_code == 422
    assert resposta.json()["erro"]["codigo"] == "nome_invalido"


async def test_ordem_invalida_responde_422(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    await _criar(cliente, "Lanches")

    resposta = await cliente.put(f"{URL}/ordem", json={"ids": []})

    assert resposta.status_code == 422
    assert resposta.json()["erro"]["codigo"] == "ordem_invalida"


async def test_categoria_de_outro_restaurante_responde_404(cliente: AsyncClient) -> None:
    await _cadastrar(cliente, "a")
    da_loja_a = await _criar(cliente, "Lanches")
    cliente.cookies.clear()
    await _cadastrar(cliente, "b")

    patch = await cliente.patch(f"{URL}/{da_loja_a['id']}", json={"nome": "Hackeado"})
    delete = await cliente.delete(f"{URL}/{da_loja_a['id']}")

    assert patch.status_code == delete.status_code == 404
    assert (await cliente.get(URL)).json() == []
