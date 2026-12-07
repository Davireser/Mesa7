---
titulo: Planejamento de desenvolvimento do Mesa 7
tipo: planejamento
status: ativo
versao: 1
criado: 2026-12-04
atualizado: 2026-12-04
tags: [mesa7, planejamento, roadmap, ferramentas]
relacionados: ["[[proposta]]", "[[skills/README|Skills]]"]
---

# Mesa 7: planejamento de desenvolvimento

> [!info] Como usar este documento
> A [[proposta]] diz **o que** o Mesa 7 é. Este documento diz **como** ele vai ser construído: ferramentas, organização do código, fluxo de trabalho e as etapas, com checklists.
> Os itens `- [ ]` viram issues no GitHub Projects. Quando uma etapa termina, marque aqui também.

---

## 1. Princípios

1. **Fase só começa quando a anterior está em uso.** Nada de motoboy antes de ter restaurante recebendo pedido de verdade.
2. **Entregas pequenas e semanais.** Cada semana termina com algo rodando em staging.
3. **Regra de negócio em função pura, com teste.** Preço, taxa, margem e acerto nunca ficam escondidos em rota ou componente.
4. **Isolamento entre restaurantes é inegociável.** Todo dado de negócio tem `tenant_id`, e existe teste provando que um restaurante não vê o outro.
5. **O backend é a fonte da verdade.** Preço, total e status são recalculados e validados no servidor.
6. **Dinheiro em centavos (`int`).** Nunca `float`.
7. **Documentar decisão, não código óbvio.** Toda escolha relevante vira um registro em `docs/decisoes/`.

---

## 2. Ferramentas

### 2.1 Planejamento e documentação

| Ferramenta | Uso |
|---|---|
| **Obsidian** | Vault aberto na pasta `docs/`. Proposta, planejamento, decisões, notas de reunião com restaurantes |
| **GitHub Projects** | Quadro das tarefas (Backlog → Esta semana → Fazendo → Revisão → Feito) |
| **GitHub Issues** | Uma issue por item de checklist deste documento, com label da fase |
| **Mermaid** | Diagramas dentro do próprio markdown (renderiza no Obsidian e no GitHub) |
| **Excalidraw** (plugin do Obsidian) | Rascunhos de telas e fluxos |

**Plugins recomendados no Obsidian:** Dataview (listar decisões por status), Templater (modelos de nota), Excalidraw.

> [!warning] Projeto dentro do OneDrive
> O repositório está em `OneDrive\Documentos\Projetos`. OneDrive + `.git` + `node_modules` + `.venv` costuma dar conflito de sincronização e lentidão. Recomendado: mover o repositório para fora do OneDrive (ex.: `C:\dev\Mesa7`) antes da Fase 0.2 e abrir o vault do Obsidian a partir de lá. O GitHub já é o backup.

### 2.2 Ambiente de desenvolvimento

| Ferramenta | Uso |
|---|---|
| VS Code | Editor |
| Claude Code | Par de programação, usando as [[skills/README\|skills do projeto]] |
| Git + GitHub | Versionamento, PRs, CI |
| Docker Desktop | Postgres e Redis locais via Docker Compose |
| **uv** | Gerenciador do Python 3.12 e das dependências do backend |
| **npm** + Node 24 LTS | Dependências do frontend (`npm ci` na CI; o pnpm.exe é bloqueado pelo Controle de Aplicativo do Windows) |
| `just` ou `Makefile` | Atalhos: `just dev`, `just test`, `just lint`, `just migrate` |
| pre-commit | Ruff, Prettier e checagens antes de cada commit |

### 2.3 Stack do produto

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 (async), Pydantic v2, Alembic |
| Frontend | Next.js (App Router), TypeScript, Tailwind, shadcn/ui, TanStack Query, React Hook Form + Zod |
| Tempo real | Server-Sent Events (recomendado, ver seção 8) |
| Banco | PostgreSQL com Row Level Security |
| Filas e jobs | Redis + ARQ (a partir da Fase 2) |
| Pagamentos | Asaas (Pix dos pedidos e cobrança das assinaturas) |
| Imagens | Cloudflare R2 |
| E-mail | Resend |
| Infra | Docker Compose (local), Railway (API), Vercel (web) |

### 2.4 Qualidade e observabilidade

| Ferramenta | Uso |
|---|---|
| Ruff | Lint e formatação do Python |
| mypy ou pyright | Tipagem do backend |
| pytest + pytest-asyncio + httpx | Testes de regra, de repositório e de API |
| ESLint + Prettier + `tsc` | Qualidade do frontend |
| Vitest | Testes de funções do frontend |
| Playwright | Teste ponta a ponta do fluxo principal (cardápio → pedido → painel) |
| GitHub Actions | CI em todo PR |
| Dependabot | Atualização de dependências |
| Sentry | Erros no backend e no frontend |
| Better Stack ou UptimeRobot | Alerta se o sistema cair no horário de pico |

---

## 3. Organização do repositório

**Monorepo** (recomendado): um repositório, uma CI, PRs que mexem em API e tela juntos.

```text
Mesa7/
├── apps/
│   ├── api/                      # FastAPI
│   │   ├── src/mesa7/
│   │   │   ├── core/             # config, db, segurança, tenancy, eventos
│   │   │   ├── modulos/
│   │   │   │   ├── catalogo/     # models, schemas, repositorio, servico, rotas, regras
│   │   │   │   ├── pedidos/
│   │   │   │   ├── pagamentos/
│   │   │   │   ├── entregas/     # Fase 2
│   │   │   │   ├── custos/       # Fase 3
│   │   │   │   ├── clientes/     # Fase 4
│   │   │   │   ├── mesas/        # Fase 5
│   │   │   │   └── billing/
│   │   │   └── integracoes/      # asaas, resend, r2, mapas (atrás de interfaces)
│   │   ├── migrations/           # Alembic
│   │   ├── tests/
│   │   └── pyproject.toml
│   └── web/                      # Next.js
│       ├── app/
│       │   ├── (publico)/[slug]/ # cardápio público e acompanhamento
│       │   ├── painel/           # painel do restaurante
│       │   └── entregador/       # PWA do motoboy (Fase 2)
│       ├── components/
│       ├── lib/                  # cliente da API, schemas Zod, utilitários
│       └── package.json
├── docs/                         # vault do Obsidian
│   ├── proposta.md
│   ├── planejamento.md
│   ├── decisoes/                 # registros de decisão (ADR)
│   ├── skills/                   # skills do Claude Code
│   └── templates/
├── infra/
│   └── docker-compose.yml
├── .github/workflows/ci.yml
├── justfile
└── README.md
```

Cada módulo de domínio segue o mesmo formato:

| Arquivo | Responsabilidade |
|---|---|
| `models.py` | Tabelas SQLAlchemy (sempre com `tenant_id`) |
| `schemas.py` | Entrada e saída da API (Pydantic) |
| `regras.py` | Funções puras de negócio, sem banco nem HTTP |
| `repositorio.py` | Consultas, sempre filtrando por `tenant_id` |
| `servico.py` | Orquestra regras, repositório, eventos e integrações |
| `rotas.py` | Endpoints FastAPI, autorização por papel |

```mermaid
flowchart LR
    Web[Next.js] -->|HTTP / SSE| Rotas
    Rotas --> Servico
    Servico --> Regras[regras.py<br/>funções puras]
    Servico --> Repo[repositorio.py]
    Servico --> Eventos[eventos internos]
    Servico --> Integ[integracoes/*]
    Repo --> PG[(PostgreSQL<br/>+ RLS)]
    Integ --> Asaas & Resend & R2
```

---

## 4. Fluxo de trabalho

### 4.1 Git

- `main` sempre implantável e protegida: só entra por PR com CI verde.
- Branches curtas: `feat/catalogo-adicionais`, `fix/taxa-bairro`, `docs/decisao-auth`.
- **Conventional Commits em português:** `feat(pedidos): adiciona alerta sonoro`, `fix(checkout): recalcula total no servidor`.
- Merge com *squash*. Uma tag por fase concluída: `v0.1.0` (Fase 0), `v1.0.0` (Fase 1)...

### 4.2 Ciclo de uma tarefa

```mermaid
flowchart LR
    A[Issue no Projects] --> B[Branch]
    B --> C[Regra + teste]
    C --> D[API + tela]
    D --> E[CI verde]
    E --> F[PR + revisão]
    F --> G[Deploy staging]
    G --> H[Marca checklist aqui]
```

### 4.3 Pronto significa (Definition of Done)

- [ ] Regras de negócio com teste
- [ ] Rotas com autorização por papel e filtro de tenant
- [ ] Teste de isolamento atualizado se houver tabela nova
- [ ] Lint, tipos e testes passando no CI
- [ ] Funciona no celular (cardápio e painel)
- [ ] Rodando em staging
- [ ] Documentação e checklist deste arquivo atualizados

### 4.4 Ritmo semanal

Com faculdade, estágio e Draft dividindo o tempo, o ritmo precisa caber na semana:

| Quando | O quê |
|---|---|
| Domingo (30 min) | Escolher 3 a 5 issues para a semana no Projects |
| Dias úteis | Blocos curtos: uma issue por vez, sempre fechando com commit |
| Sábado | Bloco maior: integrar, subir para staging, testar no celular |
| Fim da semana | Nota rápida no Obsidian: o que saiu, o que travou |

---

## 5. Ambientes

| Ambiente | Onde | Para quê |
|---|---|---|
| Local | Docker Compose (Postgres, Redis) + `uvicorn` + `next dev` | Desenvolvimento |
| Staging | Railway + Vercel (preview) + banco separado | Testar antes de produção e demonstrar para restaurantes |
| Produção | Railway + Vercel + banco gerenciado com backup | Restaurantes reais |

Segredos só em variáveis de ambiente. Arquivo `.env.example` versionado, `.env` nunca.

---

## 6. Etapas

```mermaid
gantt
    title Roadmap estimado (ajustar a cada fase)
    dateFormat YYYY-MM-DD
    axisFormat %b/%y
    section Base
    Fase 0 - Fundação             :f0, 2026-12-07, 4w
    Validação com restaurantes    :val, 2026-12-07, 6w
    section Produto
    Fase 1 - MVP (cardápio, pedidos, Pix) :f1, after f0, 10w
    Piloto com restaurantes       :pil, after f1, 4w
    Fase 2 - Entregas e caixa     :f2, after pil, 6w
    Fase 3 - Ficha técnica e lucro :f3, after f2, 6w
    Fase 4 - Fidelidade           :f4, after f3, 5w
    Fase 5 - Mesa por QR          :f5, after f4, 4w
    Fase 6 - Integrações          :f6, after f5, 8w
```

> [!note] As datas são estimativas para um dev com tempo parcial. Reavaliar ao fim de cada fase.

### Fase 0: Fundação (≈ 4 semanas)

**Objetivo:** base técnica pronta, com login e isolamento entre restaurantes funcionando em staging.

#### 0.1 Repositório e documentação
- [x] Proposta do produto
- [x] Planejamento e skills
- [ ] Criar GitHub Projects, labels (`fase-0`…`fase-6`, `backend`, `frontend`, `bug`, `docs`) e issues desta fase
- [ ] Proteger a `main`
- [ ] Registrar as decisões da seção 8 em `docs/decisoes/`
  - [x] [[decisoes/0001-transacao-controlada-por-quem-chama|0001: transação controlada por quem chama]]
  - [x] [[decisoes/0002-sessao-com-token-opaco-em-cookie|0002: sessão com token opaco em cookie]] (resolve "Auth" da seção 8)
  - [x] [[decisoes/0003-isolamento-por-tenant-com-rls|0003: isolamento por tenant com RLS]]
  - [x] [[decisoes/0004-web-fala-com-a-api-pela-mesma-origem|0004: web fala com a API pela mesma origem]]

#### 0.2 Esqueleto do monorepo
- [x] `apps/api` com uv, FastAPI, rota `/saude`
- [x] `apps/web` com Next.js 16, Tailwind 4 (shadcn/ui entra quando o painel precisar de diálogos, tabelas e menus)
- [x] `infra/docker-compose.yml` com Postgres
- [ ] `justfile` com `dev`, `test`, `lint`, `migrate`
- [x] `.env.example`, `.gitignore`, `README.md` com como rodar

#### 0.3 Qualidade e CI
- [x] Ruff, mypy, pytest configurados no backend
- [x] ESLint, Prettier, `tsc` e Vitest + Testing Library no frontend
- [x] pre-commit (hooks locais com o ruff do `uv.lock`)
- [x] GitHub Actions: API (lint, tipos, testes com Postgres de serviço) e Web (lint, formatação, tipos, testes, build)
- [x] Dependabot (uv, npm e GitHub Actions)

#### 0.4 Banco e migrações
- [x] SQLAlchemy async + Alembic
- [x] Modelo base: `id` (UUID), `tenant_id` (mixin `ComTenant`), `criado_em`, `atualizado_em`
- [x] Sessão que executa `SET LOCAL app.tenant_id` por requisição (para o RLS)

#### 0.5 Auth e multi-tenant
- [x] Tabela `restaurantes` (tenant, com `slug`), regras de slug e rota pública por slug
- [x] Tabela `usuarios`
- [x] Papéis: `dono`, `gerente`, `atendente`, `entregador`
- [x] Cadastro do restaurante + primeiro usuário (dono)
- [x] Login com cookie `httpOnly`, `Secure`, `SameSite`; senha com argon2
- [x] Dependência `usuario_atual` / `tenant_atual` e checagem de papel por rota
- [x] Políticas de RLS nas tabelas de negócio
- [x] **Teste de isolamento:** restaurante A não lê nem altera dados do B
- [x] Rate limit no login
- [x] Tela de login, cadastro e casca do painel no Next.js (proxy otimista + DAL na API)

#### 0.6 Deploy de staging
- [ ] API no Railway, web na Vercel (`API_URL`), banco de staging com o papel `mesa7_app`
- [ ] IP real no limitador atrás da Vercel sem aceitar `X-Forwarded-For` forjado (ver ADR 0004)
- [ ] Sentry nos dois lados
- [ ] Deploy automático da `main` para staging

**Pronto quando:** dá para criar um restaurante, logar em staging e o teste de isolamento passa no CI. → tag `v0.1.0`.

#### Em paralelo: validação (seção 8 da [[proposta]])
- [ ] Roteiro de entrevista em `docs/validacao/roteiro.md`
- [ ] Conversar com 10 lanchonetes/restaurantes de Varginha (uma nota por conversa no Obsidian)
- [ ] Pesquisar preços e recursos dos concorrentes → `docs/concorrentes.md`
- [ ] Conseguir 3 interessados no piloto pago

---

### Fase 1: MVP, cardápio + pedidos + Pix (≈ 10 semanas)

**Objetivo:** restaurante recebendo pedidos de verdade pelo link próprio.

#### 1.1 Catálogo
- [x] Categorias com ordenação (API: criar, renomear, remover, reordenar; tela vem em "Telas de gestão")
- [x] Itens com descrição, preço e ordem na categoria (API)
- [ ] Foto dos itens (upload para R2)
- [x] Grupos de adicionais/variações (mín./máx. de escolhas, preço extra; grupos reutilizáveis entre itens; API). A escolha do cliente é conferida contra mín./máx. quando o pedido for criado
- [x] Pausar item esgotado (atendente também pode, no balcão)
- [ ] Horário de funcionamento e "loja fechada"
- [ ] Telas de gestão do cardápio no painel

#### 1.2 Cardápio público
- [ ] Página `mesa7.app/[slug]` mobile-first, rápida (renderizada no servidor)
- [ ] Busca e navegação por categoria
- [ ] Modal do item com adicionais
- [ ] Carrinho salvo no navegador

#### 1.3 Checkout e pedido
- [ ] Entrega ou retirada; dados mínimos (nome, telefone, endereço)
- [ ] Taxa de entrega por bairro (cadastro no painel)
- [ ] **Backend recalcula todo o valor**; preço do cliente é ignorado
- [ ] Pedido guarda nome, preço e adicionais **congelados** no momento da venda
- [ ] Número curto do pedido por restaurante e por dia
- [ ] Rate limit e proteção contra pedidos falsos em massa
- [ ] Idempotência no envio (botão clicado duas vezes = um pedido)

#### 1.4 Painel de pedidos
- [ ] Quadro Kanban com os status abaixo
- [ ] Atualização em tempo real (SSE)
- [ ] Alerta sonoro de pedido novo (com botão para liberar áudio no navegador)
- [ ] Registrar pedido de balcão/telefone
- [ ] Cancelar pedido com motivo

```mermaid
stateDiagram-v2
    [*] --> novo
    novo --> em_preparo: aceitar
    novo --> cancelado: recusar
    em_preparo --> pronto
    pronto --> saiu_para_entrega: entrega
    pronto --> entregue: retirada
    saiu_para_entrega --> entregue
    em_preparo --> cancelado
    entregue --> [*]
    cancelado --> [*]
```

#### 1.5 Pagamentos
- [ ] Interface `GatewayPagamento` + implementação Asaas (sandbox primeiro)
- [ ] Pix com QR code e copia-e-cola no checkout
- [ ] Webhook validado e **idempotente** confirma o pagamento
- [ ] Pagamento na entrega: dinheiro (com troco) ou cartão na maquininha
- [ ] Pedido Pix só vai para a cozinha depois de pago (ou regra configurável)

#### 1.6 Acompanhamento pelo cliente
- [ ] Link público do pedido com token não adivinhável
- [ ] Status em tempo real

#### 1.7 Comanda
- [ ] Página de impressão com CSS para impressora térmica 80 mm (`window.print`)
- [ ] Imprimir ao aceitar o pedido (opcional)

#### 1.8 Preparação do piloto
- [ ] Termos de uso, política de privacidade e contrato de tratamento de dados (rascunho)
- [ ] Backups automáticos + **uma restauração testada**
- [ ] Monitoramento de disponibilidade e alerta no celular
- [ ] Teste Playwright do fluxo: abrir cardápio → pedir → aparecer no painel → aceitar
- [ ] Roteiro de implantação (configurar o cardápio junto com o dono)
- [ ] Produção no ar com domínio

**Pronto quando:** pelo menos 3 restaurantes usam no dia a dia. → tag `v1.0.0`.

---

### Fase 2: Entregas e fechamento de caixa (≈ 6 semanas)
- [ ] Cadastro de entregadores (usuário com papel `entregador`)
- [ ] Atribuir pedido ao entregador
- [ ] PWA do motoboy: lista, endereço, abrir rota no mapa, "entregue"
- [ ] Dados do cliente visíveis só durante a entrega (LGPD)
- [ ] Acerto automático por entregador e por dia (função pura + teste)
- [ ] Fechamento de caixa do dia por forma de pagamento
- [ ] Redis + ARQ para jobs (fechamentos, notificações)
- [ ] Eventos internos: `PedidoEntregue` → acerto do motoboy

### Fase 3: Ficha técnica e lucro (≈ 6 semanas)
- [ ] Insumos com unidade e custo
- [ ] Ficha técnica por item e por adicional
- [ ] Custo congelado no pedido no momento da venda
- [ ] Margem, preço sugerido, lucro por pedido e por dia
- [ ] Ranking de pratos mais e menos lucrativos
- [ ] Alerta quando o custo de um insumo derruba a margem

### Fase 4: Clientes e fidelidade (≈ 5 semanas)
- [ ] Cliente criado automaticamente a partir do pedido (pelo telefone)
- [ ] Programa de pontos (`PedidoEntregue` → pontos)
- [ ] Cupons com regras e limites
- [ ] Consentimento de marketing separado
- [ ] Exportar e apagar dados de um cliente (LGPD)

### Fase 5: Mesa por QR code (≈ 4 semanas)
- [ ] Cadastro de mesas e geração de QR
- [ ] Pedido pela mesa sem login
- [ ] Conta por mesa e fechamento

### Fase 6: Integrações (≈ 8 semanas)
- [ ] WhatsApp oficial (status do pedido e campanhas com consentimento)
- [ ] NFC-e por emissor especializado
- [ ] Integração com iFood para centralizar pedidos

### Contínuo: billing do Mesa 7
- [ ] Planos Essencial, Delivery, Completo
- [ ] Cobrança da mensalidade via Asaas
- [ ] Bloqueio suave por inadimplência

---

## 7. Testes

| Tipo | O que cobre | Onde |
|---|---|---|
| Unitário | `regras.py`: total, taxa, margem, acerto, transições de status | `apps/api/tests/unit` |
| Integração | Repositórios e rotas com Postgres real (container) | `apps/api/tests/integration` |
| Isolamento | Cada tabela nova: tenant A não acessa tenant B | `apps/api/tests/tenancy` |
| Webhook | Assinatura inválida rejeitada, evento repetido não duplica | `apps/api/tests/integration` |
| Frontend | Funções de carrinho e formatação | Vitest |
| Ponta a ponta | Fluxo principal do pedido | Playwright |

---

## 8. Decisões em aberto

Cada decisão vira um arquivo em `docs/decisoes/` (skill [[skills/registrar-decisao/SKILL|registrar-decisao]]). Recomendações iniciais:

| Decisão | Recomendação | Motivo | Até |
|---|---|---|---|
| Monorepo ou separados | **Monorepo** | Um dev, uma CI, PRs completos | Fase 0.2 |
| Auth | ✅ **Auth própria no FastAPI**, token opaco em cookie ([[decisoes/0002-sessao-com-token-opaco-em-cookie\|ADR 0002]]) | O backend já controla tenant, papéis e RLS; evita duas fontes de verdade | Fase 0.5 |
| Banco | **Neon** (ou Postgres do Railway) | Só precisamos do Postgres; branches de banco ajudam no staging | Fase 0.4 |
| Tempo real | **Server-Sent Events** | Painel só recebe eventos; mais simples que WebSocket e funciona bem atrás de proxy | Fase 1.4 |
| Impressão | **Navegador** (`window.print` + CSS 80 mm) | Zero instalação; agente local só se os pilotos pedirem | Fase 1.7 |
| Mapas | Adiar; Fase 1 usa **taxa por bairro** | Distância só é necessária na Fase 2 | Fase 2 |
| Preço dos planos | Após pesquisa de concorrentes | — | Antes do piloto |
| Marca e domínio | Checar Registro.br, INPI e Instagram | — | Fase 0 |

---

## 9. Skills do Claude Code

As skills ficam em [[skills/README|docs/skills]] e descrevem **como** cada tipo de tarefa deve ser feito neste projeto, para que eu (ou o Claude Code) siga sempre o mesmo padrão.

| Skill | Quando usar |
|---|---|
| [[skills/modulo-backend/SKILL\|modulo-backend]] | Criar ou estender um módulo de domínio no FastAPI |
| [[skills/regra-de-negocio/SKILL\|regra-de-negocio]] | Escrever cálculo ou regra (total, taxa, margem, acerto) com teste |
| [[skills/migracao-banco/SKILL\|migracao-banco]] | Criar tabela ou alterar o banco com Alembic + RLS |
| [[skills/tela-frontend/SKILL\|tela-frontend]] | Criar página ou componente no Next.js |
| [[skills/integracao-externa/SKILL\|integracao-externa]] | Integrar Asaas, Resend, R2, WhatsApp, mapas; webhooks |
| [[skills/revisao-seguranca/SKILL\|revisao-seguranca]] | Revisar um PR quanto a tenant, autorização, valores e LGPD |
| [[skills/registrar-decisao/SKILL\|registrar-decisao]] | Registrar uma decisão técnica ou de produto |
| [[skills/fechar-tarefa/SKILL\|fechar-tarefa]] | Rodar checagens, atualizar docs, commitar e abrir PR |

---

## 10. Riscos do desenvolvimento

| Risco | Mitigação |
|---|---|
| Escopo crescer dentro da fase | Item novo vai para o backlog da fase seguinte, não para a atual |
| Semanas sem avanço | Meta semanal pequena; cada sessão termina com commit |
| Bug em pedido no horário de pico | Teste do fluxo principal no CI, Sentry, alerta de queda, deploy fora do horário de pico |
| Vazamento entre restaurantes | Filtro por tenant + RLS + teste de isolamento em toda tabela |
| Dependência de serviço externo | Integrações atrás de interfaces, sandbox nos testes |
| Sincronização do OneDrive | Mover o repositório para fora do OneDrive |
