---
name: integracao-externa
description: Integra serviços externos ao Mesa 7 atrás de interfaces — Asaas (Pix e assinaturas), Resend (e-mail), Cloudflare R2 (imagens), WhatsApp oficial, mapas, NFC-e, iFood — incluindo webhooks validados e idempotentes. Use ao chamar qualquer API de terceiro ou receber webhook.
---

# Integração externa

Integrações ficam em `apps/api/src/mesa7/integracoes/<servico>/` e **sempre** atrás de uma interface (`Protocol`) definida pelo domínio.

```python
class GatewayPagamento(Protocol):
    async def criar_cobranca_pix(self, pedido_id: UUID, valor_centavos: int) -> CobrancaPix: ...
    def validar_webhook(self, headers: Mapping[str, str], corpo: bytes) -> EventoPagamento: ...
```

## Passo a passo

1. Defina a interface no módulo que usa (ex.: `modulos/pagamentos/portas.py`) com tipos do domínio, não do fornecedor.
2. Implemente o adaptador (`integracoes/asaas/gateway.py`) convertendo para/de o formato do fornecedor.
3. Crie um **fake** em memória (`integracoes/fakes.py`) para testes e desenvolvimento local.
4. Escolha a implementação por configuração (`settings.gateway_pagamento = "asaas" | "fake"`).
5. Teste o adaptador contra o **sandbox** do fornecedor em teste marcado (`@pytest.mark.externo`), fora da CI padrão.

## Webhooks

- Validar autenticidade (token/assinatura do fornecedor) **antes** de qualquer coisa; inválido → 401 e log.
- **Idempotência:** guardar o id do evento do fornecedor em tabela com `UNIQUE`; evento repetido responde 200 sem reprocessar.
- Responder rápido (200) e processar o efeito em transação; trabalho pesado vai para job (ARQ, a partir da Fase 2).
- Pagamento só é confirmado pelo webhook (ou consulta ativa ao fornecedor), nunca pelo retorno do navegador.
- Conferir valor e pedido do evento contra o banco.

## Regras

- Chaves e segredos só em variáveis de ambiente; sandbox em dev/staging.
- Timeout e retry com backoff em toda chamada HTTP (`httpx` com timeout explícito).
- Logar request id do fornecedor, nunca dados pessoais ou de pagamento completos.
- Nenhum dado de cartão passa ou fica no Mesa 7.
- Erro do fornecedor vira erro de domínio (`PagamentoIndisponivel`), com mensagem amigável no checkout.
