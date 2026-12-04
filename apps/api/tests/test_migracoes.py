from alembic import command
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from mesa7.migracoes import config_alembic


async def test_modelos_e_migracoes_estao_sincronizados(engine: AsyncEngine) -> None:
    """Falha se alguém alterou um modelo e esqueceu de gerar a migração."""

    def _checar(conexao: Connection) -> None:
        command.check(config_alembic(conexao))

    async with engine.connect() as conexao:
        await conexao.run_sync(_checar)


async def test_migracoes_sao_reversiveis(conexao: AsyncConnection) -> None:
    """Desce tudo e sobe de novo. Roda na transação do teste, que é desfeita no final."""

    def _ciclo(conexao_sync: Connection) -> None:
        cfg = config_alembic(conexao_sync)
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")

    await conexao.run_sync(_ciclo)
