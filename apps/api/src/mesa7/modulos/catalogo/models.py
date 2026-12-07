"""Tabelas do catálogo."""

from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from mesa7.core.modelos import Base, ComIdEDatas, ComTenant
from mesa7.modulos.catalogo.regras import (
    NOME_CATEGORIA_MAXIMO,
    NOME_GRUPO_MAXIMO,
    NOME_ITEM_MAXIMO,
    NOME_OPCAO_MAXIMO,
    PRECO_MAXIMO_CENTAVOS,
    PRECO_MINIMO_CENTAVOS,
)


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
        # Alvo das chaves compostas (tenant_id, categoria_id) das tabelas filhas.
        UniqueConstraint("tenant_id", "id"),
    )


class Item(ComIdEDatas, ComTenant, Base):
    __tablename__ = "itens"

    categoria_id: Mapped[UUID]
    nome: Mapped[str] = mapped_column(String(NOME_ITEM_MAXIMO))
    descricao: Mapped[str | None] = mapped_column(Text)
    preco_centavos: Mapped[int]
    # False = esgotado/pausado: continua no painel, some do cardápio público.
    disponivel: Mapped[bool] = mapped_column(default=True, server_default=true())
    # Ordem dentro da categoria (0 = primeiro).
    posicao: Mapped[int]

    __table_args__ = (
        # Chave composta: chaves estrangeiras ignoram o RLS, então sem o tenant_id aqui um item
        # poderia apontar para a categoria de outro restaurante. RESTRICT: categoria com itens
        # não pode ser apagada.
        ForeignKeyConstraint(
            ["tenant_id", "categoria_id"],
            ["categorias.tenant_id", "categorias.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            f"preco_centavos BETWEEN {PRECO_MINIMO_CENTAVOS} AND {PRECO_MAXIMO_CENTAVOS}",
            name="preco_na_faixa",
        ),
        CheckConstraint("posicao >= 0", name="posicao_nao_negativa"),
        CheckConstraint("nome = btrim(nome)", name="nome_sem_espacos_nas_pontas"),
        # A consulta do cardápio: itens de uma categoria, na ordem.
        Index("ix_itens_categoria_posicao", "tenant_id", "categoria_id", "posicao"),
        # Alvo da chave composta de itens_grupos.
        UniqueConstraint("tenant_id", "id"),
    )


class GrupoAdicionais(ComIdEDatas, ComTenant, Base):
    """Grupo de escolhas reutilizável entre itens (ex.: "Ponto da carne", "Adicionais")."""

    __tablename__ = "grupos_adicionais"

    nome: Mapped[str] = mapped_column(String(NOME_GRUPO_MAXIMO))
    # Quantas opções o cliente escolhe. Ponto da carne: 1 e 1. Adicionais: 0 e 5.
    minimo: Mapped[int]
    maximo: Mapped[int]

    __table_args__ = (
        CheckConstraint("minimo >= 0", name="minimo_nao_negativo"),
        CheckConstraint("maximo >= 1 AND maximo >= minimo", name="maximo_valido"),
        CheckConstraint("nome = btrim(nome)", name="nome_sem_espacos_nas_pontas"),
        Index(
            "uq_grupos_adicionais_tenant_id_nome_minusculo",
            "tenant_id",
            func.lower(nome),
            unique=True,
        ),
        UniqueConstraint("tenant_id", "id"),
    )


class OpcaoAdicional(ComIdEDatas, ComTenant, Base):
    __tablename__ = "opcoes_adicionais"

    grupo_id: Mapped[UUID]
    nome: Mapped[str] = mapped_column(String(NOME_OPCAO_MAXIMO))
    preco_centavos: Mapped[int]
    disponivel: Mapped[bool] = mapped_column(default=True, server_default=true())
    posicao: Mapped[int]

    __table_args__ = (
        # CASCADE: a opção não existe fora do grupo.
        ForeignKeyConstraint(
            ["tenant_id", "grupo_id"],
            ["grupos_adicionais.tenant_id", "grupos_adicionais.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            f"preco_centavos BETWEEN 0 AND {PRECO_MAXIMO_CENTAVOS}", name="preco_na_faixa"
        ),
        CheckConstraint("posicao >= 0", name="posicao_nao_negativa"),
        CheckConstraint("nome = btrim(nome)", name="nome_sem_espacos_nas_pontas"),
        Index(
            "uq_opcoes_adicionais_grupo_nome_minusculo",
            "tenant_id",
            "grupo_id",
            func.lower(nome),
            unique=True,
        ),
        Index("ix_opcoes_adicionais_grupo_posicao", "tenant_id", "grupo_id", "posicao"),
    )


class ItemGrupo(ComTenant, Base):
    """Liga um item aos grupos que ele oferece, na ordem em que aparecem para o cliente."""

    __tablename__ = "itens_grupos"

    item_id: Mapped[UUID] = mapped_column(primary_key=True)
    grupo_id: Mapped[UUID] = mapped_column(primary_key=True)
    posicao: Mapped[int]

    __table_args__ = (
        # Apagar o item leva junto as ligações dele.
        ForeignKeyConstraint(
            ["tenant_id", "item_id"], ["itens.tenant_id", "itens.id"], ondelete="CASCADE"
        ),
        # Apagar um grupo ainda usado é barrado: o dono não perde "Ponto da carne" de 20
        # lanches sem perceber.
        ForeignKeyConstraint(
            ["tenant_id", "grupo_id"],
            ["grupos_adicionais.tenant_id", "grupos_adicionais.id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("posicao >= 0", name="posicao_nao_negativa"),
        # Para achar rápido em quais itens um grupo é usado.
        Index("ix_itens_grupos_grupo", "tenant_id", "grupo_id"),
    )
