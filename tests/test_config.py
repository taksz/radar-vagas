from pathlib import Path

import pytest

from config import Config, ErroDeConfig, carregar

RAIZ = Path(__file__).resolve().parent.parent

BASE = """
pagina: https://exemplo.github.io/radar/
fontes:
{fontes}
filtros:
  niveis: [estagio]
  aceitar_nivel_nao_informado: false
  excluir_titulos: [senior]
  areas:
    dados: [dados]
"""


def _escrever(tmp_path, texto):
    caminho = tmp_path / "config.yml"
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def _com_fontes(fontes: str) -> str:
    return BASE.format(fontes=fontes)


def test_carregar_config_do_repo():
    cfg = carregar(RAIZ / "config.yml")
    assert isinstance(cfg, Config)
    assert len(cfg.fontes) == 6
    assert [f.nome for f in cfg.fontes if f.ativa] == ["gupy", "backend-br", "qa-brasil"]
    assert cfg.filtros.niveis == ["estagio", "trainee", "junior"]
    assert cfg.ausencias_para_encerrar == 3
    assert cfg.falhas_para_alertar == 3
    assert cfg.max_novas == 15
    gupy = cfg.fontes[0]
    assert gupy.tipo == "gupy" and gupy.por_pagina == 100 and gupy.max_paginas == 2
    assert cfg.fontes[1].repo == "backend-br/vagas"


@pytest.mark.parametrize(
    "texto, trecho",
    [
        ("pagina: x\nfiltros: {niveis: [estagio], excluir_titulos: [], areas: {dados: [dados]}}\n", "fontes"),
        (_com_fontes("  a: {tipo: xyz}"), "xyz"),
        (_com_fontes("  a: {tipo: gupy}"), "termos"),
        (_com_fontes("  a: {tipo: github_issues}"), "repo"),
        ("fontes: [a: b\n  : :", "YAML"),
        (_com_fontes("  a: {tipo: gupy, termos: [x], por_pagina: abc}"), "por_pagina"),
        (BASE.format(fontes="  a: {tipo: github_issues, repo: x/y}").replace("niveis: [estagio]", "niveis: [pleno]"), "pleno"),
    ],
)
def test_config_erros(tmp_path, texto, trecho):
    with pytest.raises(ErroDeConfig) as erro:
        carregar(_escrever(tmp_path, texto))
    assert trecho in str(erro.value)


def test_config_arquivo_inexistente(tmp_path):
    with pytest.raises(ErroDeConfig):
        carregar(tmp_path / "nao-existe.yml")


def test_config_override_por_fonte(tmp_path):
    cfg = carregar(_escrever(tmp_path, _com_fontes(
        "  a: {tipo: github_issues, repo: x/y, aceitar_nivel_nao_informado: true}\n"
        "  b: {tipo: github_issues, repo: x/z}")))
    assert cfg.fontes[0].aceitar_nivel_nao_informado is True
    assert cfg.fontes[1].aceitar_nivel_nao_informado is None
    assert cfg.fontes[1].ativa is True


def test_config_defaults_de_historico_e_readme(tmp_path):
    cfg = carregar(_escrever(tmp_path, _com_fontes("  a: {tipo: github_issues, repo: x/y}")))
    assert (cfg.ausencias_para_encerrar, cfg.falhas_para_alertar, cfg.max_novas) == (3, 3, 15)


def _gupy(extra: str) -> str:
    return _com_fontes("  g:\n    tipo: gupy\n    termos: [a]\n" + extra)


def test_config_focos_do_repo():
    cfg = carregar(RAIZ / "config.yml")
    g = next(f for f in cfg.fontes if f.tipo == "gupy")
    assert g.termos_focados == ["estagio", "junior", "trainee"]
    assert g.focos == [{"workplaceType": "remote"}, {"state": "Distrito Federal"}]


@pytest.mark.parametrize("foco", ["{cidade: X}", "{state: ''}", "{state: 3}", "[a]"])
def test_config_foco_chave_invalida(tmp_path, foco):
    with pytest.raises(ErroDeConfig) as erro:
        carregar(_escrever(tmp_path, _gupy(f"    focos:\n      - {foco}\n")))
    if "cidade" in foco:
        assert "cidade" in str(erro.value)


def test_config_focos_sem_termos_usa_padrao(tmp_path):
    cfg = carregar(_escrever(tmp_path, _gupy("    focos:\n      - {workplaceType: remote}\n")))
    assert cfg.fontes[0].termos_focados == ["estagio", "junior", "trainee"]
    assert cfg.fontes[0].focos == [{"workplaceType": "remote"}]


def test_config_termos_focados_sem_focos(tmp_path):
    cfg = carregar(_escrever(tmp_path, _gupy("    termos_focados: [x]\n")))
    assert cfg.fontes[0].termos_focados == ["x"]
    assert cfg.fontes[0].focos == []
