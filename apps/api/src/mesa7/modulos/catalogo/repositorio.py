"""Acesso ao banco para o catálogo. Toda consulta filtra pelo tenant (o RLS é a 2ª camada)."""

from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import constraint_violada
from mesa7.core.tenancy import tenant_da_sessao
from mesa7.modulos.catalogo.models import Categoria, Item
from mesa7.modulos.catalogo.regras import CategoriaComItens, NomeDeCategoriaEmUso

_NOME_UNICO = "uq_categorias_tenant_id_nome_minusculo"
_ITEM_NA_CATEGORIA = "fk_itens_tenant_id_categorias"


class _RepositorioDoTenant:
    def __init__(self, sessao: AsyncSession, tenant_id: UUID) -> None:
        # Se a sessão estiver escopada a outro restaurante, o RLS esconderia as linhas e o
        # erro viraria um "não encontrado" confuso. Melhor falhar alto: é bug de programação.
        if tenant_da_sessao(sessao) != tenant_id:
            raise RuntimeError("A sessão do banco está escopada a outro tenant.")
        self._sessao = sessao
        self._tenant_id = tenant_id


class RepositorioCategorias(_RepositorioDoTenant):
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
        # Quem barra categoria com itens é a chave do banco (RESTRICT): sem corrida entre
        # "conferir se está vazia" e "apagar".
        try:
            async with self._sessao.begin_nested():
                await self._sessao.delete(categoria)
                await self._sessao.flush()
        except IntegrityError as erro:
            if constraint_violada(erro) == _ITEM_NA_CATEGORIA:
                raise CategoriaComItens(
                    "Esta categoria ainda tem itens. Mova ou remova os itens antes."
                ) from erro
            raise


class RepositorioItens(_RepositorioDoTenant):
    async def listar(self, categoria_id: UUID | None = None) -> list[Item]:
        """Itens na ordem do cardápio: pela posição da categoria e depois pela do item."""
        consulta = (
            select(Item)
            .join(
                Categoria,
                and_(Categoria.tenant_id == Item.tenant_id, Categoria.id == Item.categoria_id),
            )
            .where(Item.tenant_id == self._tenant_id)
            .order_by(
                Categoria.posicao,
                Categoria.criado_em,
                Categoria.id,
                Item.posicao,
                Item.criado_em,
                Item.id,
            )
        )
        if categoria_id is not None:
            consulta = consulta.where(Item.categoria_id == categoria_id)
        return list(await self._sessao.scalars(consulta))

    async def contar(self) -> int:
        consulta = select(func.count()).where(Item.tenant_id == self._tenant_id)
        return await self._sessao.scalar(consulta) or 0

    async def proxima_posicao(self, categoria_id: UUID) -> int:
        consulta = select(func.max(Item.posicao)).where(
            Item.tenant_id == self._tenant_id, Item.categoria_id == categoria_id
        )
        ultima = await self._sessao.scalar(consulta)
        return 0 if ultima is None else ultima + 1

    async def buscar(self, item_id: UUID) -> Item | None:
        consulta = select(Item).where(Item.tenant_id == self._tenant_id, Item.id == item_id)
        return await self._sessao.scalar(consulta)

    async def adicionar(self, item: Item) -> Item:
        item.tenant_id = self._tenant_id
        self._sessao.add(item)
        await self._sessao.flush()
        return item

    async def remover(self, item: Item) -> None:
        await self._sessao.delete(item)
        await self._sessao.flush()
