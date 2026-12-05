"""isolamento por tenant com rls

Revision ID: 9034f211c752
Revises: cd8e9c52db12

- RLS em usuarios: o papel da aplicação só enxerga linhas do tenant em app.tenant_id.
- Funções SECURITY DEFINER para o login e a sessão, que precisam achar o usuário ANTES
  de saber o tenant. Rodam como dono (que não é afetado pelo RLS sem FORCE) e devolvem
  só (usuario_id, tenant_id): nada de ler a tabela inteira de outros restaurantes.
"""

from collections.abc import Sequence

from alembic import op

from mesa7.migracoes.rls import ativar_rls, desativar_rls

revision: str = "9034f211c752"
down_revision: str | Sequence[str] | None = "cd8e9c52db12"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PAPEL = "mesa7_app"
# search_path fixo: impede que um objeto com o mesmo nome em outro schema seja usado
# no lugar do nosso dentro de uma função que roda com privilégios do dono.
_SEGURA = "LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public"


def upgrade() -> None:
    ativar_rls("usuarios")

    op.execute(f"""
        CREATE FUNCTION mesa7_identificar_por_email(p_email text)
        RETURNS TABLE (usuario_id uuid, tenant_id uuid) {_SEGURA} AS $$
            SELECT u.id, u.tenant_id FROM public.usuarios u WHERE u.email = p_email
        $$
    """)
    op.execute(f"""
        CREATE FUNCTION mesa7_identificar_sessao(p_token_hash text, p_agora timestamptz)
        RETURNS TABLE (usuario_id uuid, tenant_id uuid) {_SEGURA} AS $$
            SELECT u.id, u.tenant_id
            FROM public.sessoes s JOIN public.usuarios u ON u.id = s.usuario_id
            WHERE s.token_hash = p_token_hash AND s.expira_em > p_agora
        $$
    """)
    for assinatura in (
        "mesa7_identificar_por_email(text)",
        "mesa7_identificar_sessao(text, timestamptz)",
    ):
        # Por padrão qualquer papel executa funções novas: fecha para todos e libera só a app.
        op.execute(f"REVOKE ALL ON FUNCTION {assinatura} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {assinatura} TO {PAPEL}")


def downgrade() -> None:
    op.execute("DROP FUNCTION mesa7_identificar_sessao(text, timestamptz)")
    op.execute("DROP FUNCTION mesa7_identificar_por_email(text)")
    desativar_rls("usuarios")
