"""Verificações de saúde usadas pelo monitoramento e pelo deploy.

- /saude: o processo está vivo (liveness). Não toca em dependências.
- /saude/pronto: a API consegue atender (readiness). Checa o banco.
"""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import obter_sessao

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/saude", tags=["saude"])


class SaudeSaida(BaseModel):
    status: Literal["ok"]


class ProntidaoSaida(BaseModel):
    status: Literal["ok", "indisponivel"]
    banco: Literal["ok", "erro"]


@router.get("")
async def saude() -> SaudeSaida:
    return SaudeSaida(status="ok")


@router.get(
    "/pronto",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ProntidaoSaida}},
)
async def pronto(
    sessao: Annotated[AsyncSession, Depends(obter_sessao)], resposta: Response
) -> ProntidaoSaida:
    try:
        await sessao.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        # Detalhe só no log; a resposta pública não expõe nada da infraestrutura.
        logger.exception("Banco de dados indisponível na verificação de prontidão")
        resposta.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ProntidaoSaida(status="indisponivel", banco="erro")
    return ProntidaoSaida(status="ok", banco="ok")
