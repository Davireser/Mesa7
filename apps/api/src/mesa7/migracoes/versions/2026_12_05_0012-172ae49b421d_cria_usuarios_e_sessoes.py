"""cria usuarios e sessoes

Revision ID: 172ae49b421d
Revises: 5fd9872bec37
Create Date: 2026-12-05 00:12:47.276216+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "172ae49b421d"
down_revision: str | Sequence[str] | None = "5fd9872bec37"
branch_labels: str | Sequence[str] | None = None


def _datas() -> list[sa.Column[object]]:
    return [
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("papel", sa.String(length=20), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        *_datas(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuarios")),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["restaurantes.id"],
            name=op.f("fk_usuarios_tenant_id_restaurantes"),
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("email", name=op.f("uq_usuarios_email")),
        sa.CheckConstraint(
            "papel IN ('dono', 'gerente', 'atendente', 'entregador')",
            name=op.f("ck_usuarios_papel_valido"),
        ),
        sa.CheckConstraint("email = lower(email)", name=op.f("ck_usuarios_email_minusculo")),
    )
    op.create_index(op.f("ix_usuarios_tenant_id"), "usuarios", ["tenant_id"], unique=False)

    op.create_table(
        "sessoes",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        *_datas(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessoes")),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_sessoes_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sessoes_token_hash")),
    )
    op.create_index(op.f("ix_sessoes_usuario_id"), "sessoes", ["usuario_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_sessoes_usuario_id"), table_name="sessoes")
    op.drop_table("sessoes")
    op.drop_index(op.f("ix_usuarios_tenant_id"), table_name="usuarios")
    op.drop_table("usuarios")
