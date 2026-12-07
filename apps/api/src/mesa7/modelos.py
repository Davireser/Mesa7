"""Ponto único que importa todos os modelos, para o Alembic enxergar o metadata completo.

Ao criar um módulo com modelos, importe-o aqui, por exemplo:
`from mesa7.modulos.restaurantes import models`.
"""

from mesa7.core.modelos import Base
from mesa7.modulos.autenticacao.models import Sessao
from mesa7.modulos.catalogo.models import (
    Categoria,
    GrupoAdicionais,
    Item,
    ItemGrupo,
    OpcaoAdicional,
)
from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.usuarios.models import Usuario

__all__ = [
    "Base",
    "Categoria",
    "GrupoAdicionais",
    "Item",
    "ItemGrupo",
    "OpcaoAdicional",
    "Restaurante",
    "Sessao",
    "Usuario",
]
