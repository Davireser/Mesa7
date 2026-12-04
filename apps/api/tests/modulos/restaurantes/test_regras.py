import pytest

from mesa7.modulos.restaurantes.regras import (
    SLUGS_RESERVADOS,
    NomeInvalido,
    SlugInvalido,
    gerar_slug,
    normalizar_nome,
    proximo_slug_disponivel,
    validar_slug,
)

# ---------- gerar_slug: nome do restaurante -> endereço ----------


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ("Lanchonete do Zé!", "lanchonete-do-ze"),
        ("  Sanduícheria   São João  ", "sanduicheria-sao-joao"),
        ("Pizza & Cia", "pizza-e-cia"),
        ("X-Burguer 24h", "x-burguer-24h"),
        ("Açaí--da--Lú", "acai-da-lu"),
        ("BAR DO TIÃO", "bar-do-tiao"),
        ("Café_Brasil.com", "cafe-brasil-com"),
    ],
)
def test_gera_slug_a_partir_do_nome(nome: str, esperado: str) -> None:
    assert gerar_slug(nome) == esperado


def test_slug_gerado_respeita_tamanho_maximo_sem_hifen_no_final() -> None:
    nome = "Restaurante " + "muito " * 20 + "comprido"

    slug = gerar_slug(nome)

    assert len(slug) <= 50
    assert not slug.endswith("-")


@pytest.mark.parametrize("nome", ["", "   ", "!!!", "🍔🍟"])
def test_nome_sem_letras_ou_numeros_nao_gera_slug(nome: str) -> None:
    with pytest.raises(SlugInvalido):
        gerar_slug(nome)


def test_nome_curto_demais_ganha_complemento() -> None:
    # "Zé" vira "ze" (2 letras); o mínimo é 3, então completa para continuar válido.
    slug = gerar_slug("Zé")

    validar_slug(slug)
    assert slug.startswith("ze")


def test_nome_que_vira_rota_reservada_ganha_complemento() -> None:
    slug = gerar_slug("Painel")

    assert slug != "painel"
    validar_slug(slug)


# ---------- validar_slug: slug escolhido pelo dono ----------


@pytest.mark.parametrize("slug", ["ze-lanches", "bar123", "abc", "a" * 50])
def test_aceita_slug_valido(slug: str) -> None:
    validar_slug(slug)


@pytest.mark.parametrize(
    "slug",
    [
        "ab",  # curto
        "a" * 51,  # longo
        "Ze-Lanches",  # maiúscula
        "ze lanches",  # espaço
        "zé-lanches",  # acento
        "-ze",  # hífen no início
        "ze-",  # hífen no final
        "ze--lanches",  # hífen duplo
        "ze_lanches",  # underline
    ],
)
def test_rejeita_slug_mal_formado(slug: str) -> None:
    with pytest.raises(SlugInvalido):
        validar_slug(slug)


@pytest.mark.parametrize("slug", ["painel", "login", "api", "entregador", "mesa7"])
def test_rejeita_slug_reservado(slug: str) -> None:
    assert slug in SLUGS_RESERVADOS
    with pytest.raises(SlugInvalido):
        validar_slug(slug)


# ---------- proximo_slug_disponivel: resolve colisão ----------


def test_usa_o_proprio_slug_quando_livre() -> None:
    assert proximo_slug_disponivel("ze-lanches", ocupados=set()) == "ze-lanches"


def test_adiciona_sufixo_numerico_quando_ocupado() -> None:
    ocupados = {"ze-lanches", "ze-lanches-2"}

    assert proximo_slug_disponivel("ze-lanches", ocupados) == "ze-lanches-3"


def test_sufixo_nao_estoura_tamanho_maximo() -> None:
    base = "a" * 50

    slug = proximo_slug_disponivel(base, ocupados={base})

    assert len(slug) <= 50
    assert slug.endswith("-2")
    validar_slug(slug)


# ---------- normalizar_nome ----------


@pytest.mark.parametrize(
    ("nome", "esperado"),
    [
        ("  Zé   Lanches  ", "Zé Lanches"),
        ("Bar\tdo\nTião", "Bar do Tião"),
        ("Ok", "Ok"),
    ],
)
def test_normaliza_espacos_do_nome(nome: str, esperado: str) -> None:
    assert normalizar_nome(nome) == esperado


@pytest.mark.parametrize("nome", ["", "   ", "A", "x" * 101])
def test_rejeita_nome_vazio_curto_ou_longo(nome: str) -> None:
    with pytest.raises(NomeInvalido):
        normalizar_nome(nome)
