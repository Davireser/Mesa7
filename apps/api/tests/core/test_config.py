from typing import Any

import pytest
from pydantic import ValidationError

from mesa7.core.config import Configuracoes


def _config(**valores: Any) -> Configuracoes:
    # _env_file=None: o teste não pode depender de um .env na máquina de quem roda.
    return Configuracoes(_env_file=None, **valores)  # type: ignore[call-arg]


def test_le_variaveis_de_ambiente_com_prefixo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MESA7_AMBIENTE", "staging")
    monkeypatch.setenv("MESA7_DATABASE_URL", "postgresql+asyncpg://u:s@db:5432/mesa7")

    config = Configuracoes(_env_file=None)  # type: ignore[call-arg]

    assert config.ambiente == "staging"
    assert config.database_url == "postgresql+asyncpg://u:s@db:5432/mesa7"


def test_ambiente_padrao_e_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MESA7_AMBIENTE", raising=False)

    assert _config().ambiente == "local"


def test_rejeita_ambiente_desconhecido() -> None:
    with pytest.raises(ValidationError):
        _config(ambiente="produção-teste")


@pytest.mark.parametrize(
    "url_recebida",
    [
        "postgres://u:s@host:5432/mesa7",  # formato do Railway/Heroku
        "postgresql://u:s@host:5432/mesa7",  # formato do Neon
        "postgresql+asyncpg://u:s@host:5432/mesa7",
    ],
)
def test_normaliza_url_do_banco_para_asyncpg(url_recebida: str) -> None:
    config = _config(database_url=url_recebida)

    assert config.database_url == "postgresql+asyncpg://u:s@host:5432/mesa7"


def test_rejeita_banco_que_nao_e_postgres() -> None:
    with pytest.raises(ValidationError):
        _config(database_url="mysql://u:s@host/mesa7")
