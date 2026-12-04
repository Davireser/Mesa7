from httpx import AsyncClient


async def test_saude_responde_ok(cliente: AsyncClient) -> None:
    resposta = await cliente.get("/saude")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
