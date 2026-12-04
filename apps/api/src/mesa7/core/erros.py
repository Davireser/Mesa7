"""Erros de domínio e sua tradução para HTTP.

Regras e serviços levantam estes erros sem saber nada de HTTP; o tratador central
os converte numa resposta padrão: {"erro": {"codigo": "...", "mensagem": "..."}}.
"""

from typing import ClassVar

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class ErroDeDominio(Exception):
    """Base dos erros de negócio. Subclasses definem `codigo` e herdam o status HTTP."""

    codigo: ClassVar[str] = "erro"
    status_http: ClassVar[int] = status.HTTP_400_BAD_REQUEST

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem


class Invalido(ErroDeDominio):
    codigo = "invalido"
    status_http = status.HTTP_422_UNPROCESSABLE_CONTENT


class NaoEncontrado(ErroDeDominio):
    codigo = "nao_encontrado"
    status_http = status.HTTP_404_NOT_FOUND


class Conflito(ErroDeDominio):
    codigo = "conflito"
    status_http = status.HTTP_409_CONFLICT


async def _tratar_erro_de_dominio(_: Request, erro: Exception) -> JSONResponse:
    if not isinstance(erro, ErroDeDominio):  # pragma: no cover - só registrado para ErroDeDominio
        raise TypeError(f"Tratador recebeu erro inesperado: {type(erro).__name__}")
    return JSONResponse(
        status_code=erro.status_http,
        content={"erro": {"codigo": erro.codigo, "mensagem": erro.mensagem}},
    )


def registrar_tratadores_de_erro(app: FastAPI) -> None:
    app.add_exception_handler(ErroDeDominio, _tratar_erro_de_dominio)
