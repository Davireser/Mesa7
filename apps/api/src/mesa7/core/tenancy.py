"""Tenant (restaurante) da requisição, aplicado no Postgres para o Row Level Security.

`definir_tenant` guarda o tenant na sessão SQLAlchemy. Um gancho em `after_begin` faz
`set_config('app.tenant_id', ..., true)` no começo de CADA transação: o valor é local à
transação, então não vaza para a próxima requisição que pegar a mesma conexão do pool,
e é reaplicado depois de um commit.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

_CHAVE = "mesa7_tenant_id"
_SQL_DEFINIR = text("SELECT set_config('app.tenant_id', :tenant, true)")


def _valor(tenant_id: UUID | None) -> str:
    return str(tenant_id) if tenant_id else ""


async def definir_tenant(sessao: AsyncSession, tenant_id: UUID | None) -> None:
    """Escopa a sessão a um restaurante. `None` = nenhum (o RLS não deixa ver nada)."""
    sessao.info[_CHAVE] = tenant_id
    if sessao.in_transaction():
        # A transação já começou (o gancho já rodou): aplica agora.
        await sessao.execute(_SQL_DEFINIR, {"tenant": _valor(tenant_id)})


def tenant_da_sessao(sessao: AsyncSession) -> UUID | None:
    valor: UUID | None = sessao.info.get(_CHAVE)
    return valor


@event.listens_for(Session, "after_begin")
def _aplicar_tenant_na_transacao(session: Session, _transacao: Any, conexao: Any) -> None:
    if _CHAVE in session.info:
        conexao.execute(_SQL_DEFINIR, {"tenant": _valor(session.info[_CHAVE])})
