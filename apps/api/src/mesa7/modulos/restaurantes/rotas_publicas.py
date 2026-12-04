"""Rotas públicas (sem login) de restaurantes. Só expõem dados públicos."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import obter_sessao
from mesa7.core.erros import NaoEncontrado
from mesa7.modulos.restaurantes.repositorio import RepositorioRestaurantes
from mesa7.modulos.restaurantes.schemas import RestaurantePublico

router = APIRouter(prefix="/publico/restaurantes", tags=["publico"])


class RestauranteNaoEncontrado(NaoEncontrado):
    codigo = "restaurante_nao_encontrado"


@router.get("/{slug}", responses={404: {"description": "Restaurante não encontrado"}})
async def obter_restaurante_publico(
    slug: str, sessao: Annotated[AsyncSession, Depends(obter_sessao)]
) -> RestaurantePublico:
    # Slugs são sempre minúsculos; aceita o link digitado com maiúsculas.
    restaurante = await RepositorioRestaurantes(sessao).buscar_ativo_por_slug(slug.lower())
    if restaurante is None:
        # Inativo e inexistente respondem igual: não revela que o restaurante existiu.
        raise RestauranteNaoEncontrado("Restaurante não encontrado.")
    return RestaurantePublico.model_validate(restaurante, from_attributes=True)
