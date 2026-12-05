from typing import Annotated, Any
from uuid import UUID

import pytest
from fastapi import Depends, FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.seguranca import gerar_hash_senha
from mesa7.modulos.autenticacao.dependencias import NOME_DO_COOKIE, requer_papel
from mesa7.modulos.autenticacao.servico import UsuarioAutenticado
from mesa7.modulos.usuarios.models import Usuario
from mesa7.modulos.usuarios.regras import Papel
from mesa7.modulos.usuarios.repositorio import RepositorioUsuarios

CADASTRO: dict[str, Any] = {
    "restaurante_nome": "Zé Lanches",
    "nome": "José da Silva",
    "email": "ze@lanches.com",
    "senha": "senha-forte-123",
}
LOGIN = {"email": "ze@lanches.com", "senha": "senha-forte-123"}


async def _cadastrar(cliente: AsyncClient) -> dict[str, Any]:
    resposta = await cliente.post("/cadastro", json=CADASTRO)
    assert resposta.status_code == 201, resposta.text
    dados: dict[str, Any] = resposta.json()
    return dados


# ---------- cadastro ----------


async def test_cadastro_cria_conta_ja_logada(cliente: AsyncClient, commits: list[None]) -> None:
    resposta = await cliente.post("/cadastro", json=CADASTRO)

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["restaurante"]["slug"] == "ze-lanches"
    assert corpo["usuario"]["papel"] == "dono"
    assert "senha_hash" not in corpo["usuario"]
    assert len(commits) == 1, "a rota precisa confirmar a transação"

    eu = await cliente.get("/auth/eu")
    assert eu.status_code == 200
    assert eu.json()["usuario"]["email"] == "ze@lanches.com"


async def test_cookie_de_sessao_e_protegido(cliente: AsyncClient) -> None:
    resposta = await cliente.post("/cadastro", json=CADASTRO)

    cookie = resposta.headers["set-cookie"].lower()
    assert cookie.startswith(f"{NOME_DO_COOKIE}=")
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/" in cookie


async def test_cadastro_com_email_em_uso(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)

    resposta = await cliente.post(
        "/cadastro", json={**CADASTRO, "restaurante_nome": "Outro", "email": "ZE@lanches.com"}
    )

    assert resposta.status_code == 409
    assert resposta.json()["erro"]["codigo"] == "email_em_uso"


async def test_cadastro_com_senha_fraca(cliente: AsyncClient) -> None:
    resposta = await cliente.post("/cadastro", json={**CADASTRO, "senha": "123"})

    assert resposta.status_code == 422
    assert resposta.json()["erro"]["codigo"] == "senha_fraca"


async def test_cadastro_recusa_campo_gigante(cliente: AsyncClient) -> None:
    resposta = await cliente.post("/cadastro", json={**CADASTRO, "senha": "x" * 10_000})

    assert resposta.status_code == 422


# ---------- login ----------


async def test_login_e_logout(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    cliente.cookies.clear()

    login = await cliente.post("/auth/login", json=LOGIN)
    assert login.status_code == 200
    assert (await cliente.get("/auth/eu")).status_code == 200

    sair = await cliente.post("/auth/sair")
    assert sair.status_code == 204
    assert (await cliente.get("/auth/eu")).status_code == 401


async def test_token_antigo_nao_vale_depois_do_logout(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    token = cliente.cookies[NOME_DO_COOKIE]

    await cliente.post("/auth/sair")
    cliente.cookies.set(NOME_DO_COOKIE, token)  # alguém que copiou o cookie antes

    assert (await cliente.get("/auth/eu")).status_code == 401


async def test_login_com_senha_errada(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    cliente.cookies.clear()

    resposta = await cliente.post("/auth/login", json={**LOGIN, "senha": "errada-errada"})

    assert resposta.status_code == 401
    assert resposta.json()["erro"] == {
        "codigo": "credenciais_invalidas",
        "mensagem": "E-mail ou senha incorretos.",
    }
    assert "set-cookie" not in resposta.headers


async def test_bloqueia_depois_de_5_falhas_mesmo_com_senha_certa(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    for _ in range(5):
        await cliente.post("/auth/login", json={**LOGIN, "senha": "errada-errada"})

    resposta = await cliente.post("/auth/login", json=LOGIN)

    assert resposta.status_code == 429
    assert int(resposta.headers["Retry-After"]) > 0


async def test_login_certo_zera_as_falhas(cliente: AsyncClient) -> None:
    await _cadastrar(cliente)
    for _ in range(4):
        await cliente.post("/auth/login", json={**LOGIN, "senha": "errada-errada"})
    assert (await cliente.post("/auth/login", json=LOGIN)).status_code == 200

    for _ in range(4):
        await cliente.post("/auth/login", json={**LOGIN, "senha": "errada-errada"})

    assert (await cliente.post("/auth/login", json=LOGIN)).status_code == 200


async def test_eu_sem_login(cliente: AsyncClient) -> None:
    resposta = await cliente.get("/auth/eu")

    assert resposta.status_code == 401
    assert resposta.json()["erro"]["codigo"] == "nao_autenticado"


# ---------- papéis ----------


@pytest.fixture
def app_com_rota_de_gerencia(app: FastAPI) -> FastAPI:
    @app.get("/teste/so-gerencia")
    async def so_gerencia(
        atual: Annotated[UsuarioAutenticado, Depends(requer_papel(Papel.DONO, Papel.GERENTE))],
    ) -> dict[str, str]:
        return {"papel": atual.usuario.papel}

    return app


async def test_dono_acessa_rota_de_gerencia(
    app_com_rota_de_gerencia: FastAPI, cliente: AsyncClient
) -> None:
    await _cadastrar(cliente)

    resposta = await cliente.get("/teste/so-gerencia")

    assert resposta.status_code == 200


async def test_atendente_nao_acessa_rota_de_gerencia(
    app_com_rota_de_gerencia: FastAPI, cliente: AsyncClient, sessao: AsyncSession
) -> None:
    corpo = await _cadastrar(cliente)
    await RepositorioUsuarios(sessao).adicionar(
        Usuario(
            tenant_id=UUID(corpo["restaurante"]["id"]),
            nome="Ana Atendente",
            email="ana@lanches.com",
            senha_hash=gerar_hash_senha("senha-da-ana-1"),
            papel=Papel.ATENDENTE,
        )
    )
    cliente.cookies.clear()
    await cliente.post("/auth/login", json={"email": "ana@lanches.com", "senha": "senha-da-ana-1"})

    resposta = await cliente.get("/teste/so-gerencia")

    assert resposta.status_code == 403
    assert resposta.json()["erro"]["codigo"] == "sem_permissao"


# ---------- limite de cadastro ----------


async def test_erros_de_digitacao_no_cadastro_nao_gastam_o_limite(cliente: AsyncClient) -> None:
    for _ in range(6):
        await cliente.post("/cadastro", json={**CADASTRO, "senha": "123"})

    resposta = await cliente.post("/cadastro", json=CADASTRO)

    assert resposta.status_code == 201


async def test_limita_cadastros_por_ip(cliente: AsyncClient) -> None:
    for i in range(5):
        resposta = await cliente.post(
            "/cadastro",
            json={**CADASTRO, "restaurante_nome": f"Loja {i}", "email": f"dono{i}@x.com"},
        )
        assert resposta.status_code == 201

    resposta = await cliente.post("/cadastro", json={**CADASTRO, "email": "outro@x.com"})

    assert resposta.status_code == 429


async def test_falha_de_infraestrutura_no_login_nao_conta_como_tentativa(
    app: FastAPI, cliente: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _cadastrar(cliente)
    cliente.cookies.clear()

    async def _banco_caiu(*_: object, **__: object) -> None:
        raise ConnectionError("banco fora do ar")

    monkeypatch.setattr("mesa7.modulos.autenticacao.rotas.autenticar", _banco_caiu)
    for _ in range(5):
        with pytest.raises(ConnectionError):
            await cliente.post("/auth/login", json=LOGIN)
    monkeypatch.undo()

    assert (await cliente.post("/auth/login", json=LOGIN)).status_code == 200
