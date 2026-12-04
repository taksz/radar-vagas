"""Cliente HTTP simples: User-Agent identificado, pausa entre requisições e uma nova tentativa."""
import time
from typing import Any

import requests

from src.fontes.base import ErroDeContrato, ErroDeFonte

USER_AGENT = "radar-vagas/1.0 (+https://github.com/taksz/radar-vagas)"


class ClienteHttp:
    def __init__(self, sessao=None, pausa: float = 1.5, espera_retentativa: float = 5.0,
                 timeout: float = 20, dormir=time.sleep):
        self.sessao = sessao if sessao is not None else requests.Session()
        self.pausa = pausa
        self.espera_retentativa = espera_retentativa
        self.timeout = timeout
        self.dormir = dormir
        self._ja_requisitou = False

    def _tentar(self, url, params, headers):
        """Uma requisição; devolve (resposta, erro_que_permite_nova_tentativa)."""
        try:
            resposta = self.sessao.get(url, params=params, headers=headers, timeout=self.timeout)
        except requests.Timeout:
            return None, ErroDeFonte("tempo esgotado")
        except requests.ConnectionError:
            return None, ErroDeFonte("falha de conexão")
        codigo = resposta.status_code
        if codigo >= 500:
            return None, ErroDeFonte(f"HTTP {codigo}")
        if codigo >= 400 or codigo < 200:
            raise ErroDeFonte(f"HTTP {codigo}")
        return resposta, None

    def get_json(self, url: str, params: dict | None = None, headers: dict | None = None) -> Any:
        if self._ja_requisitou:
            self.dormir(self.pausa)
        self._ja_requisitou = True
        cabecalhos = {"User-Agent": USER_AGENT, **(headers or {})}
        resposta, erro = self._tentar(url, params, cabecalhos)
        if erro is not None:
            self.dormir(self.espera_retentativa)
            resposta, erro = self._tentar(url, params, cabecalhos)
            if erro is not None:
                raise erro
        try:
            return resposta.json()
        except ValueError:
            raise ErroDeContrato("resposta não é JSON") from None
