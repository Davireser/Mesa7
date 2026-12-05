# Mesa 7

[![CI](https://github.com/Davireser/Mesa7/actions/workflows/ci.yml/badge.svg)](https://github.com/Davireser/Mesa7/actions/workflows/ci.yml)

> Do pedido à entrega, sabendo quanto cada pedido dá de lucro.

Plataforma de operação para restaurantes, lanchonetes e sanduicherias: cardápio digital, pedidos, Pix, delivery próprio, mesa por QR code, lucro por pedido e fidelidade.

## Documentação

A pasta [`docs/`](docs/) é um vault do Obsidian.

- [Proposta do produto](docs/proposta.md)
- [Planejamento de desenvolvimento](docs/planejamento.md): ferramentas, estrutura, fluxo de trabalho e etapas
- [Skills do Claude Code](docs/skills/README.md)

## Status

Fase 0: fundação. Backend com banco, cadastro, login e isolamento entre restaurantes (RLS);
web com cadastro, login e casca do painel. Tudo testado na CI a cada push.

Para rodar localmente: [README da API](apps/api/README.md) e [README do web](apps/web/README.md).
