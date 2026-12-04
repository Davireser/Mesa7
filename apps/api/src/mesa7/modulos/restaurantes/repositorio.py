"""Acesso ao banco para restaurantes.

`restaurantes` é a própria tabela de tenants, por isso as consultas daqui não filtram por
tenant_id. Os repositórios dos outros módulos sempre filtram.
"""

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import constraint_violada
from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.restaurantes.regras import SlugIndisponivel


class RepositorioRestaurantes:
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def adicionar(self, restaurante: Restaurante) -> Restaurante:
        try:
            # Savepoint: se o INSERT falhar, só ele é desfeito e a transação segue utilizável.
            async with self._sessao.begin_nested():
                self._sessao.add(restaurante)
        except IntegrityError as erro:
            # O UNIQUE do banco é a garantia final contra dois cadastros simultâneos.
            if constraint_violada(erro) == "uq_restaurantes_slug":
                raise SlugIndisponivel(f"O endereço '{restaurante.slug}' já está em uso.") from erro
            raise
        return restaurante

    async def buscar_ativo_por_slug(self, slug: str) -> Restaurante | None:
        consulta = select(Restaurante).where(Restaurante.slug == slug, Restaurante.ativo)
        return await self._sessao.scalar(consulta)

    async def slugs_da_familia(self, base: str) -> set[str]:
        """Slugs iguais a `base` ou começando com `base-`. Inclui inativos: continuam ocupados."""
        consulta = select(Restaurante.slug).where(
            or_(Restaurante.slug == base, Restaurante.slug.startswith(f"{base}-", autoescape=True))
        )
        return set(await self._sessao.scalars(consulta))
