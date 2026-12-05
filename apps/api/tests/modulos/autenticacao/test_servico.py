from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.autenticacao.models import Sessao
from mesa7.modulos.autenticacao.servico import (
    CredenciaisInvalidas,
    DadosDeCadastro,
    EmailEmUso,
    abrir_sessao,
    autenticar,
    cadastrar,
    encerrar_sessao,
    usuario_da_sessao,
)
from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.usuarios.regras import Papel, SenhaFraca

AGORA = datetime(2026, 12, 5, 20, 0, tzinfo=UTC)
DURACAO = timedelta(days=7)


def _dados(**mudancas: str) -> DadosDeCadastro:
    dados = {
        "restaurante_nome": "Zé Lanches",
        "nome": "José da Silva",
        "email": "Ze@Lanches.com",
        "senha": "senha-forte-123",
    }
    dados.update(mudancas)
    return DadosDeCadastro(**dados)


async def _contar_restaurantes(sessao: AsyncSession) -> int:
    return await sessao.scalar(select(func.count()).select_from(Restaurante)) or 0


# ---------- cadastro ----------


async def test_cadastro_cria_restaurante_e_dono(sessao: AsyncSession) -> None:
    usuario, restaurante = await cadastrar(sessao, _dados())

    assert restaurante.slug == "ze-lanches"
    assert usuario.tenant_id == restaurante.id
    assert usuario.papel == Papel.DONO
    assert usuario.email == "ze@lanches.com"
    assert usuario.senha_hash.startswith("$argon2id$")


async def test_cadastro_com_email_em_uso_nao_deixa_restaurante_orfao(
    sessao: AsyncSession,
) -> None:
    await cadastrar(sessao, _dados())
    antes = await _contar_restaurantes(sessao)

    with pytest.raises(EmailEmUso):
        await cadastrar(sessao, _dados(restaurante_nome="Outro Lugar", email="ZE@lanches.com"))

    assert await _contar_restaurantes(sessao) == antes


async def test_cadastro_valida_tudo_antes_de_gravar(sessao: AsyncSession) -> None:
    with pytest.raises(SenhaFraca):
        await cadastrar(sessao, _dados(senha="123"))

    assert await _contar_restaurantes(sessao) == 0


# ---------- login ----------


async def test_autentica_com_email_e_senha_corretos(sessao: AsyncSession) -> None:
    await cadastrar(sessao, _dados())

    usuario = await autenticar(sessao, email="  ZE@lanches.com ", senha="senha-forte-123")

    assert usuario.email == "ze@lanches.com"


@pytest.mark.parametrize(
    ("email", "senha"),
    [
        ("ze@lanches.com", "senha-errada"),
        ("ninguem@lanches.com", "senha-forte-123"),
        ("isso-nem-e-email", "senha-forte-123"),
    ],
)
async def test_falha_de_login_tem_sempre_a_mesma_mensagem(
    sessao: AsyncSession, email: str, senha: str
) -> None:
    await cadastrar(sessao, _dados())

    with pytest.raises(CredenciaisInvalidas, match=r"^E-mail ou senha incorretos\.$"):
        await autenticar(sessao, email=email, senha=senha)


async def test_usuario_inativo_nao_entra(sessao: AsyncSession) -> None:
    usuario, _ = await cadastrar(sessao, _dados())
    usuario.ativo = False
    await sessao.flush()

    with pytest.raises(CredenciaisInvalidas):
        await autenticar(sessao, email="ze@lanches.com", senha="senha-forte-123")


async def test_restaurante_inativo_bloqueia_login(sessao: AsyncSession) -> None:
    _, restaurante = await cadastrar(sessao, _dados())
    restaurante.ativo = False
    await sessao.flush()

    with pytest.raises(CredenciaisInvalidas):
        await autenticar(sessao, email="ze@lanches.com", senha="senha-forte-123")


# ---------- sessões ----------


async def test_sessao_aberta_identifica_o_usuario(sessao: AsyncSession) -> None:
    usuario, restaurante = await cadastrar(sessao, _dados())
    token = await abrir_sessao(sessao, usuario, agora=AGORA, duracao=DURACAO)

    resultado = await usuario_da_sessao(sessao, token, agora=AGORA + timedelta(days=1))

    assert resultado is not None
    assert resultado.usuario.id == usuario.id
    assert resultado.restaurante.id == restaurante.id


async def test_banco_guarda_so_o_hash_do_token(sessao: AsyncSession) -> None:
    usuario, _ = await cadastrar(sessao, _dados())
    token = await abrir_sessao(sessao, usuario, agora=AGORA, duracao=DURACAO)

    guardado = await sessao.scalar(select(Sessao.token_hash))

    assert guardado is not None
    assert guardado != token


async def test_sessao_expirada_nao_vale(sessao: AsyncSession) -> None:
    usuario, _ = await cadastrar(sessao, _dados())
    token = await abrir_sessao(sessao, usuario, agora=AGORA, duracao=DURACAO)

    assert await usuario_da_sessao(sessao, token, agora=AGORA + DURACAO) is None


@pytest.mark.parametrize("token", ["", "token-inventado"])
async def test_token_desconhecido_nao_vale(sessao: AsyncSession, token: str) -> None:
    assert await usuario_da_sessao(sessao, token, agora=AGORA) is None


async def test_sessao_de_usuario_desativado_para_de_valer(sessao: AsyncSession) -> None:
    usuario, _ = await cadastrar(sessao, _dados())
    token = await abrir_sessao(sessao, usuario, agora=AGORA, duracao=DURACAO)
    usuario.ativo = False
    await sessao.flush()

    assert await usuario_da_sessao(sessao, token, agora=AGORA) is None


async def test_encerrar_sessao_invalida_o_token(sessao: AsyncSession) -> None:
    usuario, _ = await cadastrar(sessao, _dados())
    token = await abrir_sessao(sessao, usuario, agora=AGORA, duracao=DURACAO)

    await encerrar_sessao(sessao, token)

    assert await usuario_da_sessao(sessao, token, agora=AGORA) is None
