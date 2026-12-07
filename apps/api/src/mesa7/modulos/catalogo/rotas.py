"""Rotas do painel para o catálogo. O restaurante vem sempre da sessão, nunca do cliente."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import obter_sessao
from mesa7.modulos.autenticacao.dependencias import requer_papel
from mesa7.modulos.autenticacao.servico import UsuarioAutenticado
from mesa7.modulos.catalogo import servico
from mesa7.modulos.catalogo.models import Categoria
from mesa7.modulos.catalogo.schemas import CategoriaEntrada, CategoriaSaida, NovaOrdem
from mesa7.modulos.usuarios.regras import Papel

router = APIRouter(prefix="/catalogo/categorias", tags=["catalogo"])

Sessao = Annotated[AsyncSession, Depends(obter_sessao)]
# Atendente precisa ver o cardápio para lançar pedidos; só gerência altera.
PodeVer = Annotated[
    UsuarioAutenticado, Depends(requer_papel(Papel.DONO, Papel.GERENTE, Papel.ATENDENTE))
]
PodeEditar = Annotated[UsuarioAutenticado, Depends(requer_papel(Papel.DONO, Papel.GERENTE))]


def _saida(categoria: Categoria) -> CategoriaSaida:
    return CategoriaSaida.model_validate(categoria, from_attributes=True)


@router.get("")
async def listar(atual: PodeVer, sessao: Sessao) -> list[CategoriaSaida]:
    categorias = await servico.listar_categorias(sessao, atual.restaurante.id)
    return [_saida(c) for c in categorias]


@router.post("", status_code=status.HTTP_201_CREATED)
async def criar(entrada: CategoriaEntrada, atual: PodeEditar, sessao: Sessao) -> CategoriaSaida:
    categoria = await servico.criar_categoria(sessao, atual.restaurante.id, entrada.nome)
    await sessao.commit()
    return _saida(categoria)


@router.put("/ordem")
async def reordenar(entrada: NovaOrdem, atual: PodeEditar, sessao: Sessao) -> list[CategoriaSaida]:
    categorias = await servico.reordenar_categorias(sessao, atual.restaurante.id, entrada.ids)
    await sessao.commit()
    return [_saida(c) for c in categorias]


@router.patch("/{categoria_id}")
async def renomear(
    categoria_id: UUID, entrada: CategoriaEntrada, atual: PodeEditar, sessao: Sessao
) -> CategoriaSaida:
    categoria = await servico.renomear_categoria(
        sessao, atual.restaurante.id, categoria_id, entrada.nome
    )
    await sessao.commit()
    return _saida(categoria)


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover(categoria_id: UUID, atual: PodeEditar, sessao: Sessao) -> None:
    await servico.remover_categoria(sessao, atual.restaurante.id, categoria_id)
    await sessao.commit()
