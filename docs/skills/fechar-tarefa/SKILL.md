---
name: fechar-tarefa
description: Finaliza uma tarefa do Mesa 7 — roda lint, tipos e testes, confere a Definition of Done, atualiza o checklist do planejamento, faz commit no padrão Conventional Commits em português e abre o PR. Use ao terminar uma issue ou quando pedirem para commitar/abrir PR.
---

# Fechar tarefa

## Passo a passo

1. **Checagens** (pare e corrija se algo falhar):
   ```bash
   just lint
   just test
   ```
   Se mexeu no web: `npm --prefix apps/web run lint`, `run typecheck`, `test` e `run build`.
2. **Definition of Done** (`docs/planejamento.md`, seção 4.3): regras com teste, rotas com papel e tenant, teste de isolamento, funciona no celular.
3. Se a mudança mexe em rotas, banco, pagamentos ou dados de clientes, rode a skill `revisao-seguranca`.
4. **Docs:** marque `- [x]` nos itens concluídos de `docs/planejamento.md`; se houve decisão, use `registrar-decisao`.
5. **Commit** em branch própria (nunca direto na `main`):
   ```text
   feat(pedidos): adiciona alerta sonoro de pedido novo

   Toca som ao chegar pedido pelo SSE e pede permissão de áudio
   na primeira interação do atendente.

   Refs #12
   ```
   Tipos: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`. Escopo = módulo.
6. **PR** com `gh pr create`: título igual ao commit principal; corpo com *O quê*, *Por quê*, *Como testar* e `Closes #N`.
7. Não comite `.env`, segredos, `node_modules`, `.venv` nem arquivos de workspace do Obsidian.
