"""Conexão com o PostgreSQL: engine, fábrica de sessões e dependência do FastAPI."""

from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from mesa7.core.config import Configuracoes

# Tempo máximo para abrir uma conexão: com o banco fora do ar, falhar rápido em vez de travar.
_TIMEOUT_CONEXAO_SEGUNDOS = 5


def criar_engine(config: Configuracoes, *, para_migracoes: bool = False) -> AsyncEngine:
    """Cria o engine. Não abre conexão: isso só acontece no primeiro uso.

    `para_migracoes=True` usa o papel dono das tabelas; o padrão é o papel restrito da app.
    """
    url = config.database_url_migracoes if para_migracoes else config.database_url
    return create_async_engine(
        url,
        pool_pre_ping=True,
        connect_args={"timeout": _TIMEOUT_CONEXAO_SEGUNDOS},
    )


def criar_fabrica_sessoes(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False: objetos continuam legíveis depois do commit (essencial em async).
    return async_sessionmaker(engine, expire_on_commit=False)


async def obter_sessao(request: Request) -> AsyncIterator[AsyncSession]:
    """Dependência do FastAPI: uma sessão por requisição, fechada ao final."""
    fabrica: async_sessionmaker[AsyncSession] = request.app.state.fabrica_sessoes
    async with fabrica() as sessao:
        yield sessao


def constraint_violada(erro: IntegrityError) -> str | None:
    """Nome da constraint que o Postgres recusou (ex.: "uq_restaurantes_slug").

    O asyncpg guarda o nome no erro original; o SQLAlchemy o encadeia em `orig.__cause__`.
    """
    causa = getattr(erro.orig, "__cause__", None)
    nome = getattr(causa, "constraint_name", None)
    return nome if isinstance(nome, str) else None
