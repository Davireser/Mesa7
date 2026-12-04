"""Verificação de saúde usada pelo monitoramento e pelo deploy."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["saude"])


class SaudeSaida(BaseModel):
    status: Literal["ok"]


@router.get("/saude")
async def saude() -> SaudeSaida:
    return SaudeSaida(status="ok")
