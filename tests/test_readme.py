import pytest

from historico import Historico
from readme import FIM, INICIO, ErroDeReadme, atualizar, gerar_bloco
from resumo import calcular
from test_resumo import hist, vaga


def bloco(vagas, max_novas=15, fontes=None, desde="2026-11-01"):
    h = hist(vagas, desde=desde, fontes=fontes)
    return gerar_bloco(h, calcular(h, "2026-12-04"), max_novas)


def test_bloco_escapa_texto_hostil():
    v = vaga("x")
    v.titulo = "Dev | Dados ]x[ \n<script>"
    v.empresa = "A|B\nC"
    texto = bloco([v])
    linha = next(l for l in texto.splitlines() if "https://x/x" in l)
    assert "\n" not in linha
    assert "<script>" not in texto
    celulas = linha.replace("\\|", "").split("|")
    assert len(celulas) == 8  # 6 colunas + bordas vazias
    assert "Dev \\| Dados \\]x\\[ " in linha


def test_bloco_limite_novas():
    texto = bloco([vaga(f"v{i:02d}") for i in range(20)], max_novas=15)
    assert texto.count("https://x/v") == 15
    assert "e mais 5 na página" in texto
    assert "Novas hoje (20)" in texto


def test_bloco_sem_novas():
    assert "Nenhuma vaga nova hoje." in bloco([vaga("a", vista_em="2026-11-02")])


def test_bloco_primeira_coleta():
    texto = bloco([vaga("a"), vaga("b")], desde="2026-12-04")
    assert "Primeira coleta: 2 vagas abertas — veja todas na página." in texto
    assert "https://x/a" not in texto
    assert "Nenhuma vaga nova" not in texto


def test_bloco_topo_e_7_dias():
    texto = bloco([vaga("a")])
    assert "Atualizado em 04/12/2026 às 08:17 · 1 vaga aberta · [ver todas na página](" in texto
    assert "| 04/12 | 1 | 0 |" in texto
    assert texto.startswith(INICIO) and texto.rstrip().endswith(FIM)


def test_bloco_fonte_falhou():
    fontes = {"gupy": {"status": "falhou", "erro": "HTTP 429 | limite", "coletadas": 0,
                       "ultima_ok": "2026-12-03"},
              "qa": {"status": "ok", "coletadas": 4, "ultima_ok": "2026-12-04"}}
    texto = bloco([vaga("a", fonte="qa")], fontes=fontes)
    linha = next(l for l in texto.splitlines() if l.startswith("| gupy"))
    assert "falhou" in linha and "HTTP 429 \\| limite" in linha and "03/12" in linha
    assert next(l for l in texto.splitlines() if l.startswith("| qa")).count("|") == 6


def test_atualizar_so_entre_marcadores(tmp_path):
    p = tmp_path / "README.md"
    antes, depois = "# Título\nPré ação\n", "\nRodapé\n"
    p.write_text(f"{antes}{INICIO}\nvelho\n{FIM}{depois}", encoding="utf-8", newline="\n")
    atualizar(p, f"{INICIO}\nnovo\n{FIM}")
    t = p.read_text(encoding="utf-8")
    assert t == f"{antes}{INICIO}\nnovo\n{FIM}{depois}"


def test_atualizar_sem_marcadores_erro(tmp_path):
    p = tmp_path / "README.md"
    p.write_text("# sem marcadores\n", encoding="utf-8", newline="\n")
    with pytest.raises(ErroDeReadme):
        atualizar(p, f"{INICIO}\nx\n{FIM}")
    assert p.read_text(encoding="utf-8") == "# sem marcadores\n"


def test_bloco_escapa_link_e_imagem_na_empresa():
    hostil = "![x](https://evil.example/p.png) [Clique](https://evil.example)"
    v = vaga("x")
    v.empresa = hostil
    v.titulo = "Estágio! [Remoto]"
    texto = bloco([v], fontes={"gupy": {"status": "falhou", "erro": "![e](https://evil.example)"}})
    linha = next(l for l in texto.splitlines() if "https://x/x" in l)
    assert r"\!\[x\](https://evil.example/p.png) \[Clique\](https://evil.example)" in linha
    assert r"[Estágio\! \[Remoto\]](https://x/x)" in linha
    sem_escapes = texto.replace(r"\[", "").replace(r"\]", "").replace(r"\!", "")
    assert "](https://evil.example" not in sem_escapes
    assert "![" not in sem_escapes


def test_bloco_7_dias_linha_de_base_na_primeira_coleta():
    vagas = [vaga("a", vista_em="2026-12-02"), vaga("b", vista_em="2026-12-02"),
             vaga("c", vista_em="2026-12-04")]
    h = hist(vagas, desde="2026-12-02")
    texto = gerar_bloco(h, calcular(h, "2026-12-04"), 15)
    assert "| 02/12 | linha de base | — |" in texto
    assert "| 02/12 | 2 |" not in texto
    assert "| 04/12 | 1 | 0 |" in texto
    h = hist([vaga("a"), vaga("b")], desde="2026-12-04")
    assert "| 04/12 | linha de base | — |" in gerar_bloco(h, calcular(h, "2026-12-04"), 15)
