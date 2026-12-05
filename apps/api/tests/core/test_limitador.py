from mesa7.core.limitador import LimitadorDeTentativas


class RelogioFalso:
    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora


def _limitador(relogio: RelogioFalso) -> LimitadorDeTentativas:
    return LimitadorDeTentativas(maximo=3, janela_segundos=60, relogio=relogio)


def test_bloqueia_ao_atingir_o_maximo_de_falhas() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(relogio)

    for _ in range(2):
        limitador.registrar("ze@x.com|1.2.3.4")
    assert limitador.segundos_bloqueado("ze@x.com|1.2.3.4") == 0

    limitador.registrar("ze@x.com|1.2.3.4")
    assert limitador.segundos_bloqueado("ze@x.com|1.2.3.4") > 0


def test_libera_depois_da_janela() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(relogio)
    for _ in range(3):
        limitador.registrar("chave")

    relogio.agora += 61

    assert limitador.segundos_bloqueado("chave") == 0


def test_informa_quanto_falta_para_liberar() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(relogio)
    for _ in range(3):
        limitador.registrar("chave")

    relogio.agora += 20

    assert limitador.segundos_bloqueado("chave") == 40


def test_chaves_sao_independentes() -> None:
    limitador = _limitador(RelogioFalso())
    for _ in range(3):
        limitador.registrar("a")

    assert limitador.segundos_bloqueado("b") == 0


def test_limpar_zera_as_falhas() -> None:
    limitador = _limitador(RelogioFalso())
    for _ in range(3):
        limitador.registrar("a")

    limitador.limpar("a")

    assert limitador.segundos_bloqueado("a") == 0


def test_chaves_expiradas_sao_descartadas_da_memoria() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(relogio)
    for i in range(50):
        limitador.registrar(f"chave-{i}")

    relogio.agora += 61
    limitador.segundos_bloqueado("qualquer")  # consultas fazem a faxina

    assert limitador.chaves_em_memoria() == 0
