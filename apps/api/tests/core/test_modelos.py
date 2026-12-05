from datetime import datetime
from uuid import UUID

from sqlalchemy import MetaData, String, Table, UniqueConstraint
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from mesa7.core.modelos import CONVENCAO_DE_NOMES, ComIdEDatas


class _BaseDeTeste(DeclarativeBase):
    """Base separada: o modelo de teste não entra no metadata das migrações."""

    metadata = MetaData(naming_convention=CONVENCAO_DE_NOMES)


class _Exemplo(ComIdEDatas, _BaseDeTeste):
    __tablename__ = "_exemplo"
    # TEMPORARY: o papel restrito da aplicação só pode criar tabelas temporárias.
    __table_args__ = (UniqueConstraint("codigo"), {"prefixes": ["TEMPORARY"]})

    codigo: Mapped[str] = mapped_column(String(20))


async def test_gera_id_e_datas_com_fuso(conexao: AsyncConnection, sessao: AsyncSession) -> None:
    await conexao.run_sync(_BaseDeTeste.metadata.create_all)
    exemplo = _Exemplo(codigo="abc")
    sessao.add(exemplo)
    await sessao.flush()
    await sessao.refresh(exemplo)

    assert isinstance(exemplo.id, UUID)
    assert isinstance(exemplo.criado_em, datetime)
    assert exemplo.criado_em.tzinfo is not None, "datas precisam ter fuso horário"
    assert exemplo.atualizado_em == exemplo.criado_em


def test_constraints_tem_nomes_previsiveis() -> None:
    tabela = _Exemplo.__table__
    assert isinstance(tabela, Table)

    nomes = {c.name for c in tabela.constraints}

    assert nomes == {"pk__exemplo", "uq__exemplo_codigo"}
