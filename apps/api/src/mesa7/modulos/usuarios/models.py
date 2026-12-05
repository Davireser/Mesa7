"""Usuários do painel: pessoas que trabalham num restaurante."""

from sqlalchemy import CheckConstraint, String, true
from sqlalchemy.orm import Mapped, mapped_column

from mesa7.core.modelos import Base, ComIdEDatas, ComTenant
from mesa7.modulos.usuarios.regras import (
    EMAIL_TAMANHO_MAXIMO,
    NOME_TAMANHO_MAXIMO,
    Papel,
)

_PAPEIS_SQL = ", ".join(f"'{p.value}'" for p in Papel)


class Usuario(ComIdEDatas, ComTenant, Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint(f"papel IN ({_PAPEIS_SQL})", name="papel_valido"),
        CheckConstraint("email = lower(email)", name="email_minusculo"),
    )

    nome: Mapped[str] = mapped_column(String(NOME_TAMANHO_MAXIMO))
    # Único na plataforma: o login é só e-mail + senha, sem escolher restaurante.
    email: Mapped[str] = mapped_column(String(EMAIL_TAMANHO_MAXIMO), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    papel: Mapped[str] = mapped_column(String(20))
    ativo: Mapped[bool] = mapped_column(default=True, server_default=true())
