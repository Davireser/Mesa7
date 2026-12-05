from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def test_sessao_consulta_o_banco_de_teste(sessao: AsyncSession) -> None:
    banco = await sessao.scalar(text("SELECT current_database()"))

    assert banco == "mesa7_test"


async def test_dados_de_um_teste_nao_vazam_para_o_proximo(sessao: AsyncSession) -> None:
    # Se o rollback por teste não funcionar, o próximo teste veria a tabela.
    # TEMP: o papel da aplicação não pode criar tabelas no schema público (e não deve).
    await sessao.execute(text("CREATE TEMP TABLE _vazamento (id int)"))
    await sessao.commit()

    existe = await sessao.scalar(text("SELECT to_regclass('_vazamento') IS NOT NULL"))

    assert existe is True


async def test_tabela_do_teste_anterior_nao_existe(sessao: AsyncSession) -> None:
    existe = await sessao.scalar(text("SELECT to_regclass('_vazamento') IS NOT NULL"))

    assert existe is False
