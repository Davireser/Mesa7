"""Rotas do painel para o catálogo. O restaurante vem sempre da sessão, nunca do cliente."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import obter_sessao
from mesa7.modulos.autenticacao.dependencias import requer_papel
from mesa7.modulos.autenticacao.servico import UsuarioAutenticado
from mesa7.modulos.catalogo import servico
from mesa7.modulos.catalogo.models import Categoria, Item
from mesa7.modulos.catalogo.schemas import (
    CategoriaEntrada,
    CategoriaSaida,
    DisponibilidadeEntrada,
    ItemEntrada,
    ItemSaida,
    NovaOrdem,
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
