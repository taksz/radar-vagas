import json
from pathlib import Path

import pytest

from fontes.base import ResultadoFonte
from historico import ErroDeHistorico, Historico, carregar, mesclar, salvar
from modelo import Vaga


def vaga(id="gupy:1", fonte="gupy", titulo="Estágio em Dados", **extra) -> Vaga:
    base = dict(
        id=id, fonte=fonte, titulo=titulo, empresa="Acme", cidade="Brasília",
        uf="DF", modelo="remoto", nivel="estagio", areas=["dados"],
        link="https://exemplo.com/1", publicada_em="2026-12-01",
    )
    base.update(extra)
    return Vaga(**base)


def ok(nome="gupy", vagas=None) -> ResultadoFonte:
    vagas = vagas or []
    return ResultadoFonte(nome=nome, status="ok", vagas=vagas, coletadas=len(vagas))


def vazio() -> Historico:
    return Historico(versao=1, atualizado_em=None, desde=None,
                     pagina="https://taksz.github.io/radar-vagas/", fontes={}, vagas={})


def rodar(hist, resultados, dia, n=3):
    mesclar(hist, resultados, dia, f"{dia}T08:00:00-03:00", n)


def test_vaga_nova_recebe_vista_em_hoje():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    v = h.vagas["gupy:1"]
    assert (v.vista_em, v.ausencias, v.encerrada_em) == ("2026-12-04", 0, None)
    assert h.atualizado_em == "2026-12-04T08:00:00-03:00"


def test_vaga_existente_atualiza_descritivos_e_mantem_vista_em():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    rodar(h, [ok(vagas=[vaga(titulo="Estágio em Dados II", prazo="2027-01-10")])], "2026-12-05")
    v = h.vagas["gupy:1"]
    assert v.titulo == "Estágio em Dados II"
    assert v.prazo == "2027-01-10"
    assert v.vista_em == "2026-12-04"


def test_mesma_vaga_dia_seguinte_nao_e_nova():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(), vaga()])], "2026-12-04")
    assert len(h.vagas) == 1
    rodar(h, [ok(vagas=[vaga()])], "2026-12-05")
    assert len(h.vagas) == 1
    assert h.vagas["gupy:1"].vista_em == "2026-12-04"


def test_ids_repetidos_na_fonte_primeiro_vence():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(titulo="A"), vaga(titulo="B")])], "2026-12-04")
    assert h.vagas["gupy:1"].titulo == "A"


def test_ausencia_so_com_fonte_ok():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    rodar(h, [ResultadoFonte(nome="gupy", status="falhou", erro="HTTP 503")], "2026-12-05")
    assert h.vagas["gupy:1"].ausencias == 0
    rodar(h, [ok()], "2026-12-06")
    assert h.vagas["gupy:1"].ausencias == 1


def test_encerra_na_terceira_ausencia():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    rodar(h, [ok()], "2026-12-05")
    rodar(h, [ok()], "2026-12-06")
    assert h.vagas["gupy:1"].encerrada_em is None
    rodar(h, [ok()], "2026-12-07")
    v = h.vagas["gupy:1"]
    assert v.ausencias == 3
    assert v.encerrada_em == "2026-12-07"


def test_vaga_encerrada_nao_acumula_ausencias_nem_muda_data():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    for dia in ("05", "06", "07", "08"):
        rodar(h, [ok()], f"2026-12-{dia}")
    v = h.vagas["gupy:1"]
    assert v.encerrada_em == "2026-12-07"
    assert v.ausencias == 3


def test_prazo_vencido_encerra_na_hora():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-03")])], "2026-12-04")
    assert h.vagas["gupy:1"].encerrada_em == "2026-12-04"


def test_prazo_vencido_encerra_mesmo_com_fonte_falhando():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], "2026-12-04")
    rodar(h, [ResultadoFonte(nome="gupy", status="falhou", erro="x")], "2026-12-06")
    assert h.vagas["gupy:1"].encerrada_em == "2026-12-06"


def test_prazo_no_dia_ainda_vale():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-04")])], "2026-12-04")
    assert h.vagas["gupy:1"].encerrada_em is None


def test_reabertura_zera_e_mantem_vista_em():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    for dia in ("05", "06", "07"):
        rodar(h, [ok()], f"2026-12-{dia}")
    assert h.vagas["gupy:1"].encerrada_em == "2026-12-07"
    rodar(h, [ok(vagas=[vaga()])], "2026-12-08")
    v = h.vagas["gupy:1"]
    assert (v.encerrada_em, v.ausencias, v.vista_em) == (None, 0, "2026-12-04")


def test_fonte_desativada_congela_vagas():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    for dia in ("05", "06", "07", "08"):
        rodar(h, [ResultadoFonte(nome="gupy", status="desativada")], f"2026-12-{dia}")
    v = h.vagas["gupy:1"]
    assert (v.ausencias, v.encerrada_em) == (0, None)
    assert h.fontes["gupy"] == {"status": "desativada", "coletadas": 0, "erro": None,
                                "ultima_ok": "2026-12-04", "falhas_seguidas": 0}


def test_fonte_fora_dos_resultados_fica_congelada():
    h = vazio()
    rodar(h, [ok("a", [vaga("a:1", "a")]), ok("b", [vaga("b:1", "b")])], "2026-12-04")
    for dia in ("05", "06", "07"):
        rodar(h, [ok("a", [vaga("a:1", "a")])], f"2026-12-{dia}")
    assert h.vagas["b:1"].ausencias == 0
    assert h.vagas["b:1"].encerrada_em is None


def test_status_fonte_ok_e_falha():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    assert h.fontes["gupy"] == {"status": "ok", "coletadas": 1, "erro": None,
                                "ultima_ok": "2026-12-04", "falhas_seguidas": 0}
    falha = ResultadoFonte(nome="gupy", status="falhou", erro="HTTP 503")
    rodar(h, [falha], "2026-12-05")
    rodar(h, [falha], "2026-12-06")
    assert h.fontes["gupy"] == {"status": "falhou", "coletadas": 0, "erro": "HTTP 503",
                                "ultima_ok": "2026-12-04", "falhas_seguidas": 2}
    rodar(h, [ok(vagas=[vaga()])], "2026-12-07")
    assert h.fontes["gupy"] == {"status": "ok", "coletadas": 1, "erro": None,
                                "ultima_ok": "2026-12-07", "falhas_seguidas": 0}


def test_fonte_nova_que_falha_comeca_sem_ultima_ok():
    h = vazio()
    rodar(h, [ResultadoFonte(nome="x", status="falhou", erro="HTTP 500")], "2026-12-04")
    assert h.fontes["x"]["ultima_ok"] is None
    assert h.fontes["x"]["falhas_seguidas"] == 1


def test_desde_fica_na_primeira_data():
    h = vazio()
    rodar(h, [ok()], "2026-12-04")
    rodar(h, [ok()], "2026-12-05")
    assert h.desde == "2026-12-04"


def test_carregar_ausente_vazio(tmp_path):
    h = carregar(tmp_path / "nao-existe.json")
    assert h.versao == 1 and h.vagas == {} and h.fontes == {}
    assert h.desde is None and h.atualizado_em is None
    assert h.pagina == "https://taksz.github.io/radar-vagas/"


def test_carregar_corrompido_erro(tmp_path):
    p = tmp_path / "vagas.json"
    p.write_text("{lixo", encoding="utf-8")
    with pytest.raises(ErroDeHistorico):
        carregar(p)
    assert p.read_text(encoding="utf-8") == "{lixo"


@pytest.mark.parametrize("conteudo", [
    "[]",
    '{"vagas": {}}',
    '{"fontes": []}',
    '{"vagas": [{"titulo": "sem id"}]}',
    '{"vagas": [3]}',
])
def test_carregar_estrutura_errada_erro(tmp_path, conteudo):
    p = tmp_path / "vagas.json"
    p.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ErroDeHistorico):
        carregar(p)
    assert p.read_text(encoding="utf-8") == conteudo


def test_salvar_estavel(tmp_path):
    h = vazio()
    rodar(h, [ok("b", [vaga("b:2", "b", titulo="Estágio em Automação")]),
              ok("a", [vaga("a:1", "a")])], "2026-12-04")
    p = tmp_path / "vagas.json"
    salvar(h, p)
    primeiro = p.read_bytes()
    salvar(carregar(p), p)
    assert p.read_bytes() == primeiro
    texto = primeiro.decode("utf-8")
    assert texto.endswith("}\n") and "\r" not in texto
    assert "Automação" in texto and "\\u" not in texto
    dados = json.loads(texto)
    assert list(dados) == ["versao", "atualizado_em", "desde", "pagina", "fontes", "vagas"]
    assert [v["id"] for v in dados["vagas"]] == ["a:1", "b:2"]
    assert list(dados["fontes"]) == ["a", "b"]
    assert list(dados["fontes"]["a"]) == ["status", "coletadas", "erro", "ultima_ok", "falhas_seguidas"]
    assert not list(tmp_path.glob("*.tmp"))


def test_carrega_arquivo_do_repositorio():
    p = Path(__file__).resolve().parent.parent / "docs" / "dados" / "vagas.json"
    h = carregar(p)
    assert h.versao == 1 and isinstance(h.vagas, dict)


def test_prazo_vencido_nao_reabre_e_mantem_data_original():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], "2026-12-04")
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], "2026-12-06")
    assert h.vagas["gupy:1"].encerrada_em == "2026-12-06"
    for dia in ("07", "08", "09"):
        rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], f"2026-12-{dia}")
        assert h.vagas["gupy:1"].encerrada_em == "2026-12-06"


def test_encerrada_por_ausencia_que_volta_vencida_segue_encerrada():
    h = vazio()
    rodar(h, [ok(vagas=[vaga()])], "2026-12-04")
    for dia in ("05", "06", "07"):
        rodar(h, [ok()], f"2026-12-{dia}")
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-01")])], "2026-12-08")
    assert h.vagas["gupy:1"].encerrada_em == "2026-12-07"


def test_prazo_prorrogado_reabre():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], "2026-12-04")
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], "2026-12-06")
    assert h.vagas["gupy:1"].encerrada_em == "2026-12-06"
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-20")])], "2026-12-07")
    v = h.vagas["gupy:1"]
    assert (v.encerrada_em, v.ausencias, v.prazo, v.vista_em) == (None, 0, "2026-12-20", "2026-12-04")


def test_prazo_prorrogado_para_hoje_reabre():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-03")])], "2026-12-04")
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-05")])], "2026-12-05")
    assert h.vagas["gupy:1"].encerrada_em is None


def test_vaga_nova_ja_vencida_entra_encerrada_hoje():
    h = vazio()
    rodar(h, [ok(vagas=[vaga(prazo="2026-12-01")])], "2026-12-04")
    v = h.vagas["gupy:1"]
    assert (v.vista_em, v.encerrada_em, v.ausencias) == ("2026-12-04", "2026-12-04", 0)


@pytest.mark.parametrize("dias", [2, 3])
def test_dias_seguidos_com_as_mesmas_vagas_nao_repetem_contagens(dias):
    from resumo import calcular

    def fonte():  # a fonte devolve sempre as mesmas vagas, inclusive uma vencida
        return [ok(vagas=[vaga("gupy:1"), vaga("gupy:2", prazo="2026-12-03"),
                          vaga("gupy:3", prazo="2026-12-05")])]

    h = vazio()
    rodar(h, fonte(), "2026-12-04")
    r = calcular(h, "2026-12-04")
    assert [v.id for v in r.novas] == ["gupy:1", "gupy:3"]  # a vencida não é nova
    assert r.encerradas_hoje == 1 and r.abertas == 2
    passado = {}
    for i in range(1, dias + 1):
        hoje = f"2026-12-{4 + i:02d}"
        rodar(h, fonte(), hoje)
        r = calcular(h, hoje)
        assert r.novas == []
        # gupy:3 vence no dia 06 e encerra uma única vez; nenhuma outra recontagem
        assert r.encerradas_hoje == (1 if hoje == "2026-12-06" else 0), hoje
        for d, n, e in r.ultimos_7:
            if d in passado:
                assert passado[d] == (n, e), d
        passado = {d: (n, e) for d, n, e in r.ultimos_7}
    assert h.vagas["gupy:2"].encerrada_em == "2026-12-04"
    assert h.vagas["gupy:3"].encerrada_em == "2026-12-06"
    assert passado["2026-12-04"] == (2, 1)


def test_fonte_removida_do_config_vira_desativada_e_congela():
    h = vazio()
    rodar(h, [ok("a", [vaga("a:1", "a")]), ok("b", [vaga("b:1", "b")])], "2026-12-04")
    h.fontes["b"].update(status="falhou", erro="HTTP 500", falhas_seguidas=2)
    for dia in ("05", "06", "07"):
        rodar(h, [ok("a", [vaga("a:1", "a")])], f"2026-12-{dia}")
    assert h.fontes["b"] == {"status": "desativada", "coletadas": 0, "erro": None,
                             "ultima_ok": "2026-12-04", "falhas_seguidas": 0}
    assert (h.vagas["b:1"].ausencias, h.vagas["b:1"].encerrada_em) == (0, None)
