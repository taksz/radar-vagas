import pytest


class ClienteFalso:
    """Cliente HTTP de mentira: respostas por (url, parâmetros) e registro das chamadas."""

    def __init__(self, respostas: dict):
        self.respostas = respostas
        self.chamadas: list[tuple] = []

    def get_json(self, url, params=None, headers=None):
        self.chamadas.append((url, params, headers))
        chave = (url, frozenset((params or {}).items()))
        if chave not in self.respostas:
            raise AssertionError(f"requisição inesperada: {chave}")
        resposta = self.respostas[chave]
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


@pytest.fixture
def cliente_falso():
    return ClienteFalso
