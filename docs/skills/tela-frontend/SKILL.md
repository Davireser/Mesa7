---
name: tela-frontend
description: Cria páginas e componentes do frontend do Mesa 7 (Next.js App Router, TypeScript, Tailwind, shadcn/ui, TanStack Query, React Hook Form + Zod) — cardápio público mobile-first, painel do restaurante e PWA do entregador. Use ao construir ou alterar telas, formulários ou chamadas à API no app web.
---

# Tela de frontend

O app fica em `apps/web/`. Três áreas:

| Área | Rota | Público | Prioridade |
|---|---|---|---|
| Cardápio público | `app/(publico)/[slug]/` | Cliente final no celular, 4G fraco | Velocidade e clareza |
| Painel | `app/painel/` | Dono e atendente, computador e celular | Rapidez para operar no pico |
| Entregador | `app/entregador/` | Motoboy, PWA | Botões grandes, poucos passos |

## Passo a passo

1. Confirme o endpoint e o formato no backend (schemas de saída). Espelhe os tipos em `lib/api/` com Zod.
2. **Cardápio público:** Server Component por padrão, dados buscados no servidor, cache por restaurante. Client Component só para carrinho e interações.
3. **Painel:** Client Components com TanStack Query; chaves de query por recurso (`["pedidos", status]`); invalidar após mutações; atualizações em tempo real via SSE atualizando o cache do Query.
4. **Formulários:** React Hook Form + schema Zod; mensagens de erro em português; desabilitar botão durante envio (evita pedido duplicado).
5. Use componentes do shadcn/ui (`npx shadcn add ...`) antes de criar do zero.
6. Teste no viewport de celular (375 px) e no computador.

## Regras

- Valores em centavos vindos da API; formatar só na exibição com `Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" })` em `lib/formatar.ts`.
- O frontend **nunca** envia total, preço ou `tenant_id`; envia ids e quantidades.
- Auth por cookie `httpOnly`: `fetch` com `credentials: "include"`; nada de token no `localStorage`.
- Estados de carregamento, vazio e erro em toda lista.
- Acessibilidade básica: `label` em inputs, contraste, alvos de toque ≥ 44 px.
- Textos da interface em português, linguagem do dono de lanchonete (“Pedido saiu para entrega”, não “Status atualizado”).
