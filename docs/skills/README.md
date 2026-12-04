---
titulo: Skills do Mesa 7
tipo: indice
tags: [mesa7, skills, claude-code]
---

# Skills do Mesa 7

Skills são instruções que o **Claude Code** carrega quando a tarefa combina com a descrição delas. Cada skill é uma pasta com um `SKILL.md` (frontmatter `name` + `description` e o passo a passo).

Elas também servem como **guia para mim**: é o padrão de como cada tipo de tarefa é feito no projeto.

| Skill | Quando usar |
|---|---|
| [[modulo-backend/SKILL\|modulo-backend]] | Criar ou estender um módulo de domínio no FastAPI |
| [[regra-de-negocio/SKILL\|regra-de-negocio]] | Cálculo ou regra de negócio (total, taxa, margem, acerto, status) |
| [[migracao-banco/SKILL\|migracao-banco]] | Tabela nova ou alteração no banco (Alembic + RLS) |
| [[tela-frontend/SKILL\|tela-frontend]] | Página ou componente no Next.js |
| [[integracao-externa/SKILL\|integracao-externa]] | Asaas, Resend, R2, WhatsApp, mapas, webhooks |
| [[revisao-seguranca/SKILL\|revisao-seguranca]] | Revisar mudança quanto a tenant, autorização, valores e LGPD |
| [[registrar-decisao/SKILL\|registrar-decisao]] | Registrar decisão técnica ou de produto (ADR) |
| [[fechar-tarefa/SKILL\|fechar-tarefa]] | Checagens finais, docs, commit e PR |

## Como ativar no Claude Code

O Claude Code procura skills de projeto em `.claude/skills/<nome>/SKILL.md`. A fonte da verdade fica aqui em `docs/skills/` (para ler no Obsidian); para ativar, copie as pastas:

```powershell
New-Item -ItemType Directory -Force .claude\skills; Copy-Item -Recurse -Force docs\skills\* .claude\skills\ -Exclude README.md
```

Ao editar uma skill, edite aqui e copie de novo.

## Documentos de referência

- [[../proposta|Proposta]]
- [[../planejamento|Planejamento]]
