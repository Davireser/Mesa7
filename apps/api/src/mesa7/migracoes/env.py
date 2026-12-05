"""Ambiente do Alembic: aplica as migrações usando a configuração do Mesa 7."""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection

from mesa7.core.config import obter_configuracoes
from mesa7.core.db import criar_engine
from mesa7.modelos import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _executar(conexao: Connection) -> None:
    context.configure(
        connection=conexao,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def rodar_offline() -> None:
    """Gera o SQL sem conectar (alembic upgrade head --sql), útil para revisar."""
    context.configure(
        url=obter_configuracoes().database_url_migracoes,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


async def _rodar_online_async() -> None:
    engine = criar_engine(obter_configuracoes(), para_migracoes=True)
    async with engine.connect() as conexao:
        await conexao.run_sync(_executar)
    await engine.dispose()


def rodar_online() -> None:
    conexao_externa = config.attributes.get("connection")
    if conexao_externa is not None:
        # Conexão fornecida pelos testes: reaproveita em vez de abrir outra.
        _executar(conexao_externa)
    else:
        asyncio.run(_rodar_online_async())


if context.is_offline_mode():
    rodar_offline()
else:
    rodar_online()
