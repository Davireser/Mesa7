"""Tabela de restaurantes: cada restaurante é um tenant do Mesa 7."""

from sqlalchemy import CheckConstraint, String, true
from sqlalchemy.orm import Mapped, mapped_column

from mesa7.core.modelos import Base, ComIdEDatas
from mesa7.modulos.restaurantes.regras import (
    NOME_TAMANHO_MAXIMO,
    TAMANHO_MAXIMO,
    TAMANHO_MINIMO,
)


class Restaurante(ComIdEDatas, Base):
    __tablename__ = "restaurantes"
    __table_args__ = (
        # Defesa em profundidade: o banco recusa slug inválido mesmo que o código falhe.
        CheckConstraint(r"slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_formato"),
        CheckConstraint(
            f"char_length(slug) BETWEEN {TAMANHO_MINIMO} AND {TAMANHO_MAXIMO}",
            name="slug_tamanho",
        ),
    )

    nome: Mapped[str] = mapped_column(String(NOME_TAMANHO_MAXIMO))
    slug: Mapped[str] = mapped_column(String(TAMANHO_MAXIMO), unique=True)
    ativo: Mapped[bool] = mapped_column(default=True, server_default=true())
