"""Casos de uso do catálogo. Não confirmam a transação: quem chama decide (ADR 0001)."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.erros import NaoEncontrado
from mesa7.modulos.catalogo import regras
from mesa7.modulos.catalogo.models import Categoria, Item
from mesa7.modulos.catalogo.repositorio import RepositorioCategorias, RepositorioItens


class CategoriaNaoEncontrada(NaoEncontrado):
    codigo = "categoria_nao_encontrada"


class ItemNaoEncontrado(NaoEncontrado):
    codigo = "item_nao_encontrado"


# ---------- categorias ----------


async def listar_categorias(sessao: AsyncSession, tenant_id: UUID) -> list[Categoria]:
    return await RepositorioCategorias(sessao, tenant_id).listar()


async def criar_categoria(sessao: AsyncSession, tenant_id: UUID, nome: str) -> Categoria:
    nome = regras.normalizar_nome_categoria(nome)
    repositorio = RepositorioCategorias(sessao, tenant_id)
    regras.verificar_limite_de_categorias(await repositorio.contar())
    categoria = Categoria(nome=nome, posicao=await repositorio.proxima_posicao())
    return await repositorio.adicionar(categoria)


async def _buscar_categoria(repositorio: RepositorioCategorias, categoria_id: UUID) -> Categoria:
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
    categoria = await _buscar_categoria(repositorio, categoria_id)
    categoria.nome = nome
    await repositorio.salvar(categoria)
    return categoria


async def remover_categoria(sessao: AsyncSession, tenant_id: UUID, categoria_id: UUID) -> None:
    repositorio = RepositorioCategorias(sessao, tenant_id)
    await repositorio.remover(await _buscar_categoria(repositorio, categoria_id))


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


# ---------- itens ----------


@dataclass(frozen=True)
class DadosDoItem:
    categoria_id: UUID
    nome: str
    preco_centavos: int
    descricao: str | None = None


@dataclass(frozen=True)
class _ItemValidado:
    nome: str
    descricao: str | None
    preco_centavos: int


def _validar(dados: DadosDoItem) -> _ItemValidado:
    regras.validar_preco_centavos(dados.preco_centavos)
    return _ItemValidado(
        nome=regras.normalizar_nome_item(dados.nome),
        descricao=regras.normalizar_descricao(dados.descricao),
        preco_centavos=dados.preco_centavos,
    )


async def _buscar_item(repositorio: RepositorioItens, item_id: UUID) -> Item:
    item = await repositorio.buscar(item_id)
    if item is None:
        raise ItemNaoEncontrado("Item não encontrado.")
    return item


async def listar_itens(
    sessao: AsyncSession, tenant_id: UUID, categoria_id: UUID | None = None
) -> list[Item]:
    return await RepositorioItens(sessao, tenant_id).listar(categoria_id)


async def criar_item(sessao: AsyncSession, tenant_id: UUID, dados: DadosDoItem) -> Item:
    validado = _validar(dados)
    categoria = await _buscar_categoria(
        RepositorioCategorias(sessao, tenant_id), dados.categoria_id
    )
    repositorio = RepositorioItens(sessao, tenant_id)
    regras.verificar_limite_de_itens(await repositorio.contar())
    item = Item(
        categoria_id=categoria.id,
        nome=validado.nome,
        descricao=validado.descricao,
        preco_centavos=validado.preco_centavos,
        posicao=await repositorio.proxima_posicao(categoria.id),
    )
    return await repositorio.adicionar(item)


async def atualizar_item(
    sessao: AsyncSession, tenant_id: UUID, item_id: UUID, dados: DadosDoItem
) -> Item:
    validado = _validar(dados)
    repositorio = RepositorioItens(sessao, tenant_id)
    item = await _buscar_item(repositorio, item_id)
    if dados.categoria_id != item.categoria_id:
        categoria = await _buscar_categoria(
            RepositorioCategorias(sessao, tenant_id), dados.categoria_id
        )
        # Ao mudar de categoria, o item entra no fim da nova.
        item.posicao = await repositorio.proxima_posicao(categoria.id)
        item.categoria_id = categoria.id
    item.nome = validado.nome
    item.descricao = validado.descricao
    item.preco_centavos = validado.preco_centavos
    await sessao.flush()
    return item


async def definir_disponibilidade(
    sessao: AsyncSession, tenant_id: UUID, item_id: UUID, *, disponivel: bool
) -> Item:
    item = await _buscar_item(RepositorioItens(sessao, tenant_id), item_id)
    item.disponivel = disponivel
    await sessao.flush()
    return item


async def remover_item(sessao: AsyncSession, tenant_id: UUID, item_id: UUID) -> None:
    repositorio = RepositorioItens(sessao, tenant_id)
    await repositorio.remover(await _buscar_item(repositorio, item_id))


async def reordenar_itens(
    sessao: AsyncSession, tenant_id: UUID, categoria_id: UUID, nova_ordem: Sequence[UUID]
) -> list[Item]:
    await _buscar_categoria(RepositorioCategorias(sessao, tenant_id), categoria_id)
    itens = {i.id: i for i in await RepositorioItens(sessao, tenant_id).listar(categoria_id)}
    regras.validar_nova_ordem(itens.keys(), nova_ordem)
    for posicao, item_id in enumerate(nova_ordem):
        itens[item_id].posicao = posicao
    await sessao.flush()
    return [itens[i] for i in nova_ordem]
