import json
from pathlib import Path

import pytest

from config import ConfigFonte
from fontes import github_issues
from fontes.base import ErroDeContrato
from modelo import Candidata

PASTA = Path(__file__).resolve().parent / "fixtures"
PARAMS = {"state": "open", "sort": "created", "direction": "desc", "per_page": 100}


def carregar(nome):
    return json.loads((PASTA / nome).read_text(encoding="utf-8"))


def fonte(repo="backend-br/vagas", nome="backend-br"):
    return ConfigFonte(nome=nome, tipo="github_issues", ativa=True, repo=repo)


def cliente_com(cliente_falso, itens, repo="backend-br/vagas"):
    chave = (github_issues.URL.format(repo=repo), frozenset(PARAMS.items()))
    return cliente_falso({chave: itens})


@pytest.mark.parametrize("titulo, esperado", [
    ("[Remoto] Dev Python Júnior na Acme", (None, None, "Acme")),
    ("[Brasília-DF] Estágio em Dados @ Orbital", ("Brasília", "DF", "Orbital")),
    ("[São Paulo/SP] QA Jr", ("São Paulo", "SP", None)),
    ("Vaga sem prefixo", (None, None, None)),
    ("[Brasília] Dev na Beta", ("Brasília", "DF", "Beta")),
    ("[São Paulo] Dev", ("São Paulo", "SP", None)),
    ("[Remote] Engineer na JotPsych", (None, None, "JotPsych")),
    ("[Remoto] Dev na Acme na Beta", (None, None, "Beta")),
])
def test_extrair_local_e_empresa(titulo, esperado):
    assert github_issues.extrair_local_e_empresa(titulo) == esperado


def test_coletar_backend_br(cliente_falso, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    itens = carregar("github_backend_br.json")
    cliente = cliente_com(cliente_falso, itens)
    candidatas = github_issues.coletar(cliente, fonte())
    sem_pr = [i for i in itens if "pull_request" not in i]
    assert len(candidatas) == len(sem_pr) < len(itens)
    primeira, item = candidatas[0], sem_pr[0]
    assert isinstance(primeira, Candidata)
    assert primeira.id_original == str(item["number"])
    assert primeira.link == item["html_url"]
    assert primeira.titulo == item["title"].strip()
    assert primeira.labels == [l["name"] for l in item["labels"]]
    assert primeira.publicada_em is not None
    assert cliente.chamadas[0][1] == PARAMS


def test_coletar_qa_brasil(cliente_falso, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    itens = carregar("github_qa_brasil.json")
    cliente = cliente_com(cliente_falso, itens, "qa-brasil/vagas")
    candidatas = github_issues.coletar(cliente, fonte("qa-brasil/vagas", "qa-brasil"))
    assert len(candidatas) == len(itens) == 3
    primeira = candidatas[0]
    assert primeira.id_original == "1286"
    assert primeira.titulo == "[São Paulo] Software QA Manager na Proativa RH"
    assert primeira.link == itens[0]["html_url"]
    assert (primeira.cidade, primeira.uf, primeira.empresa) == ("São Paulo", "SP", "Proativa RH")
    assert primeira.modelo == "remoto"
    assert primeira.labels == [l["name"] for l in itens[0]["labels"]]
    assert "Sênior" in primeira.labels


@pytest.mark.parametrize("token, esperado", [("abc123", "Bearer abc123"), (None, None), ("", None)])
def test_token_so_quando_existe(cliente_falso, monkeypatch, token, esperado):
    if token is None:
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    else:
        monkeypatch.setenv("GITHUB_TOKEN", token)
    cliente = cliente_com(cliente_falso, [])
    github_issues.coletar(cliente, fonte())
    headers = cliente.chamadas[0][2]
    assert headers["Accept"] == "application/vnd.github+json"
    assert headers["X-GitHub-Api-Version"] == "2022-11-28"
    assert headers.get("Authorization") == esperado


def test_modelo_por_label(cliente_falso, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    itens = [{"number": 1, "title": "Dev Python", "html_url": "https://x/1",
              "labels": [{"name": "Remoto"}], "created_at": "2026-12-01T12:00:00Z"}]
    candidatas = github_issues.coletar(cliente_com(cliente_falso, itens), fonte())
    assert candidatas[0].modelo == "remoto"


def test_labels_como_texto_e_ausentes(cliente_falso, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    itens = [
        {"number": 1, "title": "A", "html_url": "https://x/1", "labels": ["Remoto"]},
        {"number": 2, "title": "B", "html_url": "https://x/2"},
    ]
    candidatas = github_issues.coletar(cliente_com(cliente_falso, itens), fonte())
    assert candidatas[0].labels == ["Remoto"] and candidatas[0].modelo == "remoto"
    assert candidatas[1].labels == []


@pytest.mark.parametrize("resposta", [{"message": "x"}, "texto", None])
def test_resposta_que_nao_e_lista(cliente_falso, monkeypatch, resposta):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(ErroDeContrato):
        github_issues.coletar(cliente_com(cliente_falso, resposta), fonte())


@pytest.mark.parametrize("faltando", ["number", "title", "html_url"])
def test_campo_ausente(cliente_falso, monkeypatch, faltando):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    item = {"number": 1, "title": "A", "html_url": "https://x/1", "labels": []}
    del item[faltando]
    with pytest.raises(ErroDeContrato, match=f"campo ausente: {faltando}"):
        github_issues.coletar(cliente_com(cliente_falso, [item]), fonte())
