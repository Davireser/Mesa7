---
name: revisao-seguranca
description: Revisa mudanças do Mesa 7 com checklist de isolamento entre restaurantes (tenant_id e RLS), autorização por papel, recálculo de valores no servidor, webhooks, segredos e LGPD. Use antes de abrir ou aprovar um PR que mexa em rotas, banco, pagamentos ou dados de clientes.
---

# Revisão de segurança

Rode `git diff main...HEAD` e passe por cada item. Para cada problema, indique arquivo:linha, o cenário de ataque e a correção.

## Isolamento entre restaurantes
- [ ] Toda tabela nova tem `tenant_id NOT NULL` (mixin `ComTenant`) e chama `ativar_rls()` na migração (o meta-teste confere).
- [ ] A aplicação conecta como `mesa7_app`; nada roda como dono fora das migrações.
- [ ] Nova função `SECURITY DEFINER` só quando o tenant ainda é desconhecido, com `search_path` fixo, devolvendo o mínimo e `REVOKE ... FROM PUBLIC`.
- [ ] Toda consulta do repositório filtra por `tenant_id`; nenhum `get(id)` sem tenant.
- [ ] `tenant_id` vem do usuário autenticado (ou do `slug` em rota pública), nunca do corpo, query ou header do cliente.
- [ ] Recurso de outro tenant responde 404.

## Autorização
- [ ] Toda rota do painel exige autenticação e papel adequado (`dono`, `gerente`, `atendente`, `entregador`).
- [ ] Entregador só vê pedidos atribuídos a ele, e só enquanto a entrega está em andamento.
- [ ] Rotas públicas expõem só dados públicos (sem custo, margem, telefone de outros clientes).

## Valores e pedidos
- [ ] Total, subtotal, taxa e desconto recalculados no servidor; valores do cliente ignorados.
- [ ] Pedido grava preços congelados.
- [ ] Envio de pedido é idempotente e tem rate limit.
- [ ] Transição de status validada pela regra.

## Pagamentos e webhooks
- [ ] Webhook valida assinatura/token e é idempotente.
- [ ] Pagamento só confirmado por webhook ou consulta ao fornecedor.
- [ ] Nenhum dado de cartão armazenado ou logado.

## Segredos e infraestrutura
- [ ] Nenhum segredo no código, nos testes ou no `.env.example`.
- [ ] CORS restrito aos domínios do Mesa 7.
- [ ] Cookies `httpOnly`, `Secure`, `SameSite`.
- [ ] Entradas validadas por Pydantic/Zod; uploads com tipo e tamanho limitados.

## LGPD
- [ ] Coleta só o necessário (nome, telefone, endereço).
- [ ] Marketing só com consentimento separado.
- [ ] Logs sem telefone, endereço ou CPF completos.
- [ ] Dado novo de cliente coberto pela exportação/exclusão (a partir da Fase 4).
