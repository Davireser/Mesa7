import os
from collections.abc import AsyncIterator

import pytest
from alembic import command
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import Connection, make_url
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession

from mesa7.core.config import Configuracoes
from mesa7.core.db import criar_engine, obter_sessao
from mesa7.main import criar_app
from mesa7.migracoes import config_alembic

URL_BANCO_TESTE = os.environ.get(
    "MESA7_DATABASE_URL_TESTE",
    "postgresql+asyncpg://mesa7_app:mesa7_app@127.0.0.1:5432/mesa7_test",
)
URL_BANCO_TESTE_MIGRACOES = os.environ.get(
    "MESA7_DATABASE_URL_MIGRACOES_TESTE",
    "postgresql+asyncpg://mesa7:mesa7@127.0.0.1:5432/mesa7_test",
)


@pytest.fixture(scope="session")
def config() -> Configuracoes:
    # Trava de segurança: os testes apagam e recriam dados; nunca rodar fora de um banco *_test.
    for url in (URL_BANCO_TESTE, URL_BANCO_TESTE_MIGRACOES):
        banco = make_url(url).database or ""
        if not banco.endswith("_test"):
            raise RuntimeError(f"Banco de teste precisa terminar em '_test', recebido: {banco}")
    return Configuracoes(  # type: ignore[call-arg]
        _env_file=None,
        ambiente="teste",
        database_url=URL_BANCO_TESTE,
        database_url_migracoes=URL_BANCO_TESTE_MIGRACOES,
    )


@pytest.fixture(scope="session")
async def engine_dono(config: Configuracoes) -> AsyncIterator[AsyncEngine]:
    """Conexão como dono das tabelas: só para migrações e testes de migração."""
    engine = criar_engine(config, para_migracoes=True)

    def _migrar(conexao: Connection) -> None:
        command.upgrade(config_alembic(conexao), "head")

    # O banco de teste é montado pelas migrações (não por create_all): toda rodada as testa.
    async with engine.begin() as conexao:
        await conexao.run_sync(_migrar)
    yield engine
    await engine.dispose()


@pytest.fixture(scope="session")
async def engine(config: Configuracoes, engine_dono: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    """Conexão com o papel restrito da aplicação: é com ela que o RLS é testado de verdade."""
    engine = criar_engine(config)
    yield engine
    await engine.dispose()


@pytest.fixture
async def conexao(engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    """Cada teste roda dentro de uma transação desfeita no final: banco limpo sempre."""
    async with engine.connect() as conexao:
        transacao = await conexao.begin()
        yield conexao
        await transacao.rollback()


@pytest.fixture
async def sessao(conexao: AsyncConnection) -> AsyncIterator[AsyncSession]:
    # create_savepoint: commits feitos pelo código viram savepoints dentro da transação do teste.
    async with AsyncSession(
        bind=conexao, expire_on_commit=False, join_transaction_mode="create_savepoint"
    ) as sessao:
        yield sessao


@pytest.fixture
def app(config: Configuracoes, sessao: AsyncSession) -> FastAPI:
    app = criar_app(config)

    async def _sessao_do_teste() -> AsyncIterator[AsyncSession]:
        yield sessao

    app.dependency_overrides[obter_sessao] = _sessao_do_teste
    return app


@pytest.fixture
async def cliente(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
def commits(sessao: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> list[None]:
    """Espião do commit: prova que a rota confirmou a transação (ADR 0001).

    Necessário porque, nos testes, app e teste compartilham a mesma sessão: ler o dado de
    volta não pegaria um commit esquecido.
    """
    chamadas: list[None] = []
    commit_original = sessao.commit

    async def _commit_espiao() -> None:
        chamadas.append(None)
        await commit_original()

    monkeypatch.setattr(sessao, "commit", _commit_espiao)
    return chamadas
