"""Acesso ao banco para o catálogo. Toda consulta filtra pelo tenant (o RLS é a 2ª camada)."""

from collections.abc import Callable, Mapping, Sequence
from uuid import UUID

from sqlalchemy import and_, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.db import constraint_violada
from mesa7.core.erros import ErroDeDominio
from mesa7.core.tenancy import tenant_da_sessao
from mesa7.modulos.catalogo.models import (
    Categoria,
    GrupoAdicionais,
    Item,
    ItemGrupo,
    OpcaoAdicional,
)
from mesa7.modulos.catalogo.regras import (
    CategoriaComItens,
    GrupoLigadoAItens,
    NomeDeCategoriaEmUso,
    NomeDeGrupoEmUso,
    NomeDeOpcaoEmUso,
)

# Restrição do banco -> erro de domínio. Mensagens sem citar o nome digitado: "LANCHES" bate
# com a "Lanches" que já existe, e repetir o texto do usuário só confundiria.
Traducoes = Mapping[str, Callable[[], ErroDeDominio]]

_CATEGORIA_EM_USO: Traducoes = {
    "uq_categorias_tenant_id_nome_minusculo": lambda: NomeDeCategoriaEmUso(
        "Já existe uma categoria com esse nome no cardápio."
    )
}
_CATEGORIA_COM_ITENS: Traducoes = {
    "fk_itens_tenant_id_categorias": lambda: CategoriaComItens(
        "Esta categoria ainda tem itens. Mova ou remova os itens antes."
    )
}
_GRUPO_EM_USO: Traducoes = {
    "uq_grupos_adicionais_tenant_id_nome_minusculo": lambda: NomeDeGrupoEmUso(
        "Já existe um grupo com esse nome."
    )
}
_GRUPO_LIGADO: Traducoes = {
    "fk_itens_grupos_tenant_id_grupos_adicionais": lambda: GrupoLigadoAItens(
        "Este grupo ainda é usado por itens do cardápio. Tire o grupo dos itens antes."
    )
}
_OPCAO_EM_USO: Traducoes = {
    "uq_opcoes_adicionais_grupo_nome_minusculo": lambda: NomeDeOpcaoEmUso(
        "Já existe uma opção com esse nome neste grupo."
    )
}


class _RepositorioDoTenant:
    def __init__(self, sessao: AsyncSession, tenant_id: UUID) -> None:
        # Se a sessão estiver escopada a outro restaurante, o RLS esconderia as linhas e o
        # erro viraria um "não encontrado" confuso. Melhor falhar alto: é bug de programação.
        if tenant_da_sessao(sessao) != tenant_id:
            raise RuntimeError("A sessão do banco está escopada a outro tenant.")
        self._sessao = sessao
        self._tenant_id = tenant_id

    async def _gravar(
        self,
        *,
        traducoes: Traducoes,
        novo: object | None = None,
        apagar: object | None = None,
    ) -> None:
        """Grava agora, num savepoint, para traduzir restrição violada em erro de domínio.

        O add()/delete() precisa ficar DENTRO do savepoint: se o comando falhar, o SQLAlchemy
        descarta a mudança junto com o savepoint e a sessão continua utilizável (testes provam).
        """
        try:
            async with self._sessao.begin_nested():
                if novo is not None:
                    self._sessao.add(novo)
                if apagar is not None:
                    await self._sessao.delete(apagar)
                await self._sessao.flush()
        except IntegrityError as erro:
            traducao = traducoes.get(constraint_violada(erro) or "")
            if traducao is not None:
                raise traducao() from erro
            raise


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
        await self._gravar(novo=categoria, traducoes=_CATEGORIA_EM_USO)
        return categoria

    async def salvar(self, categoria: Categoria) -> None:
        await self._gravar(traducoes=_CATEGORIA_EM_USO)

    async def remover(self, categoria: Categoria) -> None:
        # Quem barra categoria com itens é a chave do banco (RESTRICT): sem corrida entre
        # "conferir se está vazia" e "apagar".
        await self._gravar(apagar=categoria, traducoes=_CATEGORIA_COM_ITENS)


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
        # As ligações com grupos vão junto (CASCADE no banco).
        await self._sessao.delete(item)
        await self._sessao.flush()

    async def grupos(self, item_id: UUID) -> list[GrupoAdicionais]:
        consulta = (
            select(GrupoAdicionais)
            .join(
                ItemGrupo,
                and_(
                    ItemGrupo.tenant_id == GrupoAdicionais.tenant_id,
                    ItemGrupo.grupo_id == GrupoAdicionais.id,
                ),
            )
            .where(ItemGrupo.tenant_id == self._tenant_id, ItemGrupo.item_id == item_id)
            .order_by(ItemGrupo.posicao)
        )
        return list(await self._sessao.scalars(consulta))

    async def substituir_grupos(self, item_id: UUID, grupo_ids: Sequence[UUID]) -> None:
        await self._sessao.execute(
            delete(ItemGrupo).where(
                ItemGrupo.tenant_id == self._tenant_id, ItemGrupo.item_id == item_id
            )
        )
        self._sessao.add_all(
            ItemGrupo(tenant_id=self._tenant_id, item_id=item_id, grupo_id=grupo_id, posicao=i)
            for i, grupo_id in enumerate(grupo_ids)
        )
        await self._sessao.flush()


class RepositorioGrupos(_RepositorioDoTenant):
    async def listar(self) -> list[GrupoAdicionais]:
        consulta = (
            select(GrupoAdicionais)
            .where(GrupoAdicionais.tenant_id == self._tenant_id)
            .order_by(func.lower(GrupoAdicionais.nome), GrupoAdicionais.id)
        )
        return list(await self._sessao.scalars(consulta))

    async def contar(self) -> int:
        consulta = select(func.count()).where(GrupoAdicionais.tenant_id == self._tenant_id)
        return await self._sessao.scalar(consulta) or 0

    async def buscar(self, grupo_id: UUID) -> GrupoAdicionais | None:
        consulta = select(GrupoAdicionais).where(
            GrupoAdicionais.tenant_id == self._tenant_id, GrupoAdicionais.id == grupo_id
        )
        return await self._sessao.scalar(consulta)

    async def ids_existentes(self, grupo_ids: Sequence[UUID]) -> set[UUID]:
        consulta = select(GrupoAdicionais.id).where(
            GrupoAdicionais.tenant_id == self._tenant_id, GrupoAdicionais.id.in_(grupo_ids)
        )
        return set(await self._sessao.scalars(consulta))

    async def adicionar(self, grupo: GrupoAdicionais) -> GrupoAdicionais:
        grupo.tenant_id = self._tenant_id
        await self._gravar(novo=grupo, traducoes=_GRUPO_EM_USO)
        return grupo

    async def salvar(self, grupo: GrupoAdicionais) -> None:
        await self._gravar(traducoes=_GRUPO_EM_USO)

    async def remover(self, grupo: GrupoAdicionais) -> None:
        # As opções vão junto (CASCADE); grupo ainda usado por item é barrado (RESTRICT).
        await self._gravar(apagar=grupo, traducoes=_GRUPO_LIGADO)


class RepositorioOpcoes(_RepositorioDoTenant):
    async def listar(self, grupo_id: UUID | None = None) -> list[OpcaoAdicional]:
        consulta = (
            select(OpcaoAdicional)
            .where(OpcaoAdicional.tenant_id == self._tenant_id)
            .order_by(OpcaoAdicional.posicao, OpcaoAdicional.criado_em, OpcaoAdicional.id)
        )
        if grupo_id is not None:
            consulta = consulta.where(OpcaoAdicional.grupo_id == grupo_id)
        return list(await self._sessao.scalars(consulta))

    async def contar(self, grupo_id: UUID) -> int:
        consulta = select(func.count()).where(
            OpcaoAdicional.tenant_id == self._tenant_id, OpcaoAdicional.grupo_id == grupo_id
        )
        return await self._sessao.scalar(consulta) or 0

    async def proxima_posicao(self, grupo_id: UUID) -> int:
        consulta = select(func.max(OpcaoAdicional.posicao)).where(
            OpcaoAdicional.tenant_id == self._tenant_id, OpcaoAdicional.grupo_id == grupo_id
        )
        ultima = await self._sessao.scalar(consulta)
        return 0 if ultima is None else ultima + 1

    async def buscar(self, opcao_id: UUID) -> OpcaoAdicional | None:
        consulta = select(OpcaoAdicional).where(
            OpcaoAdicional.tenant_id == self._tenant_id, OpcaoAdicional.id == opcao_id
        )
        return await self._sessao.scalar(consulta)

    async def adicionar(self, opcao: OpcaoAdicional) -> OpcaoAdicional:
        opcao.tenant_id = self._tenant_id
        await self._gravar(novo=opcao, traducoes=_OPCAO_EM_USO)
        return opcao

    async def salvar(self, opcao: OpcaoAdicional) -> None:
        await self._gravar(traducoes=_OPCAO_EM_USO)

    async def remover(self, opcao: OpcaoAdicional) -> None:
        await self._sessao.delete(opcao)
        await self._sessao.flush()
