"""Bloco automático do README, entre marcadores."""
import re
from pathlib import Path

from historico import Historico
from normalizar import FUSO
from resumo import Resumo

INICIO = "<!-- VAGAS:INICIO -->"
FIM = "<!-- VAGAS:FIM -->"
ERRO_MAX = 80


class ErroDeReadme(Exception):
    """README sem os marcadores do bloco automático."""


def _celula(texto: str | None) -> str:
    """Texto de fonte externa numa célula: sem quebra de linha, HTML, links nem imagens."""
    if not texto:
        return "—"
    t = re.sub(r"\s+", " ", str(texto)).strip()
    t = t.replace("\\", "\\\\").replace("|", "\\|")
    t = t.replace("<", "&lt;").replace(">", "&gt;")
    return t.replace("[", "\\[").replace("]", "\\]").replace("!", "\\!")


def _dia(iso: str | None) -> str:
    if not iso:
        return "—"
    _, m, d = iso.split("-")
    return f"{d}/{m}"


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _topo(hist: Historico, resumo: Resumo) -> str:
    from datetime import datetime
    quando = datetime.fromisoformat(hist.atualizado_em).astimezone(FUSO)
    abertas = _plural(resumo.abertas, "vaga aberta", "vagas abertas")
    return (f"Atualizado em {quando:%d/%m/%Y} às {quando:%H:%M} · {abertas} · "
            f"[ver todas na página]({hist.pagina})")


def _local(v) -> str:
    partes = [p for p in (v.cidade, v.uf) if p]
    return "/".join(partes) if partes else "—"


def _novas(hist: Historico, resumo: Resumo, max_novas: int) -> list[str]:
    if resumo.primeira_coleta:
        abertas = _plural(resumo.abertas, "vaga aberta", "vagas abertas")
        return [f"Primeira coleta: {abertas} — veja todas na página."]
    linhas = [f"**Novas hoje ({len(resumo.novas)}):**", ""]
    if not resumo.novas:
        return [linhas[0], "", "Nenhuma vaga nova hoje."]
    linhas += ["| Vaga | Empresa | Local | Modelo | Nível | Fonte |",
               "|---|---|---|---|---|---|"]
    for v in resumo.novas[:max_novas]:
        titulo = _celula(v.titulo)
        linhas.append(
            f"| [{titulo}]({v.link}) | {_celula(v.empresa)} | {_celula(_local(v))} | "
            f"{_celula(v.modelo)} | {_celula(v.nivel)} | {_celula(v.fonte)} |")
    resto = len(resumo.novas) - max_novas
    if resto > 0:
        linhas += ["", f"e mais {resto} na página"]
    return linhas


def gerar_bloco(hist: Historico, resumo: Resumo, max_novas: int) -> str:
    linhas = [INICIO, "", _topo(hist, resumo), ""]
    linhas += _novas(hist, resumo, max_novas)
    linhas += ["", "**Últimos 7 dias:**", "", "| Dia | Novas | Encerradas |", "|---|---|---|"]
    for dia, n, e in resumo.ultimos_7:
        if dia == hist.desde:  # a primeira coleta é a linha de base, não "N novas"
            linhas.append(f"| {_dia(dia)} | linha de base | — |")
        else:
            linhas.append(f"| {_dia(dia)} | {n} | {e} |")
    linhas += ["", "**Fontes:**", "",
               "| Fonte | Status | Abertas | Coletadas hoje | Última coleta OK |",
               "|---|---|---|---|---|"]
    for nome in sorted(hist.fontes):
        f = hist.fontes[nome]
        status = f.get("status") or "—"
        if status == "falhou" and f.get("erro"):
            status = f"falhou: {str(f['erro'])[:ERRO_MAX]}"
        linhas.append(
            f"| {_celula(nome)} | {_celula(status)} | {resumo.abertas_por_fonte.get(nome, 0)} | "
            f"{f.get('coletadas') or 0} | {_dia(f.get('ultima_ok'))} |")
    linhas += ["", FIM]
    return "\n".join(linhas)


def _posicoes(texto: str, caminho: Path) -> tuple[int, int]:
    i = texto.find(INICIO)
    j = texto.find(FIM)
    if i == -1 or j == -1 or j < i or texto.count(INICIO) != 1 or texto.count(FIM) != 1:
        raise ErroDeReadme(f"Marcadores {INICIO} e {FIM} não encontrados em {caminho}.")
    return i, j


def verificar(caminho: Path) -> None:
    """Levanta ErroDeReadme se o README não tem o par de marcadores."""
    caminho = Path(caminho)
    _posicoes(caminho.read_text(encoding="utf-8"), caminho)


def atualizar(caminho: Path, bloco: str) -> None:
    caminho = Path(caminho)
    texto = caminho.read_text(encoding="utf-8")
    i, j = _posicoes(texto, caminho)
    novo = texto[:i] + bloco + texto[j + len(FIM):]
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(novo)
