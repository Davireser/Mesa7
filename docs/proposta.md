---
titulo: Proposta do Mesa 7
tipo: proposta
status: rascunho
versao: 2
criado: 2026-12-04
tags: [mesa7, proposta, produto]
---

# Mesa 7: proposta do produto

> **Mesa 7**: do pedido à entrega, sabendo quanto cada pedido dá de lucro.

## 1. Visão

O Mesa 7 é uma **plataforma completa de operação** para **restaurantes, lanchonetes e sanduicherias**, começando por Varginha e pelo Sul de Minas.

Em um só lugar, o negócio terá:

- **Cardápio digital** com pedido online
- **Gestão de pedidos** do recebimento à entrega
- **Delivery próprio** com controle de motoboys
- **Pedidos na mesa** por QR code
- **Lucro real** de cada prato e de cada pedido
- **Clientes que voltam**, com fidelidade e recompra

## 2. Problema

- Pedidos chegam soltos pelo WhatsApp, telefone e balcão, e se perdem ou saem errados.
- Marketplaces cobram comissão alta por pedido e ficam com os dados do cliente.
- O acerto com os motoboys é feito no papel no fim da noite.
- O dono não sabe a margem de cada prato nem quanto lucra por pedido.
- O cliente compra uma vez e some.

## 3. Público-alvo

| Segmento | Prioridade |
|---|---|
| Lanchonetes e hamburguerias com delivery | Alta |
| Sanduicherias | Alta |
| Restaurantes pequenos (à la carte, PF, self-service) | Alta |
| Pizzarias | Média (exigem meio a meio e tamanhos) |
| Marmitarias | Média (módulo futuro de assinatura) |

**Perfil do comprador:** dono que trabalha no próprio negócio, usa o celular para quase tudo, depende do WhatsApp e quer vender direto, sem pagar comissão a marketplace.

## 4. Diferenciais

Ter cardápio e pedidos não diferencia ninguém, porque todos os concorrentes têm. O Mesa 7 se diferencia por:

1. **Lucro por pedido:** a ficha técnica integrada mostra a margem real de cada venda, não só o faturamento.
2. **Sem comissão por pedido:** mensalidade fixa, e o cliente final é do restaurante.
3. **Acerto automático de motoboys:** entregas, taxas e fechamento do dia sem papel.
4. **Fidelidade e recompra nativas:** o histórico de pedidos já alimenta as campanhas.
5. **Implantação e suporte locais:** alguém da região configura o sistema junto com o dono.

## 5. Módulos da plataforma

### 5.1 Cardápio digital
- Link próprio do restaurante (ex.: `mesa7.app/lanchonete-do-ze`)
- Categorias, fotos, descrições e preços
- Adicionais e variações (ponto da carne, tamanho, sem cebola)
- Horário de funcionamento e pausa de itens esgotados
- Taxa de entrega por bairro ou por distância

### 5.2 Pedidos
- Checkout do cliente: entrega, retirada ou mesa
- Painel em quadro (Kanban): novo → em preparo → pronto → saiu para entrega → entregue
- Alerta sonoro de pedido novo
- Impressão na cozinha (comanda)
- Registro de pedidos do balcão e do telefone
- Status do pedido para o cliente por link

### 5.3 Pagamentos
- Pix online com confirmação automática
- Pagamento na entrega (dinheiro com troco, cartão na maquininha)
- Fechamento de caixa do dia

### 5.4 Entregas e motoboys
- Cadastro de entregadores
- Atribuição de pedidos ao entregador
- Tela simples do motoboy no celular: endereço, rota no mapa e "entregue"
- Acerto automático por entregador e por dia

### 5.5 Mesa e salão
- QR code por mesa para pedir pelo celular
- Conta por mesa e fechamento da conta

### 5.6 Gestão e lucro
- Insumos e ficha técnica por prato
- Custo, margem e preço sugerido
- Lucro por pedido e por dia
- Pratos mais e menos lucrativos
- Alerta quando um insumo sobe e derruba a margem

### 5.7 Clientes e fidelidade
- Cadastro automático a partir dos pedidos
- Programa de pontos
- Cupons
- Recompra via WhatsApp (com consentimento)

### 5.8 Integrações futuras
- WhatsApp oficial (notificações e campanhas)
- Emissão de NFC-e por um serviço especializado
- Integração com iFood para centralizar pedidos

## 6. Roadmap

O produto é completo, mas a construção é **por fases**. Cada fase precisa estar em uso por restaurantes reais antes da próxima.

| Fase | Entrega | Objetivo |
|---|---|---|
| 0 | Documentação, esqueleto do projeto, auth e multi-tenant | Base técnica pronta |
| 1 | **Cardápio digital + pedidos + painel + Pix** | Restaurante recebendo pedidos de verdade |
| 2 | Entregas e motoboys + fechamento de caixa | Fechar a operação de delivery |
| 3 | Ficha técnica + lucro por pedido | Ativar o principal diferencial |
| 4 | Clientes + fidelidade + cupons | Gerar recompra |
| 5 | Mesa por QR code | Atender o salão |
| 6 | WhatsApp oficial, NFC-e e iFood | Integrações |

### 6.1 Escopo da Fase 1 (MVP)
- [ ] Cadastro do restaurante (tenant), usuários e papéis
- [ ] Cardápio com categorias, itens, fotos e adicionais
- [ ] Página pública do cardápio, pensada para celular
- [ ] Carrinho e checkout (entrega ou retirada)
- [ ] Taxa de entrega por bairro
- [ ] Pix online + pagamento na entrega
- [ ] Painel de pedidos com status e alerta sonoro
- [ ] Link de acompanhamento do pedido para o cliente
- [ ] Impressão simples da comanda

**Fora da Fase 1:** motoboys, ficha técnica, fidelidade, mesas, NFC-e, WhatsApp oficial e iFood.

## 7. Modelo de negócio

Mensalidade fixa, **sem comissão por pedido**. Valores são **hipóteses** e precisam ser comparados com os concorrentes antes de definir.

| Plano | Inclui |
|---|---|
| Essencial | Cardápio digital, pedidos e Pix |
| Delivery | Essencial + motoboys e fechamento de caixa |
| Completo | Tudo, incluindo lucro por pedido, fidelidade e mesas |

- Taxas do Pix repassadas de forma transparente.
- Plano anual com desconto.
- Primeiros clientes com condição especial em troca de feedback e depoimento.

## 8. Validação

1. Conversar com 10 lanchonetes e restaurantes de Varginha.
2. Perguntar como recebem pedidos hoje, quanto pagam de comissão e como acertam com os motoboys.
3. Mapear o que usam hoje e por que ficariam ou trocariam.
4. Oferecer piloto **pago** da Fase 1.
5. Critério de sucesso: **pelo menos 3** restaurantes usando no dia a dia.

## 9. Concorrência

| Tipo | Exemplos | Como o Mesa 7 se posiciona |
|---|---|---|
| Marketplace | iFood | Complementa: o canal próprio fica sem comissão |
| Cardápio e pedidos | Anota AI, Goomer, Cardápio Web | Lucro por pedido e suporte local |
| PDV e gestão | Saipos, Consumer | Mais simples e focado no pequeno negócio |

**Pendente:** pesquisar preços e funcionalidades atuais de cada concorrente.

## 10. Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 (async), Pydantic v2, Alembic |
| Frontend | Next.js (App Router), TypeScript, Tailwind, shadcn/ui, TanStack Query, React Hook Form + Zod |
| Tempo real | WebSocket (FastAPI) ou Server-Sent Events para o painel de pedidos |
| Banco | PostgreSQL (Supabase ou Neon) com Row Level Security |
| Filas e jobs | Redis + ARQ (a partir da Fase 2) |
| Mapas | A decidir (Google Maps ou alternativa aberta) |
| Infra | Docker Compose (local), Railway (backend), Vercel (frontend), Cloudflare R2 (imagens) |
| Auth | Supabase Auth ou fastapi-users (**a decidir**) |
| Pagamentos | Asaas (Pix e cobrança das assinaturas) |
| E-mail | Resend |
| Qualidade | uv, Ruff, pytest, GitHub Actions, Dependabot, Sentry |

### 10.1 Aplicações

| App | Quem usa | Formato |
|---|---|---|
| Cardápio público | Cliente final | Web, mobile-first |
| Painel do restaurante | Dono, gerente e atendente | Web/PWA (computador e celular) |
| App do entregador | Motoboy | PWA no celular |

## 11. Arquitetura

- **Monolito modular** organizado por domínio: `catalogo`, `pedidos`, `pagamentos`, `entregas`, `mesas`, `custos`, `clientes`, `billing`.
- **Regras de negócio** em funções puras e testáveis (preço do pedido, taxa de entrega, margem, acerto do motoboy).
- **Integrações externas** atrás de interfaces (pagamento, e-mail, WhatsApp, mapas, NFC-e).
- **Eventos internos** entre módulos (ex.: `PedidoEntregue` gera o acerto do motoboy e os pontos de fidelidade).
- **Preço congelado no pedido:** o pedido guarda o preço e o custo do momento da venda, não referências que mudam depois.

### 11.1 Multi-tenancy
- Banco compartilhado com `tenant_id` em todas as tabelas de negócio.
- O `tenant_id` vem sempre do usuário autenticado, nunca do frontend.
- No cardápio público, o restaurante é identificado pelo slug, e só dados públicos são expostos.
- Repositórios recebem o `tenant_id` e filtram toda consulta.
- **Row Level Security** como segunda camada.
- Teste automatizado garantindo que um restaurante não acessa dados de outro.

## 12. Segurança

- Senhas com argon2 ou bcrypt; tokens em cookie `httpOnly`, `Secure` e `SameSite`.
- Rate limit no login e no checkout público (contra pedidos falsos em massa).
- Autorização por papel no backend, em cada rota.
- **O backend recalcula o valor do pedido**: preço vindo do navegador nunca é confiável.
- Pagamento só confirmado por webhook validado e idempotente.
- Nenhum dado de cartão armazenado.
- Segredos em variáveis de ambiente; CORS restrito.
- Backups automáticos com restauração testada.

## 13. LGPD

- O restaurante é o **controlador** e o Mesa 7 é o **operador** dos dados dos clientes finais.
- Termos de uso, política de privacidade e contrato de tratamento de dados.
- Coletar só o necessário para o pedido (nome, telefone e endereço).
- Consentimento separado para mensagens de marketing.
- Endereços e telefones visíveis para o motoboy só durante a entrega.
- Permitir exportar e apagar os dados de um cliente.
- Revisar os termos com um profissional antes de escalar.

## 14. Riscos

| Risco | Mitigação |
|---|---|
| Mercado concorrido | Diferenciais da seção 4 e foco regional |
| Escopo enorme para um dev só | Fases curtas e nada da próxima fase antes da atual estar em uso |
| Sistema cair no horário de pico | Monitoramento, testes e suporte definido para noites e fins de semana |
| Pedido perdido ou duplicado | Status confiáveis, idempotência e alerta sonoro |
| Exigência de nota fiscal | Integrar um emissor especializado, não construir do zero |
| Falta de tempo (faculdade, estágio, Draft) | Metas semanais pequenas |
| Vazamento entre restaurantes | Filtro por tenant, RLS e testes |

## 15. Decisões em aberto

- [ ] Auth: Supabase Auth ou fastapi-users?
- [ ] Banco: Supabase ou Neon?
- [ ] Tempo real: WebSocket ou Server-Sent Events?
- [ ] Serviço de mapas e cálculo de distância
- [ ] Impressão da comanda: navegador ou app/agente local?
- [ ] Preços dos planos, após pesquisa de concorrentes
- [ ] Domínio e disponibilidade da marca "Mesa 7" (Registro.br, INPI e Instagram)
- [ ] Monorepo ou repositórios separados?

## 16. Próximos documentos

- [[arquitetura]]
- [[modelo-de-dados]]
- [[regras-de-negocio]]
- [[fluxo-do-pedido]]
- [[roadmap]]
- [[decisoes]]
- [[concorrentes]]
