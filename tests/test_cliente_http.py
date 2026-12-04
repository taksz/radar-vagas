import pytest
import requests

from src.cliente_http import USER_AGENT, ClienteHttp
from src.fontes.base import ErroDeContrato, ErroDeFonte


class RespostaFalsa:
    def __init__(self, status=200, corpo=None, json_invalido=False):
        self.status_code = status
        self._corpo = corpo
        self._invalido = json_invalido

    def json(self):
        if self._invalido:
            raise ValueError("corpo segredo-no-corpo")
        return self._corpo


class SessaoFalsa:
    def __init__(self, *itens):
        self.itens = list(itens)
        self.chamadas = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.chamadas.append({"url": url, "params": params, "headers": headers, "timeout": timeout})
        item = self.itens.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def cliente(*itens, **kwargs):
    pausas = []
    sessao = SessaoFalsa(*itens)
    return ClienteHttp(sessao=sessao, dormir=pausas.append, **kwargs), sessao, pausas


def test_cliente_user_agent_e_timeout():
    c, sessao, pausas = cliente(RespostaFalsa(200, {"a": 1}), RespostaFalsa(200, [2]))
    assert c.get_json("http://x", params={"q": "1"}, headers={"Accept": "json"}) == {"a": 1}
    assert c.get_json("http://x") == [2]
    primeira = sessao.chamadas[0]
    assert primeira["headers"] == {"User-Agent": USER_AGENT, "Accept": "json"}
    assert primeira["timeout"] == 20
    assert primeira["params"] == {"q": "1"}
    assert sessao.chamadas[1]["headers"] == {"User-Agent": USER_AGENT}
    assert pausas == [1.5]  # nenhuma pausa antes da primeira requisição


def test_cliente_retenta_5xx_uma_vez():
    c, sessao, pausas = cliente(RespostaFalsa(503), RespostaFalsa(200, {"ok": True}))
    assert c.get_json("http://x") == {"ok": True}
    assert len(sessao.chamadas) == 2
    assert pausas == [5.0]


def test_cliente_retenta_timeout_e_conexao_e_desiste():
    c, sessao, pausas = cliente(requests.Timeout("t"), requests.Timeout("t"))
    with pytest.raises(ErroDeFonte, match="tempo esgotado"):
        c.get_json("http://x")
    assert len(sessao.chamadas) == 2
    c, sessao, _ = cliente(requests.ConnectionError("c"), RespostaFalsa(200, [1]))
    assert c.get_json("http://x") == [1]
    c, sessao, _ = cliente(requests.ConnectionError("c"), requests.ConnectionError("c"))
    with pytest.raises(ErroDeFonte, match="falha de conexão"):
        c.get_json("http://x")


def test_cliente_5xx_persistente_falha():
    c, sessao, _ = cliente(RespostaFalsa(500), RespostaFalsa(502))
    with pytest.raises(ErroDeFonte, match="HTTP 502"):
        c.get_json("http://x")
    assert len(sessao.chamadas) == 2


@pytest.mark.parametrize("codigo", [403, 429, 404])
def test_cliente_sem_retentativa_429_e_403(codigo):
    c, sessao, pausas = cliente(RespostaFalsa(codigo))
    with pytest.raises(ErroDeFonte, match=f"^HTTP {codigo}$"):
        c.get_json("http://x")
    assert len(sessao.chamadas) == 1
    assert pausas == []


def test_cliente_erro_sem_token():
    c, _, _ = cliente(RespostaFalsa(403))
    with pytest.raises(ErroDeFonte) as e:
        c.get_json("http://x", params={"token": "segredo-param"},
                   headers={"Authorization": "Bearer segredo-token"})
    assert "segredo" not in str(e.value)
    c, _, _ = cliente(requests.ConnectionError("Bearer segredo-token"))
    c2, _, _ = cliente(requests.ConnectionError("Bearer segredo-token"), requests.ConnectionError("Bearer segredo-token"))
    with pytest.raises(ErroDeFonte) as e:
        c2.get_json("http://x", headers={"Authorization": "Bearer segredo-token"})
    assert "segredo" not in str(e.value)


def test_cliente_json_invalido():
    c, _, _ = cliente(RespostaFalsa(200, json_invalido=True))
    with pytest.raises(ErroDeContrato, match="resposta não é JSON") as e:
        c.get_json("http://x")
    assert "segredo" not in str(e.value)


def test_cliente_pausa_entre_requisicoes():
    c, _, pausas = cliente(RespostaFalsa(200, 1), RespostaFalsa(200, 2), RespostaFalsa(200, 3))
    for _ in range(3):
        c.get_json("http://x")
    assert pausas == [1.5, 1.5]
