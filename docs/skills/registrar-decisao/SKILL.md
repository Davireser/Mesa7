---
name: registrar-decisao
description: Registra uma decisão técnica ou de produto do Mesa 7 como ADR em docs/decisoes/, no formato do Obsidian, e atualiza as listas de decisões em aberto. Use quando algo for decidido (auth, banco, tempo real, mapas, impressão, preços, arquitetura) ou quando uma decisão antiga for substituída.
---

# Registrar decisão

## Passo a passo

1. Veja o próximo número em `docs/decisoes/` (`0001`, `0002`, ...).
2. Crie `docs/decisoes/NNNN-titulo-curto.md` a partir de `docs/templates/decisao.md`.
3. Preencha: contexto (o problema, em 2–4 linhas), opções consideradas com prós e contras, decisão, consequências (o que fica mais fácil e o que fica mais difícil).
4. `status`: `proposta` enquanto discute, `aceita` quando decidida, `substituida` se outra a substituir (com link `[[NNNN-...]]` nos dois sentidos).
5. Marque o item em **Decisões em aberto** de `docs/proposta.md` (seção 15) e a linha correspondente em `docs/planejamento.md` (seção 8), com link para o ADR.
6. Commit: `docs(decisoes): NNNN titulo-curto`.

## Regras

- Uma decisão por arquivo.
- Decisão aceita não é editada; para mudar, crie outra que a substitui.
- Escrever para o "eu" de daqui a seis meses: por que decidimos, não só o quê.
