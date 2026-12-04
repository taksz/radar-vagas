"""Resumo do dia, derivado só do histórico."""
from dataclasses import dataclass, field
from datetime import date, timedelta

from historico import Historico
from modelo import Vaga
from normalizar import data_brasilia


@dataclass
class Resumo:
    hoje: str
    primeira_coleta: bool
    novas: list[Vaga]
    encerradas_hoje: int
    abertas: int
    falharam: list[str]
    ultimos_7: list[tuple[str, int, int]]
    abertas_por_fonte: dict[str, int]
    fontes_ativas: int = 0


def hoje_do_historico(hist: Historico) -> str:
    dia = data_brasilia(hist.atualizado_em)
    if not dia:
        raise ValueError("Histórico sem 'atualizado_em': rode a coleta primeiro.")
    return dia


def _prioridade(v: Vaga) -> int:
    return 0 if (v.modelo == "remoto" or v.uf == "DF") else 1


def calcular(hist: Historico, hoje: str) -> Resumo:
    vagas = list(hist.vagas.values())
    novas = [v for v in vagas if v.vista_em == hoje]
    novas.sort(key=lambda v: v.publicada_em or "", reverse=True)
    novas.sort(key=_prioridade)
    abertas = [v for v in vagas if not v.encerrada_em]
    por_fonte: dict[str, int] = {}
    for v in abertas:
        por_fonte[v.fonte] = por_fonte.get(v.fonte, 0) + 1
    base = date.fromisoformat(hoje)
    ultimos = []
    for i in range(7):
        d = (base - timedelta(days=i)).isoformat()
        ultimos.append((d, sum(v.vista_em == d for v in vagas),
                        sum(v.encerrada_em == d for v in vagas)))
    return Resumo(
        hoje=hoje,
        primeira_coleta=hist.desde == hoje,
        novas=novas,
        encerradas_hoje=sum(v.encerrada_em == hoje for v in vagas),
        abertas=len(abertas),
        falharam=[n for n, f in hist.fontes.items() if f.get("status") == "falhou"],
        ultimos_7=ultimos,
        abertas_por_fonte=dict(sorted(por_fonte.items())),
        fontes_ativas=sum(f.get("status") != "desativada" for f in hist.fontes.values()),
    )
