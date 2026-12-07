"""Casos de uso do catálogo. Não confirmam a transação: quem chama decide (ADR 0001)."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.erros import NaoEncontrado
from mesa7.modulos.catalogo import regras
from mesa7.modulos.catalogo.models import Categoria, GrupoAdicionais, Item, OpcaoAdicional
from mesa7.modulos.catalogo.repositorio import (
    RepositorioCategorias,
    RepositorioGrupos,
    RepositorioItens,
    RepositorioOpcoes,
)


class CategoriaNaoEncontrada(NaoEncontrado):
    codigo = "categoria_nao_encontrada"


class ItemNaoEncontrado(NaoEncontrado):
    codigo = "item_nao_encontrado"


class GrupoNaoEncontrado(NaoEncontrado):
    codigo = "grupo_nao_encontrado"


class OpcaoNaoEncontrada(NaoEncontrado):
    codigo = "opcao_nao_encontrada"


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


# ---------- grupos de adicionais e variações ----------


@dataclass(frozen=True)
class DadosDoGrupo:
    nome: str
    minimo: int
    maximo: int


@dataclass(frozen=True)
class DadosDaOpcao:
    nome: str
    preco_centavos: int


@dataclass(frozen=True)
class GrupoComOpcoes:
    grupo: GrupoAdicionais
    opcoes: list[OpcaoAdicional]


def _aplicar_dados_do_grupo(grupo: GrupoAdicionais, dados: DadosDoGrupo) -> None:
    regras.validar_limites_de_escolha(dados.minimo, dados.maximo)
    grupo.nome = regras.normalizar_nome_grupo(dados.nome)
    grupo.minimo = dados.minimo
    grupo.maximo = dados.maximo


def _aplicar_dados_da_opcao(opcao: OpcaoAdicional, dados: DadosDaOpcao) -> None:
    regras.validar_preco_opcao(dados.preco_centavos)
    opcao.nome = regras.normalizar_nome_opcao(dados.nome)
    opcao.preco_centavos = dados.preco_centavos


async def _buscar_grupo(repositorio: RepositorioGrupos, grupo_id: UUID) -> GrupoAdicionais:
    grupo = await repositorio.buscar(grupo_id)
    if grupo is None:
        raise GrupoNaoEncontrado("Grupo de adicionais não encontrado.")
    return grupo


async def _buscar_opcao(repositorio: RepositorioOpcoes, opcao_id: UUID) -> OpcaoAdicional:
    opcao = await repositorio.buscar(opcao_id)
    if opcao is None:
        raise OpcaoNaoEncontrada("Opção não encontrada.")
    return opcao


async def listar_grupos(sessao: AsyncSession, tenant_id: UUID) -> list[GrupoComOpcoes]:
    """Grupos em ordem alfabética, cada um com as opções na ordem definida. Duas consultas."""
    grupos = await RepositorioGrupos(sessao, tenant_id).listar()
    opcoes_por_grupo: dict[UUID, list[OpcaoAdicional]] = {g.id: [] for g in grupos}
    for opcao in await RepositorioOpcoes(sessao, tenant_id).listar():
        opcoes_por_grupo[opcao.grupo_id].append(opcao)
    return [GrupoComOpcoes(grupo=g, opcoes=opcoes_por_grupo[g.id]) for g in grupos]


async def criar_grupo(
    sessao: AsyncSession, tenant_id: UUID, dados: DadosDoGrupo
) -> GrupoAdicionais:
    grupo = GrupoAdicionais()
    _aplicar_dados_do_grupo(grupo, dados)
    repositorio = RepositorioGrupos(sessao, tenant_id)
    regras.verificar_limite_de_grupos(await repositorio.contar())
    return await repositorio.adicionar(grupo)


async def atualizar_grupo(
    sessao: AsyncSession, tenant_id: UUID, grupo_id: UUID, dados: DadosDoGrupo
) -> GrupoAdicionais:
    repositorio = RepositorioGrupos(sessao, tenant_id)
    grupo = await _buscar_grupo(repositorio, grupo_id)
    _aplicar_dados_do_grupo(grupo, dados)
    await repositorio.salvar(grupo)
    return grupo


async def remover_grupo(sessao: AsyncSession, tenant_id: UUID, grupo_id: UUID) -> None:
    repositorio = RepositorioGrupos(sessao, tenant_id)
    await repositorio.remover(await _buscar_grupo(repositorio, grupo_id))


async def criar_opcao(
    sessao: AsyncSession, tenant_id: UUID, grupo_id: UUID, dados: DadosDaOpcao
) -> OpcaoAdicional:
    opcao = OpcaoAdicional()
    _aplicar_dados_da_opcao(opcao, dados)
    grupo = await _buscar_grupo(RepositorioGrupos(sessao, tenant_id), grupo_id)
    repositorio = RepositorioOpcoes(sessao, tenant_id)
    regras.verificar_limite_de_opcoes(await repositorio.contar(grupo.id))
    opcao.grupo_id = grupo.id
    opcao.posicao = await repositorio.proxima_posicao(grupo.id)
    return await repositorio.adicionar(opcao)


async def atualizar_opcao(
    sessao: AsyncSession, tenant_id: UUID, opcao_id: UUID, dados: DadosDaOpcao
) -> OpcaoAdicional:
    repositorio = RepositorioOpcoes(sessao, tenant_id)
    opcao = await _buscar_opcao(repositorio, opcao_id)
    _aplicar_dados_da_opcao(opcao, dados)
    await repositorio.salvar(opcao)
    return opcao


async def definir_disponibilidade_da_opcao(
    sessao: AsyncSession, tenant_id: UUID, opcao_id: UUID, *, disponivel: bool
) -> OpcaoAdicional:
    opcao = await _buscar_opcao(RepositorioOpcoes(sessao, tenant_id), opcao_id)
    opcao.disponivel = disponivel
    await sessao.flush()
    return opcao


async def remover_opcao(sessao: AsyncSession, tenant_id: UUID, opcao_id: UUID) -> None:
    repositorio = RepositorioOpcoes(sessao, tenant_id)
    await repositorio.remover(await _buscar_opcao(repositorio, opcao_id))


async def reordenar_opcoes(
    sessao: AsyncSession, tenant_id: UUID, grupo_id: UUID, nova_ordem: Sequence[UUID]
) -> list[OpcaoAdicional]:
    await _buscar_grupo(RepositorioGrupos(sessao, tenant_id), grupo_id)
    opcoes = {o.id: o for o in await RepositorioOpcoes(sessao, tenant_id).listar(grupo_id)}
    regras.validar_nova_ordem(opcoes.keys(), nova_ordem)
    for posicao, opcao_id in enumerate(nova_ordem):
        opcoes[opcao_id].posicao = posicao
    await sessao.flush()
    return [opcoes[i] for i in nova_ordem]


async def grupos_do_item(
    sessao: AsyncSession, tenant_id: UUID, item_id: UUID
) -> list[GrupoAdicionais]:
    repositorio = RepositorioItens(sessao, tenant_id)
    await _buscar_item(repositorio, item_id)
    return await repositorio.grupos(item_id)


async def definir_grupos_do_item(
    sessao: AsyncSession, tenant_id: UUID, item_id: UUID, grupo_ids: Sequence[UUID]
) -> list[GrupoAdicionais]:
    """Troca a lista inteira de grupos do item, na ordem em que o cliente vai ver."""
    regras.validar_grupos_do_item(grupo_ids)
    repositorio = RepositorioItens(sessao, tenant_id)
    await _buscar_item(repositorio, item_id)
    # Confere tudo antes de gravar: ou troca a lista toda, ou nada muda.
    existentes = await RepositorioGrupos(sessao, tenant_id).ids_existentes(grupo_ids)
    if existentes != set(grupo_ids):
        raise GrupoNaoEncontrado("Grupo de adicionais não encontrado.")
    await repositorio.substituir_grupos(item_id, grupo_ids)
    return await repositorio.grupos(item_id)
