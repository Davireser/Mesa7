"""Migrações do banco (Alembic). Ficam dentro do pacote para irem junto no deploy."""

from pathlib import Path

from alembic.config import Config

_PASTA = Path(__file__).parent


def config_alembic(conexao: object | None = None) -> Config:
    """Config do Alembic sem depender do alembic.ini (usada pelos testes e por scripts).

    Se `conexao` (síncrona, de `AsyncConnection.run_sync`) for passada, o env.py a reutiliza.
    """
    cfg = Config()
    cfg.set_main_option("script_location", str(_PASTA))
    if conexao is not None:
        cfg.attributes["connection"] = conexao
    return cfg
