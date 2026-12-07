"""Isolamento entre restaurantes garantido pelo banco (Row Level Security).

As consultas daqui NÃO filtram por tenant de propósito: simulam um repositório que esqueceu
o filtro. Quem tem que barrar é o Postgres.
"""

from uuid import UUID

import pytest
from sqlalchemy import delete, func, insert, select, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from mesa7.core.db import criar_fabrica_sessoes
from mesa7.core.tenancy import definir_tenant
from mesa7.modulos.autenticacao.servico import DadosDeCadastro, cadastrar
from mesa7.modulos.catalogo.models import (
    Categoria,
    GrupoAdicionais,
    Item,
    ItemGrupo,
    OpcaoAdicional,
)
from mesa7.modulos.usuarios.models import Usuario


async def _dois_restaurantes(sessao: AsyncSession) -> tuple[Usuario, Usuario]:
    dono_a, _ = await cadastrar(
        sessao,
        DadosDeCadastro(
            restaurante_nome="Loja A", nome="Dono A", email="a@loja-a.com.br", senha="senha-a-123"
        ),
    )
    dono_b, _ = await cadastrar(
        sessao,
        DadosDeCadastro(
            restaurante_nome="Loja B", nome="Dono B", email="b@loja-b.com.br", senha="senha-b-123"
        ),
    )
    return dono_a, dono_b


async def _usuarios_visiveis(sessao: AsyncSession) -> set[UUID]:
    return set(await sessao.scalars(select(Usuario.id)))


# ---------- garantias sobre o próprio banco ----------


async def test_papel_da_aplicacao_nao_ignora_rls(sessao: AsyncSession) -> None:
    linha = (
        await sessao.execute(
            text(
                "SELECT r.rolsuper, r.rolbypassrls, t.tableowner = current_user AS dono "
                "FROM pg_roles r, pg_tables t "
                "WHERE r.rolname = current_user AND t.tablename = 'usuarios'"
            )
        )
    ).one()

    assert linha.rolsuper is False, "superusuário ignora RLS"
    assert linha.rolbypassrls is False, "BYPASSRLS ignora RLS"
    assert linha.dono is False, "o dono da tabela ignora RLS (sem FORCE)"


async def test_toda_tabela_com_tenant_tem_rls_e_politica(sessao: AsyncSession) -> None:
    """Rede de segurança: tabela nova com tenant_id e sem RLS quebra a CI."""
    sem_protecao = await sessao.scalars(
        text("""
            SELECT c.table_name
            FROM information_schema.columns c
            JOIN pg_class pc ON pc.relname = c.table_name
            JOIN pg_namespace n ON n.oid = pc.relnamespace AND n.nspname = c.table_schema
            WHERE c.table_schema = 'public' AND c.column_name = 'tenant_id'
              AND (NOT pc.relrowsecurity
                   OR NOT EXISTS (SELECT 1 FROM pg_policies p
                                  WHERE p.schemaname = 'public' AND p.tablename = c.table_name))
            ORDER BY 1
        """)
    )

    assert list(sem_protecao) == []


# ---------- leitura ----------


async def test_sem_tenant_definido_nao_ve_nada(sessao: AsyncSession) -> None:
    await _dois_restaurantes(sessao)

    await definir_tenant(sessao, None)

    assert await sessao.scalar(select(func.count()).select_from(Usuario)) == 0


async def test_cada_restaurante_ve_so_os_proprios_usuarios(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)

    await definir_tenant(sessao, dono_a.tenant_id)
    assert await _usuarios_visiveis(sessao) == {dono_a.id}

    await definir_tenant(sessao, dono_b.tenant_id)
    assert await _usuarios_visiveis(sessao) == {dono_b.id}


# ---------- escrita ----------


async def test_nao_altera_usuario_de_outro_restaurante(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    await definir_tenant(sessao, dono_a.tenant_id)

    resultado = await sessao.execute(
        update(Usuario).where(Usuario.id == dono_b.id).values(nome="Invadido")
    )

    assert resultado.rowcount == 0  # type: ignore[attr-defined]
    await definir_tenant(sessao, dono_b.tenant_id)
    assert await sessao.scalar(select(Usuario.nome).where(Usuario.id == dono_b.id)) == "Dono B"


async def test_nao_apaga_usuario_de_outro_restaurante(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    await definir_tenant(sessao, dono_a.tenant_id)

    resultado = await sessao.execute(delete(Usuario).where(Usuario.id == dono_b.id))

    assert resultado.rowcount == 0  # type: ignore[attr-defined]


async def test_nao_insere_dado_em_outro_restaurante(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    await definir_tenant(sessao, dono_a.tenant_id)

    with pytest.raises(DBAPIError, match="row-level security"):
        async with sessao.begin_nested():
            await sessao.execute(
                insert(Usuario).values(
                    tenant_id=dono_b.tenant_id,
                    nome="Intruso",
                    email="intruso@loja-a.com.br",
                    senha_hash="x",
                    papel="dono",
                )
            )


# ---------- o tenant acompanha a sessão entre transações ----------


async def test_tenant_continua_valendo_depois_de_um_commit_real(engine: AsyncEngine) -> None:
    """Sem o gancho de transação, o set_config local se perderia no commit."""
    tenant = UUID("11111111-1111-1111-1111-111111111111")
    async with criar_fabrica_sessoes(engine)() as sessao:
        await definir_tenant(sessao, tenant)
        await sessao.execute(text("SELECT 1"))
        await sessao.commit()  # commit de verdade: nova transação depois daqui

        valor = await sessao.scalar(text("SELECT current_setting('app.tenant_id', true)"))

    assert valor == str(tenant)


async def test_tenant_nao_vaza_para_a_proxima_sessao_do_pool(engine: AsyncEngine) -> None:
    fabrica = criar_fabrica_sessoes(engine)
    async with fabrica() as primeira:
        await definir_tenant(primeira, UUID("22222222-2222-2222-2222-222222222222"))
        await primeira.execute(text("SELECT 1"))
        await primeira.commit()

    async with fabrica() as segunda:
        valor = await segunda.scalar(text("SELECT current_setting('app.tenant_id', true)"))

    assert not valor


# ---------- catálogo ----------


async def _categorias_nos_dois(sessao: AsyncSession) -> tuple[Usuario, Usuario]:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    for dono, nome in ((dono_a, "Lanches da A"), (dono_b, "Lanches da B")):
        await definir_tenant(sessao, dono.tenant_id)
        await sessao.execute(
            insert(Categoria).values(tenant_id=dono.tenant_id, nome=nome, posicao=0)
        )
    return dono_a, dono_b


async def test_cada_restaurante_ve_so_as_proprias_categorias(sessao: AsyncSession) -> None:
    dono_a, _ = await _categorias_nos_dois(sessao)
    await definir_tenant(sessao, dono_a.tenant_id)

    assert list(await sessao.scalars(select(Categoria.nome))) == ["Lanches da A"]


async def test_nao_altera_nem_apaga_categoria_de_outro_restaurante(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _categorias_nos_dois(sessao)
    await definir_tenant(sessao, dono_a.tenant_id)

    alterou = await sessao.execute(update(Categoria).values(nome="Invadido"))
    apagou = await sessao.execute(delete(Categoria).where(Categoria.tenant_id == dono_b.tenant_id))

    assert alterou.rowcount == 1  # type: ignore[attr-defined]  # só a própria
    assert apagou.rowcount == 0  # type: ignore[attr-defined]
    await definir_tenant(sessao, dono_b.tenant_id)
    assert list(await sessao.scalars(select(Categoria.nome))) == ["Lanches da B"]


async def test_nao_cria_categoria_em_outro_restaurante(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    await definir_tenant(sessao, dono_a.tenant_id)

    with pytest.raises(DBAPIError, match="row-level security"):
        async with sessao.begin_nested():
            await sessao.execute(
                insert(Categoria).values(tenant_id=dono_b.tenant_id, nome="Intrusa", posicao=0)
            )


async def test_item_nao_aponta_para_categoria_de_outro_restaurante(sessao: AsyncSession) -> None:
    """Chaves estrangeiras ignoram o RLS: quem barra aqui é a chave composta (tenant, categoria)."""
    dono_a, dono_b = await _dois_restaurantes(sessao)
    await definir_tenant(sessao, dono_b.tenant_id)
    categoria_b = await sessao.scalar(
        insert(Categoria)
        .values(tenant_id=dono_b.tenant_id, nome="Lanches da B", posicao=0)
        .returning(Categoria.id)
    )
    await definir_tenant(sessao, dono_a.tenant_id)

    with pytest.raises(IntegrityError, match="fk_itens_tenant_id_categorias"):
        async with sessao.begin_nested():
            await sessao.execute(
                insert(Item).values(
                    tenant_id=dono_a.tenant_id,  # o RLS deixa: o item é mesmo da A
                    categoria_id=categoria_b,
                    nome="Intruso",
                    preco_centavos=100,
                    posicao=0,
                )
            )


async def test_cada_restaurante_ve_so_os_proprios_itens(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    for dono in (dono_a, dono_b):
        await definir_tenant(sessao, dono.tenant_id)
        categoria = await sessao.scalar(
            insert(Categoria)
            .values(tenant_id=dono.tenant_id, nome="Lanches", posicao=0)
            .returning(Categoria.id)
        )
        await sessao.execute(
            insert(Item).values(
                tenant_id=dono.tenant_id,
                categoria_id=categoria,
                nome=f"Item de {dono.nome}",
                preco_centavos=100,
                posicao=0,
            )
        )

    await definir_tenant(sessao, dono_a.tenant_id)
    assert list(await sessao.scalars(select(Item.nome))) == ["Item de Dono A"]


async def test_adicionais_nao_apontam_para_grupo_de_outro_restaurante(
    sessao: AsyncSession,
) -> None:
    """Opção e ligação item<->grupo usam chave composta: grupo alheio é barrado no banco."""
    dono_a, dono_b = await _dois_restaurantes(sessao)
    await definir_tenant(sessao, dono_b.tenant_id)
    grupo_b = await sessao.scalar(
        insert(GrupoAdicionais)
        .values(tenant_id=dono_b.tenant_id, nome="Adicionais da B", minimo=0, maximo=3)
        .returning(GrupoAdicionais.id)
    )
    await definir_tenant(sessao, dono_a.tenant_id)
    categoria_a = await sessao.scalar(
        insert(Categoria)
        .values(tenant_id=dono_a.tenant_id, nome="Lanches", posicao=0)
        .returning(Categoria.id)
    )
    item_a = await sessao.scalar(
        insert(Item)
        .values(
            tenant_id=dono_a.tenant_id,
            categoria_id=categoria_a,
            nome="X-Burger",
            preco_centavos=100,
            posicao=0,
        )
        .returning(Item.id)
    )

    with pytest.raises(IntegrityError, match="fk_opcoes_adicionais_tenant_id_grupos_adicionais"):
        async with sessao.begin_nested():
            await sessao.execute(
                insert(OpcaoAdicional).values(
                    tenant_id=dono_a.tenant_id,
                    grupo_id=grupo_b,
                    nome="Intrusa",
                    preco_centavos=0,
                    posicao=0,
                )
            )
    with pytest.raises(IntegrityError, match="fk_itens_grupos_tenant_id_grupos_adicionais"):
        async with sessao.begin_nested():
            await sessao.execute(
                insert(ItemGrupo).values(
                    tenant_id=dono_a.tenant_id, item_id=item_a, grupo_id=grupo_b, posicao=0
                )
            )


async def test_cada_restaurante_ve_so_os_proprios_grupos(sessao: AsyncSession) -> None:
    dono_a, dono_b = await _dois_restaurantes(sessao)
    for dono in (dono_a, dono_b):
        await definir_tenant(sessao, dono.tenant_id)
        grupo = await sessao.scalar(
            insert(GrupoAdicionais)
            .values(tenant_id=dono.tenant_id, nome=f"Grupo de {dono.nome}", minimo=0, maximo=1)
            .returning(GrupoAdicionais.id)
        )
        await sessao.execute(
            insert(OpcaoAdicional).values(
                tenant_id=dono.tenant_id,
                grupo_id=grupo,
                nome=f"Opção de {dono.nome}",
                preco_centavos=0,
                posicao=0,
            )
        )

    await definir_tenant(sessao, dono_a.tenant_id)
    assert list(await sessao.scalars(select(GrupoAdicionais.nome))) == ["Grupo de Dono A"]
    assert list(await sessao.scalars(select(OpcaoAdicional.nome))) == ["Opção de Dono A"]
