"""Sessões de login. O token fica no cookie; aqui só o hash dele."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from mesa7.core.modelos import Base, ComIdEDatas


class Sessao(ComIdEDatas, Base):
    __tablename__ = "sessoes"

    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    # CASCADE: apagar o usuário encerra todas as sessões dele.
    usuario_id: Mapped[UUID] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
