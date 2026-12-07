"""Entrada e saída das rotas do catálogo.

Os limites aqui só barram payloads absurdos; as regras de verdade ficam em regras.py.
"""

from uuid import UUID

from pydantic import BaseModel, Field

from mesa7.modulos.catalogo.regras import CATEGORIAS_MAXIMO


class CategoriaEntrada(BaseModel):
    nome: str = Field(max_length=200)


class CategoriaSaida(BaseModel):
    id: UUID
    nome: str
    posicao: int


class NovaOrdem(BaseModel):
    ids: list[UUID] = Field(max_length=CATEGORIAS_MAXIMO * 2)
