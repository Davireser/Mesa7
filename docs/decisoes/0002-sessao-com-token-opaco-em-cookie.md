---
titulo: "0002: Sessão com token opaco em cookie httpOnly"
tipo: decisao
status: aceita
data: 2026-12-04
substitui:
substituida_por:
tags: [mesa7, decisao, seguranca, autenticacao]
---

# 0002: Sessão com token opaco em cookie httpOnly

## Contexto

A proposta pede tokens em cookie `httpOnly`, `Secure` e `SameSite` (seção 12) e deixava em aberto
"Supabase Auth ou fastapi-users". O painel precisa de logout de verdade (ex.: celular do
atendente perdido) e de bloquear na hora um usuário desativado.

## Opções

| Opção | Prós | Contras |
|---|---|---|
| A. JWT no cookie | Sem consulta ao banco por requisição | Não dá para revogar antes de expirar; desativar usuário não derruba a sessão |
| B. Token opaco + tabela `sessoes` | Logout e desativação valem na hora; simples de auditar | Uma consulta por requisição autenticada (indexada, barata) |
| C. Supabase Auth / fastapi-users | Pronto | Segunda fonte de verdade para usuário, tenant e papel; menos controle |

## Decisão

**B**, implementada no próprio FastAPI:

- Token aleatório de 256 bits (`secrets.token_urlsafe(32)`); o banco guarda só o **SHA-256**.
- Cookie `mesa7_sessao`: `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` em staging/produção, 7 dias.
- Senhas com **argon2id**, calculado numa thread para não travar o event loop.
- Login com mensagem única ("E-mail ou senha incorretos.") e tempo equivalente para
  e-mail existente ou não (verificação contra um hash fictício).
- Limite: 5 falhas de login por e-mail+IP em 15 min; 5 cadastros por IP por hora
  (erros de validação do formulário não contam). Responde 429 com `Retry-After`.
- E-mail único na plataforma: o login não precisa saber o restaurante.

## Consequências

- **Deploy:** API e web precisam compartilhar o mesmo domínio registrável
  (ex.: `mesa7.app` e `api.mesa7.app`). Em domínios diferentes (`*.vercel.app` +
  `*.railway.app`) o cookie vira "de terceiro" e os navegadores bloqueiam.
- `SameSite=Lax` protege contra CSRF vindo de outros sites; se um dia houver subdomínio de
  terceiros sob `mesa7.app`, adicionar checagem de `Origin` nas rotas que alteram dados.
- O limitador é em memória por processo. Com mais de uma instância (Fase 2), mover para Redis.
- Atrás de proxy, rodar o uvicorn com `--proxy-headers` para o IP do limitador ser o real.
- Quem trabalha em dois restaurantes precisa de dois e-mails (aceitável no MVP).
