---
name: migracao-banco
description: Cria ou altera tabelas do PostgreSQL do Mesa 7 com Alembic, garantindo tenant_id, índices, Row Level Security e migração reversível. Use ao adicionar modelos, colunas, índices ou políticas no banco.
---

# Migração de banco

## Passo a passo

1. Altere/crie o modelo em `models.py` herdando de `Base` + `ComIdEDatas` e, se for dado de um restaurante, `ComTenant` (`mesa7.core.modelos`). Importe o módulo em `src/mesa7/modelos.py`.
2. Gere a migração:
   ```bash
   cd apps/api && uv run python -m alembic revision --autogenerate -m "cria tabela pedidos"
   ```
3. **Revise o arquivo gerado à mão.** O autogenerate erra em renomeações, enums e defaults.
4. Para toda tabela com `tenant_id`, use o ajudante (mesma política em todas as tabelas):
   ```python
   from mesa7.migracoes.rls import ativar_rls, desativar_rls

   def upgrade() -> None:
       op.create_table("pedidos", ...)
       ativar_rls("pedidos")

   def downgrade() -> None:
       desativar_rls("pedidos")
       op.drop_table("pedidos")
   ```
   **Não use `FORCE ROW LEVEL SECURITY`**: as funções `SECURITY DEFINER` de login rodam como dono e
   precisam passar pelo RLS. Quem é barrado é o papel `mesa7_app`, que não é dono (ver ADR 0003).
   Permissões de leitura/escrita para `mesa7_app` vêm sozinhas (`ALTER DEFAULT PRIVILEGES`).
5. Índices: `tenant_id` sempre; compostos para as consultas reais, ex.: `(tenant_id, status, criado_em)` em pedidos.
6. Rode `uv run pytest`: os testes aplicam as migrações, verificam que modelos e migrações estão sincronizados (`alembic check`) e fazem o ciclo downgrade → upgrade.
7. Se a tabela tem regra de acesso própria, adicione um caso em `tests/tenancy/`. O meta-teste
   `test_toda_tabela_com_tenant_tem_rls_e_politica` já falha sozinho se você esquecer o passo 4.

## Regras

- Chaves primárias UUID; `tenant_id` `NOT NULL` com FK para `restaurantes`.
- Dinheiro em `INTEGER`/`BIGINT` de centavos.
- Datas `TIMESTAMPTZ`.
- Status como `TEXT` com `CHECK` (mais fácil de evoluir que `ENUM` do Postgres).
- Nunca apagar coluna com dados em uso na mesma migração que para de usá-la: primeiro o código deixa de usar, depois a migração remove.
- Migração de dados separada da migração de esquema.
- Migrações rodam como dono (`MESA7_DATABASE_URL_MIGRACOES`); a aplicação roda como `mesa7_app`, sem superusuário, sem BYPASSRLS e sem ser dona das tabelas. Nunca conecte a aplicação como dono.
- O RLS é a **segunda** camada: repositórios continuam filtrando por `tenant_id`.
