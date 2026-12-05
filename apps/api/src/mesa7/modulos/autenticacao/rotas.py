"""Rotas de cadastro, login, logout e usuário atual."""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.config import Configuracoes
from mesa7.core.db import obter_sessao
from mesa7.core.erros import Invalido, MuitasTentativas
from mesa7.core.limitador import LimitadorDeTentativas
from mesa7.core.relogio import agora
from mesa7.modulos.autenticacao.dependencias import NOME_DO_COOKIE, UsuarioAtual
from mesa7.modulos.autenticacao.schemas import (
    CadastroEntrada,
    LoginEntrada,
    RestauranteDoUsuario,
    SessaoSaida,
    UsuarioSaida,
)
from mesa7.modulos.autenticacao.servico import (
    CredenciaisInvalidas,
    DadosDeCadastro,
    abrir_sessao,
    autenticar,
    cadastrar,
    encerrar_sessao,
)
from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.usuarios.models import Usuario

router = APIRouter(tags=["autenticacao"])

Sessao = Annotated[AsyncSession, Depends(obter_sessao)]
Agora = Annotated[datetime, Depends(agora)]


def _config(request: Request) -> Configuracoes:
    config: Configuracoes = request.app.state.config
    return config


def _ip(request: Request) -> str:
    # Atrás de proxy (Railway), o uvicorn precisa de --proxy-headers para isto ser o IP real.
    return request.client.host if request.client else "desconhecido"


def _barrar_se_bloqueado(limitador: LimitadorDeTentativas, chave: str) -> None:
    segundos = limitador.segundos_bloqueado(chave)
    if segundos:
        raise MuitasTentativas(
            "Muitas tentativas. Aguarde alguns minutos e tente de novo.",
            segundos_para_liberar=segundos,
        )


def _saida(usuario: Usuario, restaurante: Restaurante) -> SessaoSaida:
    return SessaoSaida(
        usuario=UsuarioSaida.model_validate(usuario, from_attributes=True),
        restaurante=RestauranteDoUsuario.model_validate(restaurante, from_attributes=True),
    )


async def _iniciar_sessao(
    request: Request, resposta: Response, sessao: AsyncSession, usuario: Usuario, instante: datetime
) -> None:
    config = _config(request)
    duracao = timedelta(days=config.sessao_duracao_dias)
    token = await abrir_sessao(sessao, usuario, agora=instante, duracao=duracao)
    await sessao.commit()  # ADR 0001: a rota confirma; só depois o cookie vai para o cliente.
    resposta.set_cookie(
        NOME_DO_COOKIE,
        token,
        max_age=int(duracao.total_seconds()),
        httponly=True,
        secure=config.cookie_seguro,
        samesite="lax",
        path="/",
    )


@router.post("/cadastro", status_code=status.HTTP_201_CREATED)
async def cadastro(
    entrada: CadastroEntrada,
    request: Request,
    resposta: Response,
    sessao: Sessao,
    instante: Agora,
) -> SessaoSaida:
    limitador: LimitadorDeTentativas = request.app.state.limitador_cadastro
    chave = _ip(request)
    _barrar_se_bloqueado(limitador, chave)

    try:
        usuario, restaurante = await cadastrar(sessao, DadosDeCadastro(**entrada.model_dump()))
    except Invalido:
        raise  # erro de digitação no formulário: não gasta o limite
    except Exception:
        # Conflito (ex.: e-mail em uso) conta: senão o cadastro vira um verificador de e-mails.
        limitador.registrar(chave)
        raise
    limitador.registrar(chave)  # sucesso conta: evita criação de contas em massa
    await _iniciar_sessao(request, resposta, sessao, usuario, instante)
    return _saida(usuario, restaurante)


@router.post("/auth/login")
async def login(
    entrada: LoginEntrada,
    request: Request,
    resposta: Response,
    sessao: Sessao,
    instante: Agora,
) -> SessaoSaida:
    limitador: LimitadorDeTentativas = request.app.state.limitador_login
    chave = f"{entrada.email.strip().lower()}|{_ip(request)}"
    _barrar_se_bloqueado(limitador, chave)

    try:
        usuario = await autenticar(sessao, email=entrada.email, senha=entrada.senha)
    except CredenciaisInvalidas:
        limitador.registrar(chave)  # só senha/e-mail errados contam; falha de infra, não
        raise
    limitador.limpar(chave)

    restaurante = await sessao.get_one(Restaurante, usuario.tenant_id)
    await _iniciar_sessao(request, resposta, sessao, usuario, instante)
    return _saida(usuario, restaurante)


@router.post("/auth/sair", status_code=status.HTTP_204_NO_CONTENT)
async def sair(request: Request, resposta: Response, sessao: Sessao) -> None:
    token = request.cookies.get(NOME_DO_COOKIE)
    if token:
        await encerrar_sessao(sessao, token)
        await sessao.commit()
    config = _config(request)
    resposta.delete_cookie(
        NOME_DO_COOKIE, httponly=True, secure=config.cookie_seguro, samesite="lax", path="/"
    )


@router.get("/auth/eu")
async def eu(atual: UsuarioAtual) -> SessaoSaida:
    return _saida(atual.usuario, atual.restaurante)
