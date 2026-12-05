# Mesa 7 · Web

Next.js 16 (App Router, Cache Components), React 19, Tailwind 4, React Hook Form + Zod.

## Rodar localmente

Requer Node 24.15+ e a API rodando em `http://127.0.0.1:8000` (ver [README da API](../api/README.md)).

```bash
npm ci
npm run dev          # http://localhost:3000
```

O navegador só fala com `/api/*`; o Next repassa para `API_URL` (padrão `http://127.0.0.1:8000`).
Assim o cookie de sessão é da mesma origem, sem CORS ([ADR 0004](../../docs/decisoes/0004-web-fala-com-a-api-pela-mesma-origem.md)).

## Checagens (as mesmas da CI)

```bash
npm run lint
npm run format:check   # npm run format para corrigir
npm run typecheck      # gera os tipos de rota e roda o tsc
npm test               # Vitest + Testing Library (npm run test:watch no dia a dia)
npm run build
```

## Onde fica cada coisa

| Caminho           | O quê                                                         |
| ----------------- | ------------------------------------------------------------- |
| `app/(acesso)/`   | `/entrar` e `/cadastro`                                       |
| `app/painel/`     | Painel do restaurante (toda página chama `obterSessao()`)     |
| `proxy.ts`        | Checagem otimista: sem cookie, `/painel/*` vai para `/entrar` |
| `lib/api.ts`      | Cliente do navegador e tradução de erros da API               |
| `lib/sessao.ts`   | DAL: valida a sessão na API (`/auth/eu`) no servidor          |
| `lib/esquemas.ts` | Validação dos formulários (espelha as regras do domínio)      |
| `components/`     | `Campo`, `Botao`, `AvisoErro`                                 |

> Next 16 muda bastante coisa (`proxy.ts` no lugar de `middleware.ts`, `cookies()` assíncrono,
> Cache Components). Consulte `node_modules/next/dist/docs/` antes de seguir um exemplo antigo.
