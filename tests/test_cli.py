import json
import shutil
from pathlib import Path

import pytest

import cli
from test_coleta import ADAPTADORES_OK, AGORA, RAIZ_REPO


class ClienteProibido:
    def get_json(self, *a, **k):
        raise AssertionError("não deveria usar a rede")


@pytest.fixture
def raiz(tmp_path):
    shutil.copy(RAIZ_REPO / "config.yml", tmp_path / "config.yml")
    shutil.copy(RAIZ_REPO / "README.md", tmp_path / "README.md")
    (tmp_path / "docs" / "dados").mkdir(parents=True)
    (tmp_path / "docs" / "dados" / "vagas.json").write_text(
        json.dumps({"versao": 1, "atualizado_em": None, "desde": None, "pagina": "x",
                    "fontes": {}, "vagas": []}), encoding="utf-8")
    return tmp_path


def test_cli_coletar_grava_mensagem(raiz, tmp_path):
    arq = tmp_path / "msg.txt"
    codigo = cli.main(["coletar", "--mensagem", str(arq)], raiz=raiz, cliente=ClienteProibido(),
                      agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert codigo == 0
    assert arq.read_text(encoding="utf-8") == "vagas 04/12: primeira coleta (4 abertas)\n"


def test_cli_coletar_seco(raiz):
    antes = (raiz / "docs" / "dados" / "vagas.json").read_bytes()
    codigo = cli.main(["coletar", "--seco"], raiz=raiz, cliente=ClienteProibido(),
                      agora=AGORA, adaptadores=ADAPTADORES_OK)
    assert codigo == 0
    assert (raiz / "docs" / "dados" / "vagas.json").read_bytes() == antes


def test_cli_readme_e_mensagem_sem_rede(raiz, capsys):
    cli.main(["coletar"], raiz=raiz, cliente=ClienteProibido(), agora=AGORA, adaptadores=ADAPTADORES_OK)
    (raiz / "README.md").write_text(
        "a\n<!-- VAGAS:INICIO -->\nvelho\n<!-- VAGAS:FIM -->\nb\n", encoding="utf-8")
    capsys.readouterr()
    assert cli.main(["readme"], raiz=raiz, cliente=ClienteProibido()) == 0
    texto = (raiz / "README.md").read_text(encoding="utf-8")
    assert "velho" not in texto and "Primeira coleta" in texto and texto.startswith("a\n")
    assert cli.main(["mensagem"], raiz=raiz, cliente=ClienteProibido()) == 0
    assert capsys.readouterr().out.strip() == "vagas 04/12: primeira coleta (4 abertas)"


def test_cli_readme_sem_historico_codigo_2(raiz, capsys):
    assert cli.main(["readme"], raiz=raiz) == 2
    assert "coleta" in capsys.readouterr().err


def test_cli_mensagem_arquivo(raiz, tmp_path):
    cli.main(["coletar"], raiz=raiz, cliente=ClienteProibido(), agora=AGORA, adaptadores=ADAPTADORES_OK)
    arq = tmp_path / "m.txt"
    assert cli.main(["mensagem", "--mensagem", str(arq)], raiz=raiz) == 0
    assert arq.read_text(encoding="utf-8").startswith("vagas 04/12:")


def test_cli_config_invalido_codigo_2(raiz):
    (raiz / "config.yml").write_text("fontes: 3\n", encoding="utf-8")
    assert cli.main(["readme"], raiz=raiz) == 2
    assert cli.main(["coletar"], raiz=raiz, cliente=ClienteProibido(), adaptadores=ADAPTADORES_OK) == 2


def test_cli_excecao_inesperada_traceback_e_codigo_2(raiz, capsys):
    (raiz / "docs" / "dados" / "vagas.json").write_text(
        json.dumps({"versao": 1, "atualizado_em": None, "desde": None, "pagina": "x",
                    "fontes": {}, "vagas": [{"id": "gupy:999", "fonte": "gupy", "titulo": "t",
                                             "empresa": None, "cidade": None, "uf": None,
                                             "modelo": None, "nivel": "estagio", "areas": [],
                                             "link": "https://x", "publicada_em": None,
                                             "prazo": 5}]}), encoding="utf-8")
    codigo = cli.main(["coletar"], raiz=raiz, cliente=ClienteProibido(), agora=AGORA,
                      adaptadores=ADAPTADORES_OK)
    assert codigo == 2
    err = capsys.readouterr().err
    assert "Traceback" in err and "TypeError" in err

