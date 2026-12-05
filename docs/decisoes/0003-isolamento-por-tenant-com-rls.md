---
titulo: "0003: Isolamento por tenant com Row Level Security"
tipo: decisao
status: aceita
data: 2026-12-05
substitui:
substituida_por:
tags: [mesa7, decisao, seguranca, banco, multi-tenant]
---

# 0003: Isolamento por tenant com Row Level Security

## Contexto

Vazamento entre restaurantes é o pior erro possível do Mesa 7 (proposta, seções 11.1 e 14).
A primeira camada é o código: repositórios filtram por `tenant_id`. Basta um filtro esquecido
para vazar, então o banco precisa ser a segunda camada.

Ao implementar, descobrimos que a aplicação conectava como `mesa7`, **superusuário com
BYPASSRLS e dono das tabelas**: o Postgres ignoraria qualquer política.

## Opções

| Opção | Prós | Contras |
|---|---|---|
| A. Só filtro no código | Simples | Um esquecimento vaza dados |
| B. RLS + papel restrito para a app | O banco barra mesmo com bug no código | Login precisa achar o usuário antes de saber o tenant |
| C. Um schema/banco por restaurante | Isolamento físico | Migrações N vezes; caro para centenas de restaurantes pequenos |

## Decisão

**B.**

- **Dois papéis.** `mesa7` (dono) só roda migrações. A API conecta como `mesa7_app`:
  `NOSUPERUSER NOBYPASSRLS`, não é dono, só `SELECT/INSERT/UPDATE/DELETE`
  (via `ALTER DEFAULT PRIVILEGES`). O papel é criado pela infraestrutura (tem senha);
  a migração falha com mensagem clara se ele não existir.
- **Política única** (`migracoes/rls.py`), em toda tabela com `tenant_id`:
  `tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid`.
  Sem tenant definido, nada é visível. O `nullif` evita erro quando a variável volta como `''`.
- **Tenant por transação.** `definir_tenant(sessao, id)` guarda o tenant na sessão e um gancho
  `after_begin` do SQLAlchemy roda `set_config('app.tenant_id', id, true)` no início de cada
  transação: não vaza para a próxima requisição do pool e sobrevive a commits.
- **Login e sessão** precisam do usuário antes do tenant. Usam funções `SECURITY DEFINER`
  (`mesa7_identificar_por_email`, `mesa7_identificar_sessao`) que rodam como dono, com
  `search_path` fixo, devolvem só `(usuario_id, tenant_id)` e só `mesa7_app` pode executar.
- **Sem `FORCE ROW LEVEL SECURITY`**: com FORCE, as funções acima (dono) também seriam barradas.
  A proteção vem de a aplicação não ser dona.
- `restaurantes` não tem RLS (é a tabela de tenants e alimenta o cardápio público).
  `sessoes` não tem `tenant_id` e só guarda hashes de token.

## Consequências

- Testes rodam como `mesa7_app` (as migrações, como dono): o RLS é testado de verdade.
- Meta-testes quebram a CI se o papel da aplicação ganhar superusuário/BYPASSRLS/posse
  ou se uma tabela com `tenant_id` ficar sem RLS.
- Em produção (Neon/Railway) é preciso criar o papel `mesa7_app` e usar duas URLs:
  `MESA7_DATABASE_URL` (app) e `MESA7_DATABASE_URL_MIGRACOES` (dono).
- Cada transação ganha um `SELECT set_config(...)` extra: custo desprezível.
- Rotas de "sistema" que precisem atravessar tenants (ex.: relatórios do Mesa 7) exigem
  função `SECURITY DEFINER` específica e revisão de segurança.
