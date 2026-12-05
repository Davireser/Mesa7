---
titulo: "0001: Transação controlada por quem chama o serviço"
tipo: decisao
status: aceita
data: 2026-12-04
substitui:
substituida_por:
tags: [mesa7, decisao, backend, banco]
---

# 0001: Transação controlada por quem chama o serviço

## Contexto

Vários casos de uso precisam salvar mais de uma coisa de forma atômica. O primeiro é o cadastro
(Parte 4): restaurante **e** usuário dono, ou nada. Se cada serviço fizesse `commit`, um erro ao
criar o dono deixaria um restaurante órfão no banco.

## Opções

| Opção | Prós | Contras |
|---|---|---|
| A. Cada serviço faz `commit` | Simples de ler isoladamente | Não compõe: dois serviços = duas transações |
| B. Quem chama (rota ou caso de uso maior) faz `commit` | Serviços compõem; testes isolam tudo com rollback | Exige disciplina: a rota precisa lembrar do commit |

## Decisão

**B.** Serviços e repositórios só fazem `flush` (via `begin_nested`, que cria um savepoint).
O `commit` fica na camada que define o caso de uso completo, normalmente a rota.

Erros de unicidade do banco são traduzidos no repositório para erros de domínio
(ex.: `uq_restaurantes_slug` → `SlugIndisponivel`), usando savepoint para a transação
continuar utilizável depois do erro.

## Consequências

- Serviços podem ser combinados num mesmo caso de uso (cadastro = restaurante + dono).
- Testes rodam tudo dentro de uma transação desfeita no final.
- Rotas que alteram dados precisam fazer `commit`. Os testes de rota usam a fixture
  `commits` (espião do `commit`) para provar que ele aconteceu.

> [!note] Correção (2026-12-04)
> A versão original dizia que ler o dado de volta numa nova requisição pegaria um commit
> esquecido. Não pega: nos testes, app e teste compartilham a mesma sessão. Por isso foi
> criada a fixture `commits`. A decisão em si não mudou.
