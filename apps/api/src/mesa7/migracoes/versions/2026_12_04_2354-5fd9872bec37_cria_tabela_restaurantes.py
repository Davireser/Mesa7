"""cria tabela restaurantes

Revision ID: 5fd9872bec37
Revises:
Create Date: 2026-12-04 23:54:53.591529+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "5fd9872bec37"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "restaurantes",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=50), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_restaurantes")),
        sa.UniqueConstraint("slug", name=op.f("uq_restaurantes_slug")),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_restaurantes_slug_formato")
        ),
        sa.CheckConstraint(
            "char_length(slug) BETWEEN 3 AND 50", name=op.f("ck_restaurantes_slug_tamanho")
        ),
    )


def downgrade() -> None:
    op.drop_table("restaurantes")
