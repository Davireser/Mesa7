import pytest

from mesa7.core.config import Configuracoes


@pytest.mark.parametrize(
    ("ambiente", "seguro"),
    [("local", False), ("teste", False), ("staging", True), ("producao", True)],
)
def test_cookie_so_exige_https_fora_da_maquina_local(ambiente: str, seguro: bool) -> None:
    config = Configuracoes(_env_file=None, ambiente=ambiente)  # type: ignore[call-arg, arg-type]

    assert config.cookie_seguro is seguro
