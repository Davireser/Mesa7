"""Configurações da aplicação, lidas de variáveis de ambiente com prefixo MESA7_."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Ambiente = Literal["local", "teste", "staging", "producao"]

_ESQUEMAS_POSTGRES = ("postgres://", "postgresql://", "postgresql+asyncpg://")


class Configuracoes(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MESA7_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ambiente: Ambiente = "local"
    # A aplicação usa um papel restrito (sem superusuário/BYPASSRLS) para o RLS valer.
    database_url: str = "postgresql+asyncpg://mesa7_app:mesa7_app@127.0.0.1:5432/mesa7"
    # Migrações rodam com o dono das tabelas.
    database_url_migracoes: str = "postgresql+asyncpg://mesa7:mesa7@127.0.0.1:5432/mesa7"
    sessao_duracao_dias: int = 7

    @property
    def cookie_seguro(self) -> bool:
        """Cookie só via HTTPS fora da máquina local (em http://localhost seria recusado)."""
        return self.ambiente in ("staging", "producao")

    @field_validator("database_url", "database_url_migracoes")
    @classmethod
    def _normalizar_para_asyncpg(cls, url: str) -> str:
        """Provedores entregam `postgres://`; o SQLAlchemy async precisa do driver explícito."""
        for esquema in _ESQUEMAS_POSTGRES:
            if url.startswith(esquema):
                return "postgresql+asyncpg://" + url.removeprefix(esquema)
        raise ValueError("database_url precisa ser uma URL do PostgreSQL")


@lru_cache
def obter_configuracoes() -> Configuracoes:
    """Instância única por processo; nos testes, use `obter_configuracoes.cache_clear()`."""
    return Configuracoes()
