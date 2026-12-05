import pytest

from mesa7.modulos.usuarios.regras import (
    EmailInvalido,
    NomeDePessoaInvalido,
    Papel,
    SenhaFraca,
    normalizar_email,
    normalizar_nome_pessoa,
    validar_senha,
)


@pytest.mark.parametrize(
    ("email", "esperado"),
    [
        ("ze@lanches.com", "ze@lanches.com"),
        ("  Ze.Silva@Lanches.COM ", "ze.silva@lanches.com"),
    ],
)
def test_normaliza_email(email: str, esperado: str) -> None:
    assert normalizar_email(email) == esperado


@pytest.mark.parametrize(
    "email", ["", "ze", "ze@", "@lanches.com", "ze@@lanches.com", "ze lanches@x.com"]
)
def test_rejeita_email_mal_formado(email: str) -> None:
    with pytest.raises(EmailInvalido):
        normalizar_email(email)


@pytest.mark.parametrize("senha", ["12345678", "senha forte com espaços", "x" * 128])
def test_aceita_senha_valida(senha: str) -> None:
    validar_senha(senha)


@pytest.mark.parametrize(
    "senha",
    [
        "1234567",  # curta
        "x" * 129,  # longa demais: evita custo excessivo no hash
        "        ",  # só espaços
    ],
)
def test_rejeita_senha_fraca(senha: str) -> None:
    with pytest.raises(SenhaFraca):
        validar_senha(senha)


def test_normaliza_nome_de_pessoa() -> None:
    assert normalizar_nome_pessoa("  José   da  Silva ") == "José da Silva"


@pytest.mark.parametrize("nome", ["", " ", "J", "x" * 101])
def test_rejeita_nome_de_pessoa_invalido(nome: str) -> None:
    with pytest.raises(NomeDePessoaInvalido):
        normalizar_nome_pessoa(nome)


def test_papeis_existentes() -> None:
    assert {p.value for p in Papel} == {"dono", "gerente", "atendente", "entregador"}
