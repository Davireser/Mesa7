"""Ponto único que importa todos os modelos, para o Alembic enxergar o metadata completo.

Ao criar um módulo com modelos, importe-o aqui, por exemplo:
`from mesa7.modulos.restaurantes import models`.
"""

from mesa7.core.modelos import Base

__all__ = ["Base"]
