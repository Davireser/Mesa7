---
name: regra-de-negocio
description: Implementa regras e cálculos de negócio do Mesa 7 como funções puras com testes (TDD) — total do pedido, adicionais, taxa de entrega por bairro, troco, transições de status, margem e lucro, acerto de motoboy, pontos de fidelidade, cupons. Use sempre que houver cálculo de dinheiro ou regra de estado.
---

# Regra de negócio

Regras ficam em `apps/api/src/mesa7/modulos/<modulo>/regras.py` e são **funções puras**: recebem dados, devolvem resultado ou levantam erro de domínio. Sem banco, HTTP, relógio ou aleatoriedade (passe `agora` como parâmetro).

## Passo a passo (teste primeiro)

1. Liste os casos em linguagem do dono do restaurante antes de codar. Ex.: "X-Burguer R$ 25 + bacon R$ 4, 2 unidades, bairro Centro taxa R$ 5 → total R$ 63".
2. Escreva os testes em `tests/unit/<modulo>/test_regras.py` com `pytest.mark.parametrize`: caso comum, limites, entradas inválidas.
3. Implemente o mínimo para passar.
4. Refatore mantendo os testes verdes.

## Regras fixas do projeto

- **Dinheiro em centavos (`int`).** Nunca `float`. Percentuais com `Decimal` e arredondamento explícito (`ROUND_HALF_UP`), documentado no teste.
- **Erros de domínio** com exceções próprias (`ItemEsgotado`, `TransicaoInvalida`, `BairroNaoAtendido`), traduzidas para HTTP só na camada de rotas.
- **Preço congelado:** o cálculo do pedido recebe os preços atuais e devolve as linhas com nome, preço unitário e adicionais já resolvidos, para serem gravadas no pedido. Depois disso, nada do pedido depende do cardápio.
- **O servidor recalcula tudo.** A regra nunca recebe total ou subtotal vindos do cliente, só ids e quantidades.
- Transições de status ficam numa tabela explícita (`TRANSICOES: dict[Status, set[Status]]`) com teste cobrindo cada transição permitida e proibida.

## Exemplos de regras do roadmap

| Fase | Regra |
|---|---|
| 1 | `calcular_pedido(itens, cardapio, taxa_entrega)`; `taxa_por_bairro(bairro, tabela)`; `calcular_troco(total, pago)`; `pode_transicionar(de, para)`; `loja_aberta(horarios, agora)` |
| 2 | `acerto_entregador(entregas, regra_pagamento)`; `fechamento_caixa(pagamentos)` |
| 3 | `custo_item(ficha_tecnica, insumos)`; `margem(preco, custo)`; `preco_sugerido(custo, margem_alvo)` |
| 4 | `pontos_do_pedido(total, regra)`; `aplicar_cupom(pedido, cupom, agora)` |
