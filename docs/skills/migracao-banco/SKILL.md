---
name: migracao-banco
description: Cria ou altera tabelas do PostgreSQL do Mesa 7 com Alembic, garantindo tenant_id, índices, Row Level Security e migração reversível. Use ao adicionar modelos, colunas, índices ou políticas no banco.
---

# Migração de banco

## Passo a passo

1. Altere/crie o modelo em `models.py` herdando de `Base` + `ComIdEDatas` (`mesa7.core.modelos`) e importe o módulo em `src/mesa7/modelos.py`.
2. Gere a migração:
   ```bash
   cd apps/api && uv run python -m alembic revision --autogenerate -m "cria tabela pedidos"
   ```
3. **Revise o arquivo gerado à mão.** O autogenerate erra em renomeações, enums e defaults.
4. Para toda tabela de negócio nova, inclua no `upgrade()`:
   ```python
   op.execute("ALTER TABLE pedidos ENABLE ROW LEVEL SECURITY")
   op.execute("ALTER TABLE pedidos FORCE ROW LEVEL SECURITY")
   op.execute("""
       CREATE POLICY isolamento_tenant ON pedidos
       USING (tenant_id = current_setting('app.tenant_id')::uuid)
       WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
   """)
   ```
   e o inverso no `downgrade()`.
5. Índices: `tenant_id` sempre; compostos para as consultas reais, ex.: `(tenant_id, status, criado_em)` em pedidos.
6. Rode `uv run pytest`: os testes aplicam as migrações, verificam que modelos e migrações estão sincronizados (`alembic check`) e fazem o ciclo downgrade → upgrade.
7. Adicione a tabela ao teste de isolamento em `tests/tenancy/`.

## Regras

- Chaves primárias UUID; `tenant_id` `NOT NULL` com FK para `restaurantes`.
- Dinheiro em `INTEGER`/`BIGINT` de centavos.
- Datas `TIMESTAMPTZ`.
- Status como `TEXT` com `CHECK` (mais fácil de evoluir que `ENUM` do Postgres).
- Nunca apagar coluna com dados em uso na mesma migração que para de usá-la: primeiro o código deixa de usar, depois a migração remove.
- Migração de dados separada da migração de esquema.
- O usuário do banco da aplicação **não** é dono das tabelas (senão o RLS é ignorado); `FORCE ROW LEVEL SECURITY` cobre o caso de dono.
