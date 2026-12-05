"""Base dos modelos SQLAlchemy do Mesa 7."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, MetaData, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Nomes previsíveis para constraints e índices: o Alembic precisa deles para alterar/remover depois.
CONVENCAO_DE_NOMES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCAO_DE_NOMES)


class ComIdEDatas:
    """Colunas comuns a toda tabela: id UUID e datas de criação/atualização com fuso."""

    # default no Python: o id existe antes do INSERT (útil para eventos e relacionamentos).
    # server_default: inserts feitos direto em SQL também ganham id.
    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ComTenant:
    """Coluna tenant_id: obrigatória em toda tabela de negócio (dados de um restaurante).

    RESTRICT: não dá para apagar um restaurante que ainda tem dados; desativar é o caminho.
    """

    tenant_id: Mapped[UUID] = mapped_column(
        ForeignKey("restaurantes.id", ondelete="RESTRICT"), index=True
    )
