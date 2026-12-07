"""Tabelas do catálogo."""

from sqlalchemy import CheckConstraint, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from mesa7.core.modelos import Base, ComIdEDatas, ComTenant
from mesa7.modulos.catalogo.regras import NOME_CATEGORIA_MAXIMO


class Categoria(ComIdEDatas, ComTenant, Base):
    __tablename__ = "categorias"

    nome: Mapped[str] = mapped_column(String(NOME_CATEGORIA_MAXIMO))
    # Ordem de exibição no cardápio (0 = primeira). Empates são desfeitos pela data de criação.
    posicao: Mapped[int]

    __table_args__ = (
        CheckConstraint("posicao >= 0", name="posicao_nao_negativa"),
        CheckConstraint("nome = btrim(nome)", name="nome_sem_espacos_nas_pontas"),
        # "Lanches" e "lanches" no mesmo cardápio confundiriam o cliente.
        Index(
            "uq_categorias_tenant_id_nome_minusculo",
            "tenant_id",
            func.lower(nome),
            unique=True,
        ),
    )
