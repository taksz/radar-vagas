import json
from pathlib import Path

import pytest

from cliente_http import ClienteHttp
from config import ConfigFonte
from fontes import gupy
from fontes.base import ErroDeContrato, ErroDeFonte
from modelo import Candidata

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "gupy_estagio_dados.json"


def itens():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def fonte(termos=("estagio dados",), por_pagina=100, max_paginas=2):
    return ConfigFonte(nome="gupy", tipo="gupy", ativa=True, termos=list(termos),
                       por_pagina=por_pagina, max_paginas=max_paginas)


def chave(termo, offset, por_pagina=100):
    return (gupy.URL, frozenset({"jobName": termo, "limit": por_pagina, "offset": offset}.items()))


def item(i, **extra):
    base = {"id": i, "name": f"Estágio {i}", "jobUrl": f"https://x/{i}", "type": "vacancy_type_internship",
            "publishedDate": "2026-12-01T12:00:00.000Z", "workplaceType": "remote"}
    base.update(extra)
    return base


def test_contrato_fixture():
    dados = itens()
    assert len(dados) == 8
    for x in dados:
        assert isinstance(x["id"], (int, str))
        for nome in ("name", "jobUrl", "type", "publishedDate"):
            assert isinstance(x[nome], str), nome
        assert isinstance(x.get("workplaceType"), (str, type(None)))


def test_coletar_converte(cliente_falso):
    cliente = cliente_falso({chave("estagio dados", 0): {"data": itens(), "pagination": {}}})
    candidatas = gupy.coletar(cliente, fonte())
    assert len(candidatas) == 8
    assert all(isinstance(c, Candidata) for c in candidatas)
    c = candidatas[0]
    bruto = itens()[0]
    # prazo 2027-01-08T00:00Z vira 07/01 em Brasília (UTC-3)
    assert c == Candidata(
        id_original=str(bruto["id"]), titulo=bruto["name"], link=bruto["jobUrl"],
        empresa="Instituto de Pesquisas ELDORADO", cidade="Campinas", uf="SP", modelo="presencial",
        publicada_em="2026-11-23", prazo="2027-01-07", tipo_gupy="vacancy_type_effective", labels=[])
    assert [x.tipo_gupy for x in candidatas].count("vacancy_type_talent_pool") == 1
    assert {x.modelo for x in candidatas} >= {"remoto", "hibrido", "presencial"}
    assert cliente.chamadas == [(gupy.URL, {"jobName": "estagio dados", "limit": 100, "offset": 0}, None)]


def test_campos_nulos(cliente_falso):
    cliente = cliente_falso({chave("t", 0): {"data": [
        item(1, city=None, state=None, careerPageName=None, applicationDeadline=None)]}})
    (c,) = gupy.coletar(cliente, fonte(["t"]))
    assert c.uf is None and c.cidade is None
    assert c.empresa is None
    assert c.prazo is None


def test_sem_workplace_type_vira_nao_informado(cliente_falso):
    sem = item(1)
    del sem["workplaceType"]
    cliente = cliente_falso({chave("t", 0): {"data": [sem, item(2, workplaceType=None)]}})
    candidatas = gupy.coletar(cliente, fonte(["t"]))
    assert [c.modelo for c in candidatas] == ["nao_informado", "nao_informado"]


def test_campos_vazios_viram_nulos(cliente_falso):
    cliente = cliente_falso({chave("t", 0): {"data": [item(1, city="", state="", careerPageName="")]}})
    (c,) = gupy.coletar(cliente, fonte(["t"]))
    assert c.cidade is None and c.empresa is None and c.uf is None


def test_paginacao_para_em_pagina_curta(cliente_falso):
    cliente = cliente_falso({
        chave("t", 0, 2): {"data": [item(1), item(2)]},
        chave("t", 2, 2): {"data": [item(3), item(4)]},
        chave("t", 4, 2): {"data": [item(5)]},
    })
    candidatas = gupy.coletar(cliente, fonte(["t"], por_pagina=2, max_paginas=5))
    assert len(candidatas) == 5
    assert len(cliente.chamadas) == 3


def test_paginacao_respeita_max_paginas(cliente_falso):
    cliente = cliente_falso({
        chave("t", 0, 2): {"data": [item(1), item(2)]},
        chave("t", 2, 2): {"data": [item(3), item(4)]},
        chave("t", 4, 2): {"data": [item(5)]},
    })
    candidatas = gupy.coletar(cliente, fonte(["t"], por_pagina=2, max_paginas=2))
    assert len(candidatas) == 4
    assert len(cliente.chamadas) == 2


def test_dedupe_entre_termos(cliente_falso):
    cliente = cliente_falso({
        chave("a", 0): {"data": [item(1, name="Primeira"), item(2)]},
        chave("b", 0): {"data": [item(1, name="Repetida"), item(3)]},
    })
    candidatas = gupy.coletar(cliente, fonte(["a", "b"]))
    assert [c.id_original for c in candidatas] == ["1", "2", "3"]
    assert candidatas[0].titulo == "Primeira"


def test_campo_ausente_erro_de_contrato(cliente_falso):
    sem_link = item(1)
    del sem_link["jobUrl"]
    cliente = cliente_falso({chave("t", 0): {"data": [sem_link]}})
    with pytest.raises(ErroDeContrato, match="campo ausente: jobUrl"):
        gupy.coletar(cliente, fonte(["t"]))


def test_resposta_sem_data_erro_de_contrato(cliente_falso):
    cliente = cliente_falso({chave("t", 0): {"outra": []}})
    with pytest.raises(ErroDeContrato, match="campo ausente: data"):
        gupy.coletar(cliente, fonte(["t"]))


def test_todos_vazios_falha(cliente_falso):
    cliente = cliente_falso({chave("a", 0): {"data": []}, chave("b", 0): {"data": []}})
    with pytest.raises(ErroDeFonte, match="possível mudança na API"):
        gupy.coletar(cliente, fonte(["a", "b"]))


@pytest.mark.rede
def test_gupy_ao_vivo():
    candidatas = gupy.coletar(ClienteHttp(), fonte(["estagio dados"], max_paginas=1))
    assert len(candidatas) >= 1
    assert all(c.id_original and c.titulo and c.link for c in candidatas)


def chave_focada(termo, offset, foco, por_pagina=100):
    params = {"jobName": termo, "limit": por_pagina, "offset": offset, **foco}
    return (gupy.URL, frozenset(params.items()))


REMOTO = {"workplaceType": "remote"}
DF = {"state": "Distrito Federal"}


def fonte_focada(focos=(REMOTO, DF), termos_focados=("x", "y")):
    f = fonte(["t"])
    f.focos = [dict(x) for x in focos]
    f.termos_focados = list(termos_focados)
    return f


def test_buscas_focadas_params(cliente_falso):
    respostas = {chave("t", 0): {"data": [item(1)]}}
    for foco in (REMOTO, DF):
        for termo in ("x", "y"):
            respostas[chave_focada(termo, 0, foco)] = {"data": [item(10)]}
    cliente = cliente_falso(respostas)
    gupy.coletar(cliente, fonte_focada())
    assert len(cliente.chamadas) == 5
    focadas = [c[1] for c in cliente.chamadas[1:]]
    assert [p["jobName"] for p in focadas] == ["x", "y", "x", "y"]
    assert all(p.get("workplaceType") == "remote" for p in focadas[:2])
    assert all(p.get("state") == "Distrito Federal" for p in focadas[2:])


def test_focada_dedupe_com_comum(cliente_falso):
    cliente = cliente_falso({
        chave("t", 0): {"data": [item(1, name="Comum")]},
        chave_focada("x", 0, REMOTO): {"data": [item(1, name="Focada")]},
    })
    candidatas = gupy.coletar(cliente, fonte_focada([REMOTO], ["x"]))
    assert [c.titulo for c in candidatas] == ["Comum"]


def test_focos_vazios_nao_disparam_alerta(cliente_falso):
    cliente = cliente_falso({
        chave("t", 0): {"data": [item(1)]},
        chave_focada("x", 0, DF): {"data": []},
    })
    assert len(gupy.coletar(cliente, fonte_focada([DF], ["x"]))) == 1


def test_focada_nao_salva_termos_comuns_vazios(cliente_falso):
    cliente = cliente_falso({
        chave("t", 0): {"data": []},
        chave_focada("x", 0, DF): {"data": [item(1)]},
    })
    with pytest.raises(ErroDeFonte):
        gupy.coletar(cliente, fonte_focada([DF], ["x"]))


def test_sem_focos_comportamento_igual(cliente_falso):
    cliente = cliente_falso({chave("t", 0): {"data": [item(1)]}})
    f = fonte(["t"])
    f.termos_focados = ["x"]
    gupy.coletar(cliente, f)
    assert len(cliente.chamadas) == 1
