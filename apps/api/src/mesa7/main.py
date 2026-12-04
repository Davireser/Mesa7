"""Ponto de entrada da API: `python -m uvicorn mesa7.main:app`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI

from mesa7.core import saude
from mesa7.core.config import Configuracoes, obter_configuracoes
from mesa7.core.db import criar_engine, criar_fabrica_sessoes
from mesa7.core.erros import registrar_tratadores_de_erro
from mesa7.modulos.restaurantes import rotas_publicas as restaurantes_publico


def criar_app(config: Configuracoes | None = None) -> FastAPI:
    """Monta a aplicação. Os testes passam a própria configuração para ter instâncias isoladas."""
    config = config or obter_configuracoes()
    engine = criar_engine(config)

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="Mesa 7", version=version("mesa7"), lifespan=ciclo_de_vida)
    app.state.config = config
    app.state.fabrica_sessoes = criar_fabrica_sessoes(engine)
    registrar_tratadores_de_erro(app)
    app.include_router(saude.router)
    app.include_router(restaurantes_publico.router)
    return app


app = criar_app()
