from historico import Historico
from modelo import Vaga
from resumo import calcular, hoje_do_historico


def vaga(id, vista_em="2026-12-04", encerrada_em=None, modelo="presencial",
         uf="SP", publicada_em="2026-12-01", fonte="gupy"):
    return Vaga(id=id, fonte=fonte, titulo=f"Vaga {id}", empresa="Acme", cidade="X",
                uf=uf, modelo=modelo, nivel="estagio", areas=["dados"],
                link=f"https://x/{id}", publicada_em=publicada_em,
                vista_em=vista_em, encerrada_em=encerrada_em)


def hist(vagas, desde="2026-11-01", fontes=None):
    return Historico(
        atualizado_em="2026-12-04T08:17:00-03:00", desde=desde,
        fontes=fontes or {}, vagas={v.id: v for v in vagas})


def test_hoje_do_historico_usa_brasilia():
    h = Historico(atualizado_em="2026-12-05T02:00:00+00:00")
    assert hoje_do_historico(h) == "2026-12-04"


def test_resumo_novas_ordem():
    vagas = [
        vaga("a", publicada_em="2026-12-03"),
        vaga("b", publicada_em="2026-12-01", modelo="remoto"),
        vaga("c", publicada_em="2026-12-02", uf="DF"),
        vaga("d", publicada_em="2026-12-04"),
        vaga("reaberta", vista_em="2026-11-20"),
        vaga("velha", vista_em="2026-11-20", encerrada_em="2026-12-04"),
    ]
    r = calcular(hist(vagas), "2026-12-04")
    assert [v.id for v in r.novas] == ["c", "b", "d", "a"]
    assert r.encerradas_hoje == 1
    assert r.abertas == 5
    assert r.primeira_coleta is False


def test_primeira_coleta():
    assert calcular(hist([], desde="2026-12-04"), "2026-12-04").primeira_coleta


def test_falharam_e_abertas_por_fonte():
    fontes = {
        "gupy": {"status": "falhou", "erro": "x"},
        "qa": {"status": "ok"},
        "off": {"status": "desativada"},
    }
    vagas = [vaga("a", fonte="qa"), vaga("b", fonte="qa"), vaga("c", fonte="gupy"),
             vaga("d", fonte="qa", encerrada_em="2026-12-04")]
    r = calcular(hist(vagas, fontes=fontes), "2026-12-04")
    assert r.falharam == ["gupy"]
    assert r.fontes_ativas == 2
    assert r.abertas_por_fonte == {"gupy": 1, "qa": 2}


def test_ultimos_7():
    vagas = [
        vaga("a", vista_em="2026-12-04"), vaga("b", vista_em="2026-12-04"),
        vaga("c", vista_em="2026-12-02", encerrada_em="2026-12-03"),
        vaga("d", vista_em="2026-11-28"),
        vaga("e", vista_em="2026-11-20"),
    ]
    r = calcular(hist(vagas), "2026-12-04")
    assert len(r.ultimos_7) == 7
    assert r.ultimos_7[0] == ("2026-12-04", 2, 0)
    assert r.ultimos_7[1] == ("2026-12-03", 0, 1)
    assert r.ultimos_7[2] == ("2026-12-02", 1, 0)
    assert r.ultimos_7[6] == ("2026-11-28", 1, 0)


def test_falharam_em_ordem_alfabetica():
    fontes = {"zeta": {"status": "falhou"}, "alfa": {"status": "falhou"},
              "meio": {"status": "ok"}, "beta": {"status": "falhou"}}
    assert calcular(hist([], fontes=fontes), "2026-12-04").falharam == ["alfa", "beta", "zeta"]


def test_vaga_que_chega_vencida_nao_conta_como_nova():
    vencida = vaga("v", encerrada_em="2026-12-04")
    vencida.prazo = "2026-12-01"
    encerrada_sem_prazo = vaga("s", encerrada_em="2026-12-04")
    r = calcular(hist([vencida, encerrada_sem_prazo, vaga("a")]), "2026-12-04")
    assert sorted(v.id for v in r.novas) == ["a", "s"]
    assert r.ultimos_7[0] == ("2026-12-04", 2, 2)
    assert r.encerradas_hoje == 2
