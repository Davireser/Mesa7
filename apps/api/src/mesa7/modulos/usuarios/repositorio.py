"""Acesso ao banco para usuários."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import constraint_violada
from mesa7.core.erros import Conflito
from mesa7.modulos.usuarios.models import Usuario


class EmailEmUso(Conflito):
    codigo = "email_em_uso"


class RepositorioUsuarios:
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def adicionar(self, usuario: Usuario) -> Usuario:
        try:
            async with self._sessao.begin_nested():
                self._sessao.add(usuario)
        except IntegrityError as erro:
            if constraint_violada(erro) == "uq_usuarios_email":
                raise EmailEmUso("Este e-mail já está cadastrado.") from erro
            raise
        return usuario

    async def buscar_por_email(self, email: str) -> Usuario | None:
        # Busca global (sem tenant): o e-mail é único na plataforma e o login não sabe o tenant.
        return await self._sessao.scalar(select(Usuario).where(Usuario.email == email))

    async def buscar_no_tenant(self, tenant_id: UUID, usuario_id: UUID) -> Usuario | None:
        consulta = select(Usuario).where(Usuario.tenant_id == tenant_id, Usuario.id == usuario_id)
        return await self._sessao.scalar(consulta)
