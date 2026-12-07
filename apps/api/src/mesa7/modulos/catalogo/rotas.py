"""Rotas do painel para o catálogo. O restaurante vem sempre da sessão, nunca do cliente."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import obter_sessao
from mesa7.modulos.autenticacao.dependencias import requer_papel
from mesa7.modulos.autenticacao.servico import UsuarioAutenticado
from mesa7.modulos.catalogo import servico
from mesa7.modulos.catalogo.models import Categoria, GrupoAdicionais, Item, OpcaoAdicional
from mesa7.modulos.catalogo.schemas import (
    CategoriaEntrada,
    CategoriaSaida,
    DisponibilidadeEntrada,
    GrupoEntrada,
    GrupoResumo,
    GrupoSaida,
    GruposDoItemEntrada,
    ItemEntrada,
    ItemSaida,
    NovaOrdem,
    OpcaoEntrada,
    OpcaoSaida,
)
from mesa7.modulos.usuarios.regras import Papel

router = APIRouter(prefix="/catalogo", tags=["catalogo"])

Sessao = Annotated[AsyncSession, Depends(obter_sessao)]
# Atendente vê o cardápio (para lançar pedidos) e pausa item esgotado: é quem percebe no
# balcão durante o pico. Criar, editar preço e apagar fica com a gerência.
Equipe = Annotated[
    UsuarioAutenticado, Depends(requer_papel(Papel.DONO, Papel.GERENTE, Papel.ATENDENTE))
]
Gerencia = Annotated[UsuarioAutenticado, Depends(requer_papel(Papel.DONO, Papel.GERENTE))]


def _categoria(categoria: Categoria) -> CategoriaSaida:
    return CategoriaSaida.model_validate(categoria, from_attributes=True)


def _item(item: Item) -> ItemSaida:
    return ItemSaida.model_validate(item, from_attributes=True)


def _grupo(grupo: GrupoAdicionais) -> GrupoResumo:
    return GrupoResumo.model_validate(grupo, from_attributes=True)


def _opcao(opcao: OpcaoAdicional) -> OpcaoSaida:
    return OpcaoSaida.model_validate(opcao, from_attributes=True)


def _dados(entrada: ItemEntrada) -> servico.DadosDoItem:
    return servico.DadosDoItem(**entrada.model_dump())


# ---------- categorias ----------


@router.get("/categorias")
async def listar_categorias(atual: Equipe, sessao: Sessao) -> list[CategoriaSaida]:
    return [_categoria(c) for c in await servico.listar_categorias(sessao, atual.restaurante.id)]


@router.post("/categorias", status_code=status.HTTP_201_CREATED)
async def criar_categoria(
    entrada: CategoriaEntrada, atual: Gerencia, sessao: Sessao
) -> CategoriaSaida:
    categoria = await servico.criar_categoria(sessao, atual.restaurante.id, entrada.nome)
    await sessao.commit()
    return _categoria(categoria)


@router.put("/categorias/ordem")
async def reordenar_categorias(
    entrada: NovaOrdem, atual: Gerencia, sessao: Sessao
) -> list[CategoriaSaida]:
    categorias = await servico.reordenar_categorias(sessao, atual.restaurante.id, entrada.ids)
    await sessao.commit()
    return [_categoria(c) for c in categorias]


@router.patch("/categorias/{categoria_id}")
async def renomear_categoria(
    categoria_id: UUID, entrada: CategoriaEntrada, atual: Gerencia, sessao: Sessao
) -> CategoriaSaida:
    categoria = await servico.renomear_categoria(
        sessao, atual.restaurante.id, categoria_id, entrada.nome
    )
    await sessao.commit()
    return _categoria(categoria)


@router.delete("/categorias/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_categoria(categoria_id: UUID, atual: Gerencia, sessao: Sessao) -> None:
    await servico.remover_categoria(sessao, atual.restaurante.id, categoria_id)
    await sessao.commit()


@router.put("/categorias/{categoria_id}/itens/ordem")
async def reordenar_itens(
    categoria_id: UUID, entrada: NovaOrdem, atual: Gerencia, sessao: Sessao
) -> list[ItemSaida]:
    itens = await servico.reordenar_itens(sessao, atual.restaurante.id, categoria_id, entrada.ids)
    await sessao.commit()
    return [_item(i) for i in itens]


# ---------- itens ----------


@router.get("/itens")
async def listar_itens(
    atual: Equipe, sessao: Sessao, categoria_id: UUID | None = None
) -> list[ItemSaida]:
    itens = await servico.listar_itens(sessao, atual.restaurante.id, categoria_id)
    return [_item(i) for i in itens]


@router.post("/itens", status_code=status.HTTP_201_CREATED)
async def criar_item(entrada: ItemEntrada, atual: Gerencia, sessao: Sessao) -> ItemSaida:
    item = await servico.criar_item(sessao, atual.restaurante.id, _dados(entrada))
    await sessao.commit()
    return _item(item)


@router.put("/itens/{item_id}")
async def atualizar_item(
    item_id: UUID, entrada: ItemEntrada, atual: Gerencia, sessao: Sessao
) -> ItemSaida:
    item = await servico.atualizar_item(sessao, atual.restaurante.id, item_id, _dados(entrada))
    await sessao.commit()
    return _item(item)


@router.patch("/itens/{item_id}/disponibilidade")
async def definir_disponibilidade(
    item_id: UUID, entrada: DisponibilidadeEntrada, atual: Equipe, sessao: Sessao
) -> ItemSaida:
    item = await servico.definir_disponibilidade(
        sessao, atual.restaurante.id, item_id, disponivel=entrada.disponivel
    )
    await sessao.commit()
    return _item(item)


@router.delete("/itens/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_item(item_id: UUID, atual: Gerencia, sessao: Sessao) -> None:
    await servico.remover_item(sessao, atual.restaurante.id, item_id)
    await sessao.commit()


@router.get("/itens/{item_id}/grupos")
async def grupos_do_item(item_id: UUID, atual: Equipe, sessao: Sessao) -> list[GrupoResumo]:
    grupos = await servico.grupos_do_item(sessao, atual.restaurante.id, item_id)
    return [_grupo(g) for g in grupos]


@router.put("/itens/{item_id}/grupos")
async def definir_grupos_do_item(
    item_id: UUID, entrada: GruposDoItemEntrada, atual: Gerencia, sessao: Sessao
) -> list[GrupoResumo]:
    grupos = await servico.definir_grupos_do_item(
        sessao, atual.restaurante.id, item_id, entrada.ids
    )
    await sessao.commit()
    return [_grupo(g) for g in grupos]


# ---------- grupos de adicionais e opções ----------


@router.get("/grupos")
async def listar_grupos(atual: Equipe, sessao: Sessao) -> list[GrupoSaida]:
    return [
        GrupoSaida(**_grupo(g.grupo).model_dump(), opcoes=[_opcao(o) for o in g.opcoes])
        for g in await servico.listar_grupos(sessao, atual.restaurante.id)
    ]


@router.post("/grupos", status_code=status.HTTP_201_CREATED)
async def criar_grupo(entrada: GrupoEntrada, atual: Gerencia, sessao: Sessao) -> GrupoResumo:
    dados = servico.DadosDoGrupo(**entrada.model_dump())
    grupo = await servico.criar_grupo(sessao, atual.restaurante.id, dados)
    await sessao.commit()
    return _grupo(grupo)


@router.put("/grupos/{grupo_id}")
async def atualizar_grupo(
    grupo_id: UUID, entrada: GrupoEntrada, atual: Gerencia, sessao: Sessao
) -> GrupoResumo:
    dados = servico.DadosDoGrupo(**entrada.model_dump())
    grupo = await servico.atualizar_grupo(sessao, atual.restaurante.id, grupo_id, dados)
    await sessao.commit()
    return _grupo(grupo)


@router.delete("/grupos/{grupo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_grupo(grupo_id: UUID, atual: Gerencia, sessao: Sessao) -> None:
    await servico.remover_grupo(sessao, atual.restaurante.id, grupo_id)
    await sessao.commit()


@router.post("/grupos/{grupo_id}/opcoes", status_code=status.HTTP_201_CREATED)
async def criar_opcao(
    grupo_id: UUID, entrada: OpcaoEntrada, atual: Gerencia, sessao: Sessao
) -> OpcaoSaida:
    dados = servico.DadosDaOpcao(**entrada.model_dump())
    opcao = await servico.criar_opcao(sessao, atual.restaurante.id, grupo_id, dados)
    await sessao.commit()
    return _opcao(opcao)


@router.put("/grupos/{grupo_id}/opcoes/ordem")
async def reordenar_opcoes(
    grupo_id: UUID, entrada: NovaOrdem, atual: Gerencia, sessao: Sessao
) -> list[OpcaoSaida]:
    opcoes = await servico.reordenar_opcoes(sessao, atual.restaurante.id, grupo_id, entrada.ids)
    await sessao.commit()
    return [_opcao(o) for o in opcoes]


@router.put("/opcoes/{opcao_id}")
async def atualizar_opcao(
    opcao_id: UUID, entrada: OpcaoEntrada, atual: Gerencia, sessao: Sessao
) -> OpcaoSaida:
    dados = servico.DadosDaOpcao(**entrada.model_dump())
    opcao = await servico.atualizar_opcao(sessao, atual.restaurante.id, opcao_id, dados)
    await sessao.commit()
    return _opcao(opcao)


@router.patch("/opcoes/{opcao_id}/disponibilidade")
async def definir_disponibilidade_da_opcao(
    opcao_id: UUID, entrada: DisponibilidadeEntrada, atual: Equipe, sessao: Sessao
) -> OpcaoSaida:
    # Como no item: acabou o bacon, o atendente pausa a opção no balcão.
    opcao = await servico.definir_disponibilidade_da_opcao(
        sessao, atual.restaurante.id, opcao_id, disponivel=entrada.disponivel
    )
    await sessao.commit()
    return _opcao(opcao)


@router.delete("/opcoes/{opcao_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_opcao(opcao_id: UUID, atual: Gerencia, sessao: Sessao) -> None:
    await servico.remover_opcao(sessao, atual.restaurante.id, opcao_id)
    await sessao.commit()
