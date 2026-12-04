import json
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def test_vagas_json_valido():
    dados = json.loads((RAIZ / "docs" / "dados" / "vagas.json").read_text(encoding="utf-8"))
    assert set(dados) == {"versao", "atualizado_em", "desde", "pagina", "fontes", "vagas"}
    assert isinstance(dados["vagas"], list)
    assert dados["versao"] == 1


def test_readme_tem_marcadores():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    assert "<!-- VAGAS:INICIO -->" in texto
    assert "<!-- VAGAS:FIM -->" in texto
    assert texto.index("<!-- VAGAS:INICIO -->") < texto.index("<!-- VAGAS:FIM -->")


def test_config_yml_carrega():
    config = yaml.safe_load((RAIZ / "config.yml").read_text(encoding="utf-8"))
    assert isinstance(config, dict)
    for chave in ("fontes", "filtros", "historico", "readme"):
        assert chave in config
