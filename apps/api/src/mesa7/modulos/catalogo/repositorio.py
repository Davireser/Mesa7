"""Acesso ao banco para o catálogo. Toda consulta filtra pelo tenant (o RLS é a 2ª camada)."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import constraint_violada
from mesa7.core.tenancy import tenant_da_sessao
from mesa7.modulos.catalogo.models import Categoria
from mesa7.modulos.catalogo.regras import NomeDeCategoriaEmUso

_NOME_UNICO = "uq_categorias_tenant_id_nome_minusculo"


class RepositorioCategorias:
    def __init__(self, sessao: AsyncSession, tenant_id: UUID) -> None:
        # Se a sessão estiver escopada a outro restaurante, o RLS esconderia as linhas e o
        # erro viraria um "não encontrado" confuso. Melhor falhar alto: é bug de programação.
        if tenant_da_sessao(sessao) != tenant_id:
            raise RuntimeError("A sessão do banco está escopada a outro tenant.")
        self._sessao = sessao
        self._tenant_id = tenant_id

    async def listar(self) -> list[Categoria]:
        consulta = (
            select(Categoria)
            .where(Categoria.tenant_id == self._tenant_id)
            .order_by(Categoria.posicao, Categoria.criado_em, Categoria.id)
        )
        return list(await self._sessao.scalars(consulta))

    async def contar(self) -> int:
        consulta = select(func.count()).where(Categoria.tenant_id == self._tenant_id)
        return await self._sessao.scalar(consulta) or 0

    async def proxima_posicao(self) -> int:
        consulta = select(func.max(Categoria.posicao)).where(Categoria.tenant_id == self._tenant_id)
        ultima = await self._sessao.scalar(consulta)
        return 0 if ultima is None else ultima + 1

    async def buscar(self, categoria_id: UUID) -> Categoria | None:
        consulta = select(Categoria).where(
            Categoria.tenant_id == self._tenant_id, Categoria.id == categoria_id
        )
        return await self._sessao.scalar(consulta)

    async def adicionar(self, categoria: Categoria) -> Categoria:
        categoria.tenant_id = self._tenant_id
        await self._gravar(categoria, nova=True)
        return categoria

    async def salvar(self, categoria: Categoria) -> None:
        await self._gravar(categoria, nova=False)

    async def _gravar(self, categoria: Categoria, *, nova: bool) -> None:
        """Grava agora, num savepoint, para traduzir nome repetido em erro de domínio.

        O add() precisa ficar DENTRO do savepoint: se o INSERT falhar, o SQLAlchemy descarta o
        objeto junto com o savepoint e a sessão continua utilizável (o teste prova).
        """
        try:
            async with self._sessao.begin_nested():
                if nova:
                    self._sessao.add(categoria)
                await self._sessao.flush()
        except IntegrityError as erro:
            if constraint_violada(erro) == _NOME_UNICO:
                # Sem citar o nome digitado: "LANCHES" bate com a "Lanches" que já existe.
                raise NomeDeCategoriaEmUso(
                    "Já existe uma categoria com esse nome no cardápio."
                ) from erro
            raise

    async def remover(self, categoria: Categoria) -> None:
        await self._sessao.delete(categoria)
        await self._sessao.flush()
