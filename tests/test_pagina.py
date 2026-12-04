import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"


def ler(nome: str) -> str:
    return (DOCS / nome).read_text(encoding="utf-8")


def test_app_js_sem_innerhtml():
    codigo = ler("app.js")
    assert "innerHTML" not in codigo
    assert "insertAdjacentHTML" not in codigo
    assert "outerHTML" not in codigo
    assert "document.write" not in codigo


def test_app_js_tem_funcoes_puras_no_topo():
    codigo = ler("app.js")
    for nome in ("filtrar", "lerEstadoDaUrl", "escreverEstadoNaUrl", "ehLinkSeguro"):
        assert re.search(rf"function {nome}\(", codigo), nome


def test_index_lang_e_aria_live():
    html = ler("index.html")
    assert 'lang="pt-BR"' in html
    assert 'aria-live="polite"' in html


def test_sem_requisicoes_externas():
    html = ler("index.html")
    css = ler("style.css")
    # Nada carregado de fora: scripts, imagens, folhas de estilo, fontes.
    assert not re.search(r"""src\s*=\s*["']?\s*https?://""", html, re.I)
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        assert not re.search(r"""href\s*=\s*["']?\s*https?://""", tag, re.I), tag
    assert "@import" not in css
    assert not re.search(r"url\(\s*[\"']?\s*https?://", css, re.I)
    assert not re.search(r"url\(\s*[\"']?\s*https?://", html, re.I)
    # O único endereço externo permitido é o link "Código no GitHub" (e âncoras do mesmo repositório).
    externos = re.findall(r"https?://[^\s\"'<>)]+", html + css)
    assert externos, "esperava o link para o código no GitHub"
    assert all(u.startswith("https://github.com/taksz/radar-vagas") for u in externos), externos


def test_fixture_de_exemplo_tem_casos_de_borda():
    dados = json.loads(
        (RAIZ / "tests" / "fixtures" / "vagas_exemplo.json").read_text(encoding="utf-8")
    )
    assert {"versao", "atualizado_em", "desde", "pagina", "fontes", "vagas"} <= set(dados)
    vagas = dados["vagas"]
    assert len(vagas) >= 12
    assert any("<script>" in v["titulo"] for v in vagas)
    assert any(v["encerrada_em"] for v in vagas)
    assert {v["nivel"] for v in vagas} >= {"estagio", "trainee", "junior"}
    assert {v["modelo"] for v in vagas} >= {"remoto", "hibrido", "presencial"}
    assert len({v["uf"] for v in vagas}) >= 4


def rodar_node(script: str) -> str:
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("node não está disponível")
    saida = subprocess.run(
        [node, "-e", script],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return saida.stdout.strip()


def test_rotulos_nao_leem_o_prototipo():
    saida = rodar_node(
        'const a = require("./docs/app.js");'
        'console.log(JSON.stringify(['
        'a.rotulo("nivel", "constructor"), a.rotulo("modelo", "toString"),'
        'a.rotulo("area", "__proto__"), a.rotulo("nivel", "estagio"), a.rotulo("area", "ti")]));'
    )
    assert json.loads(saida) == [
        "Nível não informado",
        "Modelo não informado",
        "__proto__",
        "Estágio",
        "TI",
    ]


def test_fontes_desativadas_aparecem_no_cabecalho():
    saida = rodar_node(
        'const a = require("./docs/app.js");'
        'console.log(JSON.stringify(a.listarFontes({'
        '"gupy": {"status": "ok"}, "frontendbr": {"status": "desativada"},'
        '"backend-br": {"status": "falhou", "erro": "HTTP 503"}})));'
    )
    assert json.loads(saida) == [
        {"nome": "backend-br", "status": "falhou", "classe": "fonte-falhou", "erro": "HTTP 503"},
        {"nome": "frontendbr", "status": "desativada", "classe": "fonte-outra", "erro": None},
        {"nome": "gupy", "status": "ok", "classe": "fonte-ok", "erro": None},
    ]


def test_selo_nova_some_na_primeira_coleta():
    saida = rodar_node(
        'const a = require("./docs/app.js");'
        'const desde = "2026-12-04";'
        'console.log(JSON.stringify(['
        'a.ehNova({vista_em: "2026-12-04"}, "2026-12-04", desde),'
        'a.ehNova({vista_em: "2026-12-04"}, "2026-12-05", desde),'
        'a.ehNova({vista_em: "2026-12-05"}, "2026-12-05", desde),'
        'a.ehNova({vista_em: "2026-12-05", encerrada_em: "2026-12-05"}, "2026-12-05", desde),'
        'a.ehNova({vista_em: "2026-12-04"}, "2026-12-04", null)]));'
    )
    assert json.loads(saida) == [False, False, True, False, True]


def test_selo_nova_em_maiusculas_pelo_css():
    css = ler("style.css")
    bloco = re.search(r"\.selo-nova\s*\{([^}]*)\}", css).group(1)
    assert "text-transform: uppercase" in bloco


def test_data_curta_mostra_ano_so_fora_do_ano_corrente():
    saida = rodar_node(
        'const a = require("./docs/app.js");'
        'console.log(JSON.stringify(['
        'a.formatarDataCurta("2026-12-20", "2026-12-04"),'
        'a.formatarDataCurta("2027-04-29", "2026-12-04"),'
        'a.formatarDataCurta("2026-12-30", "2027-01-02"),'
        'a.formatarDataCurta("2027-04-29", ""),'
        'a.formatarDataCurta(null, "2026-12-04")]));'
    )
    assert json.loads(saida) == ["20/12", "29/04/2027", "30/12/2026", "29/04", ""]
