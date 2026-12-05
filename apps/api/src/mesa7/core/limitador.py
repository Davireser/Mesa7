"""Limitador de tentativas em memória (janela deslizante), usado contra força bruta no login.

Limitação conhecida: a memória é por processo. Com mais de uma instância da API, cada uma
conta separado; quando isso acontecer (Fase 2, com Redis), trocar a implementação mantendo
a mesma interface.
"""

import time
from collections import deque
from collections.abc import Callable
from math import ceil


class LimitadorDeTentativas:
    def __init__(
        self,
        *,
        maximo: int,
        janela_segundos: float,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._maximo = maximo
        self._janela = janela_segundos
        self._relogio = relogio
        self._falhas: dict[str, deque[float]] = {}
        self._ultima_faxina = relogio()

    def registrar(self, chave: str) -> None:
        """Conta uma tentativa (no login, só as falhas; no cadastro, todas)."""
        self._falhas.setdefault(chave, deque()).append(self._relogio())

    def limpar(self, chave: str) -> None:
        self._falhas.pop(chave, None)

    def segundos_bloqueado(self, chave: str) -> int:
        """0 se pode tentar; senão, quantos segundos faltam para a falha mais antiga expirar."""
        agora = self._relogio()
        self._faxina(agora)
        falhas = self._falhas.get(chave)
        if not falhas:
            return 0
        self._descartar_expiradas(falhas, agora)
        if len(falhas) < self._maximo:
            return 0
        return ceil(falhas[0] + self._janela - agora)

    def chaves_em_memoria(self) -> int:
        return len(self._falhas)

    def _descartar_expiradas(self, falhas: deque[float], agora: float) -> None:
        while falhas and falhas[0] <= agora - self._janela:
            falhas.popleft()

    def _faxina(self, agora: float) -> None:
        # No máximo uma faxina completa por janela: custo amortizado baixo.
        if agora - self._ultima_faxina < self._janela:
            return
        for chave in list(self._falhas):
            self._descartar_expiradas(self._falhas[chave], agora)
            if not self._falhas[chave]:
                del self._falhas[chave]
        self._ultima_faxina = agora
