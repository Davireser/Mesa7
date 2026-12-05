"""Casos de uso de autenticação: cadastro, login e sessões.

Sem commit aqui (ADR 0001): a rota confirma a transação.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

import anyio
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from mesa7.core.erros import NaoAutenticado
from mesa7.core.seguranca import (
    HASH_FICTICIO,
    gerar_hash_senha,
    gerar_token_de_sessao,
    hash_do_token,
    precisa_novo_hash,
    verificar_senha,
)
from mesa7.core.tenancy import definir_tenant
from mesa7.modulos.autenticacao.models import Sessao
from mesa7.modulos.restaurantes.models import Restaurante
from mesa7.modulos.restaurantes.regras import normalizar_nome
from mesa7.modulos.restaurantes.servico import criar_restaurante
from mesa7.modulos.usuarios.models import Usuario
from mesa7.modulos.usuarios.regras import (
    SENHA_TAMANHO_MAXIMO,
    EmailInvalido,
    Papel,
    normalizar_email,
    normalizar_nome_pessoa,
    validar_senha,
)
from mesa7.modulos.usuarios.repositorio import EmailEmUso, RepositorioUsuarios

__all__ = [
    "CredenciaisInvalidas",
    "DadosDeCadastro",
    "EmailEmUso",
    "UsuarioAutenticado",
    "abrir_sessao",
    "autenticar",
    "cadastrar",
    "encerrar_sessao",
    "usuario_da_sessao",
]

_MENSAGEM_CREDENCIAIS = "E-mail ou senha incorretos."


class CredenciaisInvalidas(NaoAutenticado):
    codigo = "credenciais_invalidas"


@dataclass(frozen=True, slots=True)
class DadosDeCadastro:
    restaurante_nome: str
    nome: str
    email: str
    senha: str
    slug: str | None = None


@dataclass(frozen=True, slots=True)
class UsuarioAutenticado:
    usuario: Usuario
    restaurante: Restaurante


# argon2 é lento de propósito (~50 ms de CPU): roda numa thread para não travar o event loop.
async def _gerar_hash(senha: str) -> str:
    return await anyio.to_thread.run_sync(gerar_hash_senha, senha)


async def _verificar(senha: str, hash_: str) -> bool:
    return await anyio.to_thread.run_sync(verificar_senha, senha, hash_)


async def cadastrar(sessao: AsyncSession, dados: DadosDeCadastro) -> tuple[Usuario, Restaurante]:
    """Cria restaurante + usuário dono. Tudo ou nada."""
    # Valida tudo antes de gravar qualquer coisa.
    nome_restaurante = normalizar_nome(dados.restaurante_nome)
    nome = normalizar_nome_pessoa(dados.nome)
    email = normalizar_email(dados.email)
    validar_senha(dados.senha)
    senha_hash = await _gerar_hash(dados.senha)

    # Savepoint: se o e-mail já existir (inclusive por corrida), o restaurante é desfeito junto.
    async with sessao.begin_nested():
        restaurante = await criar_restaurante(sessao, nome=nome_restaurante, slug=dados.slug)
        # Daqui em diante a transação pertence ao restaurante novo (o RLS exige para inserir).
        await definir_tenant(sessao, restaurante.id)
        usuario = await RepositorioUsuarios(sessao).adicionar(
            Usuario(
                tenant_id=restaurante.id,
                nome=nome,
                email=email,
                senha_hash=senha_hash,
                papel=Papel.DONO,
            )
        )
    return usuario, restaurante


async def autenticar(sessao: AsyncSession, *, email: str, senha: str) -> Usuario:
    """Confere e-mail e senha. Toda falha tem a mesma mensagem e custo parecido de tempo,
    para não revelar quais e-mails estão cadastrados."""
    if len(senha) > SENHA_TAMANHO_MAXIMO:
        raise CredenciaisInvalidas(_MENSAGEM_CREDENCIAIS)
    try:
        email = normalizar_email(email)
    except EmailInvalido:
        await _verificar(senha, HASH_FICTICIO)
        raise CredenciaisInvalidas(_MENSAGEM_CREDENCIAIS) from None

    identificado = await _identificar(
        sessao, "SELECT * FROM mesa7_identificar_por_email(:email)", email=email
    )
    if identificado is None:
        await _verificar(senha, HASH_FICTICIO)
        raise CredenciaisInvalidas(_MENSAGEM_CREDENCIAIS)

    usuario_id, tenant_id = identificado
    await definir_tenant(sessao, tenant_id)
    consulta = (
        select(Usuario, Restaurante.ativo)
        .join(Restaurante, Restaurante.id == Usuario.tenant_id)
        .where(Usuario.id == usuario_id)
    )
    usuario, restaurante_ativo = (await sessao.execute(consulta)).one()
    if not await _verificar(senha, usuario.senha_hash):
        raise CredenciaisInvalidas(_MENSAGEM_CREDENCIAIS)
    if not (usuario.ativo and restaurante_ativo):
        raise CredenciaisInvalidas(_MENSAGEM_CREDENCIAIS)

    if precisa_novo_hash(usuario.senha_hash):
        usuario.senha_hash = await _gerar_hash(senha)
    return usuario


async def abrir_sessao(
    sessao: AsyncSession, usuario: Usuario, *, agora: datetime, duracao: timedelta
) -> str:
    """Cria a sessão e devolve o token (que só existe no cookie; o banco guarda o hash)."""
    token = gerar_token_de_sessao()
    sessao.add(
        Sessao(token_hash=hash_do_token(token), usuario_id=usuario.id, expira_em=agora + duracao)
    )
    await sessao.flush()
    return token


async def usuario_da_sessao(
    sessao: AsyncSession, token: str, *, agora: datetime
) -> UsuarioAutenticado | None:
    if not token:
        return None
    identificado = await _identificar(
        sessao,
        "SELECT * FROM mesa7_identificar_sessao(:token_hash, :agora)",
        token_hash=hash_do_token(token),
        agora=agora,
    )
    if identificado is None:
        return None

    usuario_id, tenant_id = identificado
    # A partir daqui, toda consulta desta requisição fica restrita ao restaurante do usuário.
    await definir_tenant(sessao, tenant_id)
    consulta = (
        select(Usuario, Restaurante)
        .join(Restaurante, Restaurante.id == Usuario.tenant_id)
        .where(Usuario.id == usuario_id, Usuario.ativo, Restaurante.ativo)
    )
    linha = (await sessao.execute(consulta)).first()
    if linha is None:
        return None
    usuario, restaurante = linha
    return UsuarioAutenticado(usuario=usuario, restaurante=restaurante)


async def _identificar(
    sessao: AsyncSession, sql: str, **parametros: object
) -> tuple[UUID, UUID] | None:
    """Chama uma função SECURITY DEFINER que acha (usuario_id, tenant_id) antes do RLS.

    Só login e sessão usam isto: é o único ponto em que o tenant ainda não é conhecido.
    """
    linha = (await sessao.execute(text(sql), parametros)).first()
    if linha is None:
        return None
    usuario_id, tenant_id = linha
    return usuario_id, tenant_id


async def encerrar_sessao(sessao: AsyncSession, token: str) -> None:
    await sessao.execute(delete(Sessao).where(Sessao.token_hash == hash_do_token(token)))
