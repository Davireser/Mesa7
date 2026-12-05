# Mesa 7: API

Backend do Mesa 7 em FastAPI + SQLAlchemy 2 (async) + PostgreSQL.

## Rodar localmente

Requer [uv](https://docs.astral.sh/uv/) e Docker. O Python 3.12 é instalado automaticamente pelo uv.

```bash
# 1. Banco (na raiz do repositório): sobe Postgres com os bancos mesa7 e mesa7_test
docker compose -f infra/docker-compose.yml up -d --wait

# 2. API
cd apps/api
cp .env.example .env                                   # opcional: os padrões já apontam para o Docker
uv sync                                                # cria .venv e instala dependências
uv run python -m alembic upgrade head                  # aplica as migrações
uv run python -m uvicorn mesa7.main:app --reload       # http://127.0.0.1:8000/docs
```

> No Windows com Controle de Aplicativo/Smart App Control ativo, os executáveis
> gerados dentro de `.venv\Scripts` (como `uvicorn.exe`) podem ser bloqueados.
> Por isso usamos `python -m <ferramenta>`, que roda pelo interpretador já confiável.

## Saúde

| Rota | Significado |
|---|---|
| `GET /saude` | O processo está vivo (não toca no banco) |
| `GET /saude/pronto` | Pronto para atender: `200` se o banco responde, `503` se não |

## Rotas

| Rota | Acesso | O que faz |
|---|---|---|
| `GET /saude`, `GET /saude/pronto` | público | Saúde do processo e do banco |
| `GET /publico/restaurantes/{slug}` | público | Dados públicos do restaurante |
| `POST /cadastro` | público (5/h por IP) | Cria restaurante + dono e já entra logado |
| `POST /auth/login` | público (5 falhas/15 min) | Entra; grava o cookie `mesa7_sessao` |
| `POST /auth/sair` | logado | Encerra a sessão no banco e apaga o cookie |
| `GET /auth/eu` | logado | Usuário e restaurante da sessão |

Para exigir papel numa rota: `Depends(requer_papel(Papel.DONO, Papel.GERENTE))`.
Detalhes de segurança da sessão: `docs/decisoes/0002-sessao-com-token-opaco-em-cookie.md`.

> Em produção (atrás do proxy do Railway), rode o uvicorn com `--proxy-headers` para o
> limitador de tentativas enxergar o IP real do cliente.

## Erros

Regras e serviços levantam erros de domínio (`mesa7.core.erros`: `Invalido`, `NaoEncontrado`,
`Conflito`), e um tratador central responde sempre no mesmo formato:

```json
{"erro": {"codigo": "slug_indisponivel", "mensagem": "O endereço 'ze-lanches' já está em uso."}}
```

Serviços não fazem commit; quem chama controla a transação
(ver `docs/decisoes/0001-transacao-controlada-por-quem-chama.md`).

## Migrações

```bash
uv run python -m alembic revision --autogenerate -m "cria tabela x"   # revise o arquivo gerado!
uv run python -m alembic upgrade head
uv run python -m alembic downgrade -1
```

As migrações ficam em `src/mesa7/migracoes/` e todo modelo novo precisa ser importado em
`src/mesa7/modelos.py`. Os testes garantem que modelos e migrações estão sincronizados e que
toda migração é reversível.

## Estrutura

```text
src/mesa7/
├── main.py          # criar_app(): monta a aplicação e registra os routers
├── modelos.py       # importa todos os modelos (metadata completo para o Alembic)
├── core/
│   ├── config.py    # Configuracoes (variáveis MESA7_*)
│   ├── db.py        # engine, sessões e dependência obter_sessao
│   ├── modelos.py   # Base, convenção de nomes, mixin ComIdEDatas
│   └── saude.py     # /saude e /saude/pronto
├── migracoes/       # Alembic (env.py + versions/)
└── modulos/
    ├── restaurantes/  # tenant: regras de slug, modelo, repositório, serviço, rota pública
    ├── usuarios/      # regras de e-mail/senha/nome, papéis, modelo e repositório
    └── autenticacao/  # cadastro, login, sessões, dependências usuario_atual/requer_papel
tests/
└── conftest.py      # banco de teste via migrações + transação desfeita a cada teste
```

## Qualidade

```bash
uv run pytest            # testes (precisam do Postgres do Docker no ar)
uv run ruff check .      # lint
uv run ruff format .     # formatação
uv run mypy              # tipos (modo strict)
```
