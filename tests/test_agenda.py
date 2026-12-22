from datetime import date, datetime, timedelta

import pytest

import agenda


def _semana(inicio):
    return [inicio + timedelta(days=i) for i in range(7)]


def test_semana_a_segunda_quarta_sexta():
    dias = [d.weekday() for d in _semana(date(2026, 12, 21)) if agenda.deve_rodar(d)]
    assert dias == [0, 2, 4]


def test_semana_b_segunda_terca_quarta():
    dias = [d.weekday() for d in _semana(date(2026, 12, 28)) if agenda.deve_rodar(d)]
    assert dias == [0, 1, 2]


def test_alterna_por_muitas_semanas_inclusive_na_virada_do_ano():
    # A semana ISO 53 de 2026 é seguida da semana 1 de 2027: a alternância não pode repetir.
    inicio = date(2026, 12, 21)
    for n in range(60):
        segunda = inicio + timedelta(weeks=n)
        esperado = [0, 2, 4] if n % 2 == 0 else [0, 1, 2]
        dias = [d.weekday() for d in _semana(segunda) if agenda.deve_rodar(d)]
        assert dias == esperado, (n, segunda)


def test_tres_coletas_por_semana():
    for n in range(10):
        segunda = date(2026, 12, 21) + timedelta(weeks=n)
        assert sum(agenda.deve_rodar(d) for d in _semana(segunda)) == 3


def test_uniao_das_semanas_e_o_que_o_cron_dispara():
    # O cron dispara em seg, ter, qua e sex (1,2,3,5): a união das duas semanas.
    assert agenda.DIAS_SEMANA_A | agenda.DIAS_SEMANA_B == {0, 1, 2, 4}


@pytest.mark.parametrize("evento", ["push", "pull_request", "workflow_dispatch", None])
def test_eventos_que_nao_sao_agendados_sempre_rodam(monkeypatch, tmp_path, evento):
    saida = tmp_path / "saida.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saida))
    if evento is None:
        monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)
    else:
        monkeypatch.setenv("GITHUB_EVENT_NAME", evento)
    assert agenda.main() == 0
    assert saida.read_text(encoding="utf-8") == "rodar=true\n"


@pytest.mark.parametrize("agora,esperado", [
    (datetime(2026, 12, 23, 8, 17), "rodar=true"),   # quarta da semana A
    (datetime(2026, 12, 24, 8, 17), "rodar=false"),  # quinta da semana A
    (datetime(2026, 12, 29, 8, 17), "rodar=true"),   # terça da semana B
    (datetime(2026, 12, 30, 8, 17), "rodar=true"),   # quarta da semana B
    (datetime(2027, 1, 1, 8, 17), "rodar=false"),    # sexta da semana B
])
def test_agendado_decide_pela_data_de_brasilia(monkeypatch, tmp_path, agora, esperado):
    saida = tmp_path / "saida.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saida))
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")

    class Relogio:
        @staticmethod
        def now(tz):
            return agora.replace(tzinfo=tz)

    monkeypatch.setattr(agenda, "datetime", Relogio)
    agenda.main()
    assert saida.read_text(encoding="utf-8") == esperado + "\n"
