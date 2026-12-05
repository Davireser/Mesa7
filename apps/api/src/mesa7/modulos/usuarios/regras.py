"""Regras puras de usuários: e-mail, senha, nome e papéis."""

from enum import StrEnum

from email_validator import EmailNotValidError, validate_email

from mesa7.core.erros import Invalido

SENHA_TAMANHO_MINIMO = 8
# Limite superior: senha gigante custaria caro no argon2 (vetor de negação de serviço).
SENHA_TAMANHO_MAXIMO = 128
NOME_TAMANHO_MINIMO = 2
NOME_TAMANHO_MAXIMO = 100
EMAIL_TAMANHO_MAXIMO = 254


class Papel(StrEnum):
    DONO = "dono"
    GERENTE = "gerente"
    ATENDENTE = "atendente"
    ENTREGADOR = "entregador"


class EmailInvalido(Invalido):
    codigo = "email_invalido"


class SenhaFraca(Invalido):
    codigo = "senha_fraca"


class NomeDePessoaInvalido(Invalido):
    codigo = "nome_invalido"


def normalizar_email(email: str) -> str:
    """Valida o formato (sem consultar DNS) e devolve o e-mail em minúsculas."""
    try:
        resultado = validate_email(email.strip(), check_deliverability=False)
    except EmailNotValidError as erro:
        raise EmailInvalido("Informe um e-mail válido.") from erro
    # Minúsculas no e-mail todo: na prática nenhum provedor diferencia "Ze" de "ze".
    return resultado.normalized.lower()


def validar_senha(senha: str) -> None:
    if not SENHA_TAMANHO_MINIMO <= len(senha) <= SENHA_TAMANHO_MAXIMO:
        raise SenhaFraca(
            f"A senha precisa ter entre {SENHA_TAMANHO_MINIMO} e {SENHA_TAMANHO_MAXIMO} caracteres."
        )
    if not senha.strip():
        raise SenhaFraca("A senha não pode ser só espaços.")


def normalizar_nome_pessoa(nome: str) -> str:
    nome = " ".join(nome.split())
    if not NOME_TAMANHO_MINIMO <= len(nome) <= NOME_TAMANHO_MAXIMO:
        raise NomeDePessoaInvalido(
            f"O nome precisa ter entre {NOME_TAMANHO_MINIMO} e {NOME_TAMANHO_MAXIMO} caracteres."
        )
    return nome
