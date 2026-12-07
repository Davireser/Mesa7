"""Entrada e saída das rotas do catálogo.

Os limites aqui só barram payloads absurdos; as regras de verdade ficam em regras.py.
"""

from uuid import UUID

from pydantic import BaseModel, Field

from mesa7.modulos.catalogo.regras import ITENS_MAXIMO


class CategoriaEntrada(BaseModel):
    nome: str = Field(max_length=200)


class CategoriaSaida(BaseModel):
    id: UUID
    nome: str
    posicao: int


class NovaOrdem(BaseModel):
    ids: list[UUID] = Field(max_length=ITENS_MAXIMO * 2)


class ItemEntrada(BaseModel):
    categoria_id: UUID
    nome: str = Field(max_length=200)
    descricao: str | None = Field(default=None, max_length=2000)
    preco_centavos: int


class ItemSaida(BaseModel):
    id: UUID
    categoria_id: UUID
    nome: str
    descricao: str | None
    preco_centavos: int
    disponivel: bool
    posicao: int


class DisponibilidadeEntrada(BaseModel):
    disponivel: bool


class GrupoEntrada(BaseModel):
    nome: str = Field(max_length=200)
    minimo: int
    maximo: int


class GrupoResumo(BaseModel):
    id: UUID
    nome: str
    minimo: int
    maximo: int


class OpcaoEntrada(BaseModel):
    nome: str = Field(max_length=200)
    preco_centavos: int


class OpcaoSaida(BaseModel):
    id: UUID
    grupo_id: UUID
    nome: str
    preco_centavos: int
    disponivel: bool
    posicao: int


class GrupoSaida(GrupoResumo):
    opcoes: list[OpcaoSaida]


class GruposDoItemEntrada(BaseModel):
    ids: list[UUID] = Field(max_length=100)
