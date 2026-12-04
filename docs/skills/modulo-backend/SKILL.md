---
name: modulo-backend
description: Cria ou estende um módulo de domínio do backend do Mesa 7 (FastAPI + SQLAlchemy async) seguindo o padrão models/schemas/regras/repositorio/servico/rotas, com tenant_id e autorização por papel. Use ao criar endpoints, entidades ou funcionalidades de catalogo, pedidos, pagamentos, entregas, custos, clientes, mesas ou billing.
---

# Módulo de backend

Módulos ficam em `apps/api/src/mesa7/modulos/<modulo>/`. Nomes de domínio em português (`pedido`, `item`, `restaurante`), código técnico pode ser em inglês quando for convenção da biblioteca.

## Estrutura

| Arquivo | Regra |
|---|---|
| `models.py` | Herda do modelo base (`id` UUID, `tenant_id`, `criado_em`, `atualizado_em`). Toda tabela de negócio tem `tenant_id` indexado. |
| `schemas.py` | Pydantic v2. Schemas separados para entrada (`ItemCriar`, `ItemAtualizar`) e saída (`ItemSaida`). **Nunca** aceitar `tenant_id`, `id`, preços calculados ou status final vindos do cliente. |
| `regras.py` | Funções puras (ver skill `regra-de-negocio`). Sem import de SQLAlchemy, FastAPI ou integrações. |
| `repositorio.py` | Recebe `tenant_id` no construtor; **toda** consulta filtra por ele. Nada de `session.get(Modelo, id)` sem checar o tenant. |
| `servico.py` | Orquestra: valida com regras, persiste pelo repositório, publica eventos, chama integrações por interface. |
| `rotas.py` | `APIRouter` fino. Pega `tenant_atual` e `usuario_atual` das dependências e exige papel com `requer_papel(...)`. |

## Passo a passo

1. Leia `docs/proposta.md` (seção do módulo) e `docs/planejamento.md` (checklist da fase) para confirmar o escopo. Não implemente nada de fase futura.
2. Escreva primeiro as regras puras e seus testes (`tests/unit/<modulo>/`).
3. Crie/ajuste `models.py` e gere a migração (skill `migracao-banco`).
4. Escreva schemas, repositório, serviço e rotas.
5. Registre o router em `mesa7/main.py`.
6. Testes de integração das rotas com Postgres real (`tests/integration/<modulo>/`): caminho feliz, validação, papel sem permissão (403), recurso de outro tenant (404).
7. Adicione a tabela ao teste de isolamento (`tests/tenancy/`).
8. Rode `just lint` e `just test`.

## Convenções

- Dinheiro em centavos (`int`), campos com sufixo `_centavos`.
- Datas sempre com fuso (`DateTime(timezone=True)`), em UTC no banco.
- Recurso de outro tenant responde **404**, não 403 (não revela que existe).
- Rotas públicas (cardápio por `slug`) ficam em `rotas_publicas.py` e só retornam campos públicos.
- Eventos entre módulos via `core/eventos.py` (ex.: `PedidoEntregue`), nunca import direto do serviço de outro módulo para efeitos colaterais.
