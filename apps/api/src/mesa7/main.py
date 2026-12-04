"""Ponto de entrada da API: `uvicorn mesa7.main:app`."""

from importlib.metadata import version

from fastapi import FastAPI

from mesa7.core import saude


def criar_app() -> FastAPI:
    """Monta a aplicação. Os testes usam esta função para ter instâncias isoladas."""
    app = FastAPI(title="Mesa 7", version=version("mesa7"))
    app.include_router(saude.router)
    return app


app = criar_app()
