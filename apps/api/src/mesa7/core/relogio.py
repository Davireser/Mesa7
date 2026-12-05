"""Hora atual como dependência: os testes podem congelar o tempo trocando esta função."""

from datetime import UTC, datetime


def agora() -> datetime:
    return datetime.now(UTC)
