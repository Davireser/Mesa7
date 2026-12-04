"""Formatos de entrada e saída da API de restaurantes."""

from pydantic import BaseModel


class RestaurantePublico(BaseModel):
    """O que qualquer pessoa pode ver: usado pelo cardápio público."""

    nome: str
    slug: str
