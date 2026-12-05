"""Dependências do FastAPI para exigir login e papel nas rotas do painel."""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import obter_sessao
from mesa7.core.erros import NaoAutenticado, SemPermissao
from mesa7.core.relogio import agora
from mesa7.modulos.autenticacao.servico import UsuarioAutenticado, usuario_da_sessao
from mesa7.modulos.usuarios.regras import Papel

NOME_DO_COOKIE = "mesa7_sessao"


async def usuario_atual(
    request: Request,
    sessao: Annotated[AsyncSession, Depends(obter_sessao)],
    instante: Annotated[datetime, Depends(agora)],
) -> UsuarioAutenticado:
    token = request.cookies.get(NOME_DO_COOKIE, "")
    autenticado = await usuario_da_sessao(sessao, token, agora=instante)
    if autenticado is None:
        raise NaoAutenticado("Faça login para continuar.")
    return autenticado


UsuarioAtual = Annotated[UsuarioAutenticado, Depends(usuario_atual)]


def requer_papel(*papeis: Papel) -> Callable[..., Awaitable[UsuarioAutenticado]]:
    """Uso: `Depends(requer_papel(Papel.DONO, Papel.GERENTE))`."""
    permitidos = frozenset(papeis)

    async def _verificar(atual: UsuarioAtual) -> UsuarioAutenticado:
        if atual.usuario.papel not in permitidos:
            raise SemPermissao("Você não tem permissão para esta ação.")
        return atual

    return _verificar
