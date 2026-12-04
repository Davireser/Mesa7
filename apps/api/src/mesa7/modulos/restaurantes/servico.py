"""Casos de uso de restaurantes.

Os serviços não fazem commit: quem chama controla a transação. Assim o cadastro
(restaurante + dono, Parte 4) é salvo por inteiro ou não é salvo.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.restaurantes.regras import (
    gerar_slug,
    normalizar_nome,
    proximo_slug_disponivel,
    validar_slug,
)
from mesa7.modulos.restaurantes.repositorio import RepositorioRestaurantes


async def criar_restaurante(
    sessao: AsyncSession, *, nome: str, slug: str | None = None
) -> Restaurante:
    """Cria o restaurante. Sem `slug`, gera um a partir do nome e resolve colisões com -2, -3...

    Com `slug` escolhido pelo dono, valida e, se estiver ocupado, levanta SlugIndisponivel
    (não troca o endereço escolhido sem avisar).
    """
    nome = normalizar_nome(nome)
    repositorio = RepositorioRestaurantes(sessao)

    if slug is None:
        base = gerar_slug(nome)
        slug = proximo_slug_disponivel(base, await repositorio.slugs_da_familia(base))
    else:
        validar_slug(slug)

    return await repositorio.adicionar(Restaurante(nome=nome, slug=slug))
