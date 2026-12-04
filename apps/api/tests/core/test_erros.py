import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from mesa7.core.erros import (
    Conflito,
    ErroDeDominio,
    Invalido,
    NaoEncontrado,
    registrar_tratadores_de_erro,
)


class _ItemSumiu(NaoEncontrado):
    codigo = "item_nao_encontrado"


@pytest.mark.parametrize(
    ("erro", "status", "codigo"),
    [
        (Invalido("Dado inválido."), 422, "invalido"),
        (NaoEncontrado("Não achei."), 404, "nao_encontrado"),
        (Conflito("Já existe."), 409, "conflito"),
        (_ItemSumiu("O item sumiu."), 404, "item_nao_encontrado"),
    ],
)
async def test_erro_de_dominio_vira_resposta_http_padrao(
    erro: ErroDeDominio, status: int, codigo: str
) -> None:
    app = FastAPI()
    registrar_tratadores_de_erro(app)

    @app.get("/falha")
    async def falha() -> None:
        raise erro

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        resposta = await cliente.get("/falha")

    assert resposta.status_code == status
    assert resposta.json() == {"erro": {"codigo": codigo, "mensagem": str(erro)}}
