# Mesa 7: API

Backend do Mesa 7 em FastAPI.

## Rodar localmente

Requer [uv](https://docs.astral.sh/uv/). O Python 3.12 é instalado automaticamente pelo uv.

```bash
cd apps/api
uv sync                                   # cria .venv e instala dependências
uv run python -m uvicorn mesa7.main:app --reload    # http://localhost:8000/docs
```

> No Windows com Controle de Aplicativo/Smart App Control ativo, os executáveis
> gerados dentro de `.venv\Scripts` (como `uvicorn.exe`) podem ser bloqueados.
> Por isso usamos `python -m uvicorn`, que roda pelo interpretador já confiável.

## Estrutura

```text
src/mesa7/
├── main.py        # criar_app(): monta a aplicação e registra os routers
├── core/          # infraestrutura compartilhada (saúde, config, banco, segurança)
└── modulos/       # domínios: catalogo, pedidos, pagamentos... (a partir da Parte 3)
tests/
└── conftest.py    # fixtures: app isolada e cliente HTTP assíncrono
```

## Qualidade

```bash
uv run pytest            # testes
uv run ruff check .      # lint
uv run ruff format .     # formatação
uv run mypy              # tipos
```
