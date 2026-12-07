"""Ajudantes dos testes de rota do catálogo: criar conta, logar com outro papel, criar dados."""

from typing import Any
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.seguranca import gerar_hash_senha
from mesa7.modulos.autenticacao.servico import DadosDeCadastro
from mesa7.modulos.autenticacao.servico import cadastrar as cadastrar_no_servico
from mesa7.modulos.usuarios.models import Usuario
from mesa7.modulos.usuarios.regras import Papel
from mesa7.modulos.usuarios.repositorio import RepositorioUsuarios


async def criar_restaurante(sessao: AsyncSession, letra: str) -> UUID:
    """Cria um restaurante direto pelo serviço (testes sem HTTP). Devolve o id."""
    _, restaurante = await cadastrar_no_servico(
        sessao,
        DadosDeCadastro(
            restaurante_nome=f"Loja {letra}",
            nome=f"Dono {letra}",
            email=f"{letra}@loja-{letra}.com.br",
            senha="senha-forte-123",
        ),
    )
    return restaurante.id


async def cadastrar(cliente: AsyncClient, letra: str = "a") -> UUID:
    """Cria um restaurante e deixa o cliente logado como dono. Devolve o id do restaurante."""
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


async def entrar_como(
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


async def criar_categoria(cliente: AsyncClient, nome: str) -> dict[str, Any]:
    resposta = await cliente.post("/catalogo/categorias", json={"nome": nome})
    assert resposta.status_code == 201, resposta.text
    dados: dict[str, Any] = resposta.json()
    return dados
