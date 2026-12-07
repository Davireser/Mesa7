from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.tenancy import definir_tenant
from tests.modulos.catalogo.ajudantes import criar_restaurante


@pytest.fixture
async def loja(sessao: AsyncSession) -> UUID:
    """Um restaurante com a sessão já escopada a ele."""
    tenant = await criar_restaurante(sessao, "a")
    await definir_tenant(sessao, tenant)
    return tenant
