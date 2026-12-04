import json
import shutil
from datetime import datetime
from pathlib import Path

import pytest

from coleta import Execucao, executar, processar_fonte
from config import carregar
from fontes.base import ErroDeFonte
from modelo import Candidata
from normalizar import FUSO

RAIZ_REPO = Path(__file__).resolve().parent.parent
AGORA = datetime(2026, 12, 4, 8, 0, 0, tzinfo=FUSO)


def cand(id_original="1", titulo="Estágio em Dados", **extra) -> Candidata:
    base = dict(id_original=id_original, titulo=titulo,
                link=f"https://exemplo.com/{id_original}", empresa="Acme",
                cidade="Brasília", uf="DF", modelo="remoto", publicada_em="2026-12-03")
    base.update(extra)
    return Candidata(**base)


def _gupy(cliente, fonte):
    return [cand("1"), cand("2", "Júnior Python"), cand("3", "Analista Sênior de Dados"),
            cand("4", "Estágio em Marketing")]


def _github(cliente, fonte):
    return [cand(f"{fonte.nome}-9", "Estágio SQL")]


def _quebra(cliente, fonte):
    raise ErroDeFonte("HTTP 500")


ADAPTADORES_OK = {"gupy": _gupy, "github_issues": _github}


@pytest.fixture
def raiz(tmp_path):
    shutil.copy(RAIZ_REPO / "config.yml", tmp_path / "config.yml")
    shutil.copy(RAIZ_REPO / "README.md", tmp_path / "README.md")
    (tmp_path / "docs" / "dados").mkdir(parents=True)
    (tmp_path / "docs" / "dados" / "vagas.json").write_text(
        json.dumps({"versao": 1, "atualizado_em": None, "desde": None,
                    "pagina": "https://taksz.github.io/radar-vagas/",
                    "fontes": {}, "vagas": []}, indent=2) + "\n", encoding="utf-8")
    return tmp_path


def ler(raiz):
    return json.loads((raiz / "docs" / "dados" / "vagas.json").read_text(encoding="utf-8"))


def test_primeira_execucao(raiz):
    r = executar(raiz, None, agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert r.codigo == 0
    dados = ler(raiz)
    assert dados["desde"] == "2026-12-04"
    assert dados["atualizado_em"] == "2026-12-04T08:00:00-03:00"
    # gupy: 2 passam; backend-br e qa-brasil: 1 cada
    assert r.mensagem == "vagas 04/12: primeira coleta (4 abertas)"
    assert len(dados["vagas"]) == 4
    assert {v["id"] for v in dados["vagas"]} >= {"gupy:1", "gupy:2", "backend-br:backend-br-9"}
    assert dados["fontes"]["frontendbr"]["status"] == "desativada"
    assert "Primeira coleta" in (raiz / "README.md").read_text(encoding="utf-8")


def test_uma_fonte_quebra_outra_segue(raiz):
    ad = {"gupy": _gupy, "github_issues": lambda c, f: _quebra(c, f) if f.nome == "qa-brasil" else _github(c, f)}
    r = executar(raiz, None, agora=AGORA, adaptadores=ad)
    assert r.codigo == 0
    dados = ler(raiz)
    assert dados["fontes"]["qa-brasil"]["status"] == "falhou"
    assert dados["fontes"]["qa-brasil"]["erro"] == "HTTP 500"
    assert any(v["fonte"] == "gupy" for v in dados["vagas"])


def test_todas_falham_codigo_1_e_grava(raiz):
    r = executar(raiz, None, agora=AGORA, adaptadores={"gupy": _quebra, "github_issues": _quebra})
    assert r.codigo == 1
    dados = ler(raiz)
    assert dados["fontes"]["gupy"]["status"] == "falhou"
    assert dados["atualizado_em"] == "2026-12-04T08:00:00-03:00"
    assert r.mensagem


def test_erro_inesperado_vira_falha_truncada(raiz):
    def estoura(c, f):
        raise ValueError("x" * 500)
    r = executar(raiz, None, agora=AGORA, adaptadores={"gupy": estoura, "github_issues": _github})
    assert r.codigo == 0
    assert len(ler(raiz)["fontes"]["gupy"]["erro"]) == 200


def test_falha_tres_dias_codigo_1(raiz):
    executar(raiz, None, agora=AGORA, adaptadores=ADAPTADORES_OK)
    ad = {"gupy": _quebra, "github_issues": _github}
    codigos = []
    for dia in (5, 6, 7):
        agora = datetime(2026, 12, dia, 8, 0, 0, tzinfo=FUSO)
        codigos.append(executar(raiz, None, agora=agora, adaptadores=ad).codigo)
    assert codigos == [0, 0, 1]
    assert ler(raiz)["fontes"]["gupy"]["falhas_seguidas"] == 3


def test_config_invalido_codigo_2_nada_gravado(raiz):
    (raiz / "config.yml").write_text("fontes: 3\n", encoding="utf-8")
    json_antes = (raiz / "docs" / "dados" / "vagas.json").read_bytes()
    readme_antes = (raiz / "README.md").read_bytes()
    r = executar(raiz, None, agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert r.codigo == 2 and r.erro
    assert (raiz / "docs" / "dados" / "vagas.json").read_bytes() == json_antes
    assert (raiz / "README.md").read_bytes() == readme_antes


def test_json_corrompido_codigo_2(raiz):
    (raiz / "docs" / "dados" / "vagas.json").write_text("{quebrado", encoding="utf-8")
    r = executar(raiz, None, agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert r.codigo == 2 and r.erro
    assert (raiz / "docs" / "dados" / "vagas.json").read_text(encoding="utf-8") == "{quebrado"


def test_readme_sem_marcadores_codigo_2_json_intacto(raiz):
    (raiz / "README.md").write_text("sem marcadores\n", encoding="utf-8")
    json_antes = (raiz / "docs" / "dados" / "vagas.json").read_bytes()
    r = executar(raiz, None, agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert r.codigo == 2 and r.erro
    assert (raiz / "docs" / "dados" / "vagas.json").read_bytes() == json_antes
    assert (raiz / "README.md").read_text(encoding="utf-8") == "sem marcadores\n"


def test_seco_nao_grava(raiz):
    json_antes = (raiz / "docs" / "dados" / "vagas.json").read_bytes()
    readme_antes = (raiz / "README.md").read_bytes()
    r = executar(raiz, None, seco=True, agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert r.codigo == 0 and r.resumo.abertas == 4
    assert (raiz / "docs" / "dados" / "vagas.json").read_bytes() == json_antes
    assert (raiz / "README.md").read_bytes() == readme_antes


def test_saida_e_aviso_do_actions(raiz, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    executar(raiz, None, agora=AGORA, adaptadores={"gupy": _quebra, "github_issues": _github})
    saida = capsys.readouterr().out
    assert "::warning::" in saida and "gupy" in saida
    assert "vagas 04/12:" in saida


def test_processar_fonte_classifica_filtra_e_monta_vaga():
    cfg = carregar(RAIZ_REPO / "config.yml")
    fonte = next(f for f in cfg.fontes if f.nome == "gupy")
    r = processar_fonte(None, fonte, cfg.filtros, _gupy)
    assert (r.nome, r.status, r.coletadas) == ("gupy", "ok", 4)
    assert [v.id for v in r.vagas] == ["gupy:1", "gupy:2"]
    v = r.vagas[0]
    assert (v.fonte, v.nivel, v.areas, v.uf) == ("gupy", "estagio", ["dados"], "DF")


def test_pagina_vem_do_config(raiz):
    cfg = (raiz / "config.yml").read_text(encoding="utf-8")
    (raiz / "config.yml").write_text(
        cfg.replace("https://taksz.github.io/radar-vagas/", "https://exemplo.org/radar/"),
        encoding="utf-8")
    assert executar(raiz, None, agora=AGORA, adaptadores=ADAPTADORES_OK).codigo == 0
    assert ler(raiz)["pagina"] == "https://exemplo.org/radar/"
    assert "](https://exemplo.org/radar/)" in (raiz / "README.md").read_text(encoding="utf-8")
