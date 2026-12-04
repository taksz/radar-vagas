import pytest

from commit import mensagem
from resumo import Resumo


def resumo(novas=0, encerradas=0, abertas=27, falharam=(), ativas=3,
           primeira=False, hoje="2026-12-04"):
    from test_resumo import vaga
    return Resumo(hoje=hoje, primeira_coleta=primeira,
                  novas=[vaga(str(i)) for i in range(novas)],
                  encerradas_hoje=encerradas, abertas=abertas,
                  falharam=list(falharam), ultimos_7=[], abertas_por_fonte={},
                  fontes_ativas=ativas)


@pytest.mark.parametrize("r, esperado", [
    (resumo(3, 1), "vagas 04/12: 3 novas, 1 encerrada (27 abertas)"),
    (resumo(1, 0, 25), "vagas 04/12: 1 nova (25 abertas)"),
    (resumo(), "vagas 04/12: sem novidades (27 abertas)"),
    (resumo(2, 0, 25, ["gupy"]), "vagas 04/12: 2 novas (25 abertas); gupy falhou"),
    (resumo(0, 0, 27, ["a", "b", "c"], ativas=3),
     "vagas 04/12: nenhuma fonte respondeu (27 abertas)"),
    (resumo(5, 0, 5, primeira=True), "vagas 04/12: primeira coleta (5 abertas)"),
    (resumo(0, 0, 1), "vagas 04/12: sem novidades (1 aberta)"),
    (resumo(0, 2, 5), "vagas 04/12: 2 encerradas (5 abertas)"),
    (resumo(1, 1, 5), "vagas 04/12: 1 nova, 1 encerrada (5 abertas)"),
    (resumo(0, 0, 5, ["gupy", "backend-br"]),
     "vagas 04/12: sem novidades (5 abertas); gupy, backend-br falharam"),
])
def test_mensagens(r, esperado):
    assert mensagem(r) == esperado


def test_mensagem_data_brasilia():
    assert mensagem(resumo(hoje="2026-12-04")).startswith("vagas 04/12:")
