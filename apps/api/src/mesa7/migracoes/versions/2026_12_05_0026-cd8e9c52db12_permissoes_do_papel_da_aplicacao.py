"""permissoes do papel da aplicacao

Revision ID: cd8e9c52db12
Revises: 172ae49b421d

O papel mesa7_app (criado pela infraestrutura, com senha) recebe só o necessário:
ler e gravar dados. Não cria nem altera tabelas, e não é dono delas, então o
Row Level Security vale para ele.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "cd8e9c52db12"
down_revision: str | Sequence[str] | None = "172ae49b421d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PAPEL = "mesa7_app"


def upgrade() -> None:
    # O papel é do cluster e tem senha: quem cria é a infraestrutura, não a migração.
    op.execute(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{PAPEL}') THEN
                RAISE EXCEPTION 'Papel {PAPEL} não existe. Crie-o antes de migrar '
                    '(ver infra/postgres/init/00-papel-da-aplicacao.sql).';
            END IF;
        END
        $$;
    """)
    op.execute(f"GRANT USAGE ON SCHEMA public TO {PAPEL}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {PAPEL}")
    # Tabelas criadas no futuro (pelo dono, via migrações) já nascem com as mesmas permissões.
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {PAPEL}"
    )
    # A tabela de controle do Alembic é só do dono.
    op.execute(f"REVOKE ALL ON alembic_version FROM {PAPEL}")


def downgrade() -> None:
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM {PAPEL}"
    )
    op.execute(f"REVOKE SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public FROM {PAPEL}")
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {PAPEL}")
