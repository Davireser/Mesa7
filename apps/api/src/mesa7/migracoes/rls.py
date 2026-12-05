"""Ajudantes de Row Level Security para usar dentro das migrações.

Toda tabela de negócio (com tenant_id) deve chamar `ativar_rls("tabela")` no upgrade e
`desativar_rls("tabela")` no downgrade. Um teste garante que nenhuma fica de fora.
"""

from alembic import op

# nullif: depois que uma transação com set_config local termina, a variável volta como ''
# (e não NULL) naquela conexão; ''::uuid daria erro. Com NULL, a comparação não casa nada.
_TENANT_ATUAL = "nullif(current_setting('app.tenant_id', true), '')::uuid"


def ativar_rls(tabela: str) -> None:
    op.execute(f"ALTER TABLE {tabela} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY isolamento_tenant ON {tabela} "
        f"USING (tenant_id = {_TENANT_ATUAL}) "
        f"WITH CHECK (tenant_id = {_TENANT_ATUAL})"
    )


def desativar_rls(tabela: str) -> None:
    op.execute(f"DROP POLICY IF EXISTS isolamento_tenant ON {tabela}")
    op.execute(f"ALTER TABLE {tabela} DISABLE ROW LEVEL SECURITY")
