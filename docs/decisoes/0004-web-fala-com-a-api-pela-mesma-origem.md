---
titulo: "0004: Web fala com a API pela mesma origem (rewrite /api)"
tipo: decisao
status: aceita
data: 2026-12-04
substitui:
substituida_por:
tags: [mesa7, decisao, seguranca, autenticacao, frontend]
---

# 0004: Web fala com a API pela mesma origem (rewrite `/api`)

## Contexto

A [[0002-sessao-com-token-opaco-em-cookie|ADR 0002]] põe a sessão num cookie `HttpOnly` e avisa
que web (Vercel) e API (Railway) precisariam do mesmo domínio registrável; caso contrário o cookie
vira "de terceiro" e o navegador bloqueia. Isso amarraria até os previews (`*.vercel.app`) a um
domínio próprio e exigiria CORS com credenciais.

## Opções

| Opção | Prós | Contras |
|---|---|---|
| A. Domínio comum (`mesa7.app` + `api.mesa7.app`) e CORS | Navegador fala direto com a API | Previews da Vercel não logam; CORS com credenciais para manter; depende de domínio já no início |
| B. Next reescreve `/api/*` para a API | Mesma origem: sem CORS, cookie de primeira parte, previews funcionam | Um salto a mais (Vercel → API); a API vê o IP da Vercel |
| C. BFF: Server Actions/Route Handlers chamam a API e copiam o cookie | Controle total no servidor do Next | Duplica cada rota; dois lugares para errar na sessão |

## Decisão

**B.** O navegador só fala com a própria origem; `next.config.ts` repassa `/api/:path*` para
`API_URL`. A API continua sendo a única autoridade de sessão.

- **Navegador:** `lib/api.ts` (`chamarApi`) chama `/api/...` com `credentials: "same-origin"`.
- **Servidor do Next:** `lib/sessao.ts` (`obterSessao`, a DAL) chama `API_URL/auth/eu` repassando
  o cookie. 401 → `/entrar`; qualquer outra falha **propaga** (API fora do ar não desloga ninguém).
- **`proxy.ts`:** checagem otimista só em `/painel/*` (sem cookie → `/entrar`). Nunca redireciona
  `/entrar` → `/painel`, senão um cookie vencido entraria em loop.
- Sem `use cache: private` na sessão: depois de sair, nada da sessão anterior pode sobrar no cache.

## Consequências

- O cookie fica preso ao domínio do web (host-only). A exigência de domínio comum da ADR 0002 cai.
- `API_URL` é lida no **build** (rewrites). Na Vercel, o build falha se ela faltar.
- **Toda página do painel chama `obterSessao()`**, dentro de `<Suspense>` (Cache Components).
  O layout não protege as filhas: layouts não re-renderizam a cada navegação.
- Com PPR, a casca estática do painel chega antes do redirecionamento de uma sessão inválida.
  Por isso a casca nunca leva dado de restaurante: tudo que depende da sessão fica atrás da DAL.
- **IP real para o limitador (pendente para o staging, 0.6):** a API passa a ver o IP da Vercel.
  Precisa ler `X-Forwarded-For`, mas só quando a requisição vier mesmo do proxy; se a API ficar
  pública, alguém pode chamá-la direto forjando o cabeçalho. Opções: cabeçalho secreto
  compartilhado entre Vercel e API, ou API acessível só pela rede privada. Decidir e testar no 0.6.
