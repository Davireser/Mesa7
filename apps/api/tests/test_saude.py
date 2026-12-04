from collections.abc import AsyncIterator

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from mesa7.core.db import obter_sessao


async def test_saude_responde_ok(cliente: AsyncClient) -> None:
    resposta = await cliente.get("/saude")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


async def test_pronto_quando_o_banco_responde(cliente: AsyncClient) -> None:
    resposta = await cliente.get("/saude/pronto")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "banco": "ok"}


async def test_indisponivel_quando_o_banco_nao_responde(app: FastAPI) -> None:
    class SessaoSemBanco:
        async def execute(self, *_: object, **__: object) -> None:
            raise OperationalError("SELECT 1", {}, ConnectionRefusedError())

    async def _sessao_sem_banco() -> AsyncIterator[SessaoSemBanco]:
        yield SessaoSemBanco()

    app.dependency_overrides[obter_sessao] = _sessao_sem_banco

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        resposta = await cliente.get("/saude/pronto")

    assert resposta.status_code == 503
    assert resposta.json() == {"status": "indisponivel", "banco": "erro"}
