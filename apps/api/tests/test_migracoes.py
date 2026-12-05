from alembic import command
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

from mesa7.migracoes import config_alembic


async def test_modelos_e_migracoes_estao_sincronizados(engine_dono: AsyncEngine) -> None:
    """Falha se alguém alterou um modelo e esqueceu de gerar a migração."""

    def _checar(conexao: Connection) -> None:
        command.check(config_alembic(conexao))

    async with engine_dono.connect() as conexao:
        await conexao.run_sync(_checar)


async def test_migracoes_sao_reversiveis(engine_dono: AsyncEngine) -> None:
    """Desce tudo e sobe de novo, como dono, numa transação desfeita no final."""

    def _ciclo(conexao_sync: Connection) -> None:
        cfg = config_alembic(conexao_sync)
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")

    async with engine_dono.connect() as conexao:
        transacao = await conexao.begin()
        await conexao.run_sync(_ciclo)
        await transacao.rollback()
