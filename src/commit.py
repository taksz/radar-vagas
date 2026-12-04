"""Mensagem de commit diária (uma linha, sem corpo)."""
from resumo import Resumo


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def mensagem(resumo: Resumo) -> str:
    _, mes, dia = resumo.hoje.split("-")
    abertas = _plural(resumo.abertas, "aberta", "abertas")
    cabeca = f"vagas {dia}/{mes}:"
    if resumo.primeira_coleta:
        return f"{cabeca} primeira coleta ({abertas})"
    falharam = resumo.falharam
    if resumo.fontes_ativas and len(falharam) == resumo.fontes_ativas:
        return f"{cabeca} nenhuma fonte respondeu ({abertas})"
    partes = []
    if resumo.novas:
        partes.append(_plural(len(resumo.novas), "nova", "novas"))
    if resumo.encerradas_hoje:
        partes.append(_plural(resumo.encerradas_hoje, "encerrada", "encerradas"))
    texto = f"{cabeca} {', '.join(partes) if partes else 'sem novidades'} ({abertas})"
    if falharam:
        verbo = "falhou" if len(falharam) == 1 else "falharam"
        texto += f"; {', '.join(falharam)} {verbo}"
    return texto
