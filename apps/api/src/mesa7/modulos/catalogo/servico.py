"""Casos de uso das categorias. Não confirmam a transação: quem chama decide (ADR 0001)."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.erros import NaoEncontrado
from mesa7.modulos.catalogo import regras
from mesa7.modulos.catalogo.models import Categoria
from mesa7.modulos.catalogo.repositorio import RepositorioCategorias


class CategoriaNaoEncontrada(NaoEncontrado):
    codigo = "categoria_nao_encontrada"


async def listar_categorias(sessao: AsyncSession, tenant_id: UUID) -> list[Categoria]:
    return await RepositorioCategorias(sessao, tenant_id).listar()


async def criar_categoria(sessao: AsyncSession, tenant_id: UUID, nome: str) -> Categoria:
    nome = regras.normalizar_nome_categoria(nome)
    repositorio = RepositorioCategorias(sessao, tenant_id)
    regras.verificar_limite_de_categorias(await repositorio.contar())
    categoria = Categoria(nome=nome, posicao=await repositorio.proxima_posicao())
    return await repositorio.adicionar(categoria)


async def _buscar(repositorio: RepositorioCategorias, categoria_id: UUID) -> Categoria:
    categoria = await repositorio.buscar(categoria_id)
    if categoria is None:
        # Também vale para categoria de outro restaurante: 404, sem revelar que existe.
        raise CategoriaNaoEncontrada("Categoria não encontrada.")
    return categoria


async def renomear_categoria(
    sessao: AsyncSession, tenant_id: UUID, categoria_id: UUID, nome: str
) -> Categoria:
    nome = regras.normalizar_nome_categoria(nome)
    repositorio = RepositorioCategorias(sessao, tenant_id)
    categoria = await _buscar(repositorio, categoria_id)
    categoria.nome = nome
    await repositorio.salvar(categoria)
    return categoria


async def remover_categoria(sessao: AsyncSession, tenant_id: UUID, categoria_id: UUID) -> None:
    repositorio = RepositorioCategorias(sessao, tenant_id)
    await repositorio.remover(await _buscar(repositorio, categoria_id))


async def reordenar_categorias(
    sessao: AsyncSession, tenant_id: UUID, nova_ordem: Sequence[UUID]
) -> list[Categoria]:
    repositorio = RepositorioCategorias(sessao, tenant_id)
    categorias = {c.id: c for c in await repositorio.listar()}
    regras.validar_nova_ordem(categorias.keys(), nova_ordem)
    for posicao, categoria_id in enumerate(nova_ordem):
        categorias[categoria_id].posicao = posicao
    await sessao.flush()
    return [categorias[i] for i in nova_ordem]
