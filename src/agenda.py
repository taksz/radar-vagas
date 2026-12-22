"""Agenda da coleta: decide se hoje é dia de rodar, alternando os dias a cada semana.

O cron do GitHub não alterna semanas. Ele dispara em todos os dias que aparecem
em alguma das duas semanas, e este módulo diz se o dia vale.

Semana A: segunda, quarta e sexta.
Semana B: segunda, terça e quarta.
"""
import os
import sys
from datetime import date, datetime

from normalizar import FUSO

# Segunda-feira da primeira semana A. As semanas seguintes alternam B, A, B...
INICIO = date(2026, 12, 21)
DIAS_SEMANA_A = frozenset({0, 2, 4})  # segunda, quarta, sexta
DIAS_SEMANA_B = frozenset({0, 1, 2})  # segunda, terça, quarta


def semana_a(dia: date) -> bool:
    return ((dia - INICIO).days // 7) % 2 == 0


def deve_rodar(dia: date) -> bool:
    dias = DIAS_SEMANA_A if semana_a(dia) else DIAS_SEMANA_B
    return dia.weekday() in dias


def main() -> int:
    # Só o gatilho agendado passa pela agenda; push, PR e disparo manual sempre rodam.
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        rodar = deve_rodar(datetime.now(FUSO).date())
    else:
        rodar = True
    linha = f"rodar={'true' if rodar else 'false'}"
    print(linha)
    saida = os.environ.get("GITHUB_OUTPUT")
    if saida:
        with open(saida, "a", encoding="utf-8", newline="\n") as f:
            f.write(linha + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
