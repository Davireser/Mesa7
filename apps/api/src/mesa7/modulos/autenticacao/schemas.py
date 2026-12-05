"""Entrada e saída das rotas de autenticação.

Os limites de tamanho aqui só barram payloads absurdos; as regras de verdade
ficam no domínio (regras.py), para valerem também fora do HTTP.
"""

from uuid import UUID

from pydantic import BaseModel, Field


class CadastroEntrada(BaseModel):
    restaurante_nome: str = Field(max_length=200)
    slug: str | None = Field(default=None, max_length=100)
    nome: str = Field(max_length=200)
    email: str = Field(max_length=320)
    senha: str = Field(max_length=256)


class LoginEntrada(BaseModel):
    email: str = Field(max_length=320)
    senha: str = Field(max_length=256)


class UsuarioSaida(BaseModel):
    id: UUID
    nome: str
    email: str
    papel: str


class RestauranteDoUsuario(BaseModel):
    id: UUID
    nome: str
    slug: str


class SessaoSaida(BaseModel):
    usuario: UsuarioSaida
    restaurante: RestauranteDoUsuario
