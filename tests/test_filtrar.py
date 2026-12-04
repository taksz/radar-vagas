from src.config import ConfigFonte, Filtros
from src.filtrar import passa


def filtros(nao_informado=False):
    return Filtros(niveis=["estagio", "trainee", "junior"], aceitar_nivel_nao_informado=nao_informado,
                   excluir_titulos=[], areas={"dados": ["dados"]})


def fonte(override=None):
    return ConfigFonte(nome="f", tipo="github_issues", ativa=True, repo="a/b",
                       aceitar_nivel_nao_informado=override)


def test_filtro():
    assert passa("estagio", ["dados"], filtros(), fonte()) is True
    assert passa("nao_informado", ["dados"], filtros(False), fonte()) is False
    assert passa("nao_informado", ["dados"], filtros(False), fonte(True)) is True
    assert passa("nao_informado", ["dados"], filtros(True), fonte()) is True
    assert passa("nao_informado", ["dados"], filtros(True), fonte(False)) is False
    assert passa("estagio", [], filtros(), fonte()) is False
    assert passa("nao_informado", [], filtros(True), fonte()) is False


def test_nivel_fora_da_lista():
    f = filtros()
    f.niveis = ["estagio"]
    assert passa("junior", ["dados"], f, fonte()) is False
