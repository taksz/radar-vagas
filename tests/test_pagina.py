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
