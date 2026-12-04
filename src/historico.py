"""Histórico de vagas: leitura, mesclagem diária e gravação de vagas.json."""
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from fontes.base import ResultadoFonte
from modelo import Vaga

PAGINA_PADRAO = "https://taksz.github.io/radar-vagas/"
CAMPOS_FONTE = ("status", "coletadas", "erro", "ultima_ok", "falhas_seguidas")
CAMPOS_DESCRITIVOS = (
    "titulo", "empresa", "cidade", "uf", "modelo", "nivel",
    "areas", "link", "publicada_em", "prazo",
)


class ErroDeHistorico(Exception):
    """O arquivo de histórico existe, mas está corrompido ou fora do formato."""


@dataclass
class Historico:
    versao: int = 1
    atualizado_em: str | None = None
    desde: str | None = None
    pagina: str = PAGINA_PADRAO
    fontes: dict[str, dict] = field(default_factory=dict)
    vagas: dict[str, Vaga] = field(default_factory=dict)


def carregar(caminho: Path) -> Historico:
    caminho = Path(caminho)
    if not caminho.exists():
        return Historico()
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        raise ErroDeHistorico(f"Histórico ilegível em {caminho}: {e}") from e
    if not isinstance(dados, dict):
        raise ErroDeHistorico("Histórico inválido: o topo do JSON deve ser um objeto.")
    fontes = dados.get("fontes", {})
    vagas = dados.get("vagas", [])
    if not isinstance(fontes, dict) or not all(
        isinstance(k, str) and isinstance(v, dict) for k, v in fontes.items()
    ):
        raise ErroDeHistorico("Histórico inválido: 'fontes' deve ser um objeto de objetos.")
    if not isinstance(vagas, list):
        raise ErroDeHistorico("Histórico inválido: 'vagas' deve ser uma lista.")
    resultado: dict[str, Vaga] = {}
    for item in vagas:
        if not isinstance(item, dict):
            raise ErroDeHistorico("Histórico inválido: cada vaga deve ser um objeto.")
        try:
            v = Vaga.de_dict(item)
        except TypeError as e:
            raise ErroDeHistorico(f"Histórico inválido: vaga malformada ({e}).") from e
        resultado[v.id] = v
    return Historico(
        versao=dados.get("versao", 1),
        atualizado_em=dados.get("atualizado_em"),
        desde=dados.get("desde"),
        pagina=dados.get("pagina", PAGINA_PADRAO),
        fontes={k: {c: v.get(c) for c in CAMPOS_FONTE} for k, v in fontes.items()},
        vagas=resultado,
    )


def _entrada_fonte(hist: Historico, nome: str) -> dict:
    anterior = hist.fontes.get(nome, {})
    return {
        "ultima_ok": anterior.get("ultima_ok"),
        "falhas_seguidas": anterior.get("falhas_seguidas") or 0,
    }


def prazo_vencido(v: Vaga, dia: str) -> bool:
    return bool(v.prazo) and v.prazo < dia


def _mesclar_ok(hist: Historico, r: ResultadoFonte, hoje: str, limite: int) -> None:
    encontrados: set[str] = set()
    for v in r.vagas:
        if v.id in encontrados:
            continue
        encontrados.add(v.id)
        atual = hist.vagas.get(v.id)
        if atual is None:
            # Vaga que já chega vencida entra encerrada no mesmo dia (não conta como nova).
            v.vista_em = hoje
            v.ausencias = 0
            v.encerrada_em = hoje if prazo_vencido(v, hoje) else None
            hist.vagas[v.id] = v
            continue
        for campo in CAMPOS_DESCRITIVOS:
            setattr(atual, campo, getattr(v, campo))
        if atual.encerrada_em and prazo_vencido(atual, hoje):
            # A fonte ainda lista a vaga, mas o prazo venceu: segue encerrada na data original.
            continue
        atual.ausencias = 0
        atual.encerrada_em = None
    for v in hist.vagas.values():
        if v.fonte != r.nome or v.id in encontrados or v.encerrada_em:
            continue
        v.ausencias += 1
        if v.ausencias >= limite:
            v.encerrada_em = hoje


def mesclar(hist: Historico, resultados: list[ResultadoFonte], hoje: str,
            agora_iso: str, ausencias_para_encerrar: int) -> None:
    for r in resultados:
        entrada = _entrada_fonte(hist, r.nome)
        if r.status == "ok":
            _mesclar_ok(hist, r, hoje, ausencias_para_encerrar)
            entrada.update(status="ok", coletadas=r.coletadas, erro=None,
                           ultima_ok=hoje, falhas_seguidas=0)
        elif r.status == "falhou":
            entrada.update(status="falhou", coletadas=0, erro=r.erro,
                           falhas_seguidas=entrada["falhas_seguidas"] + 1)
        else:
            entrada.update(status="desativada", coletadas=0, erro=None, falhas_seguidas=0)
        hist.fontes[r.nome] = {c: entrada[c] for c in CAMPOS_FONTE}
    vieram = {r.nome for r in resultados}
    for nome in hist.fontes:
        if nome not in vieram:
            # Fonte removida do config: aparece como desativada e as vagas ficam congeladas.
            hist.fontes[nome].update(status="desativada", coletadas=0, erro=None,
                                     falhas_seguidas=0)
    for v in hist.vagas.values():
        if not v.encerrada_em and prazo_vencido(v, hoje):
            v.encerrada_em = hoje
    hist.desde = hist.desde or hoje
    hist.atualizado_em = agora_iso


def salvar(hist: Historico, caminho: Path) -> None:
    caminho = Path(caminho)
    dados = {
        "versao": hist.versao,
        "atualizado_em": hist.atualizado_em,
        "desde": hist.desde,
        "pagina": hist.pagina,
        "fontes": {n: {c: hist.fontes[n].get(c) for c in CAMPOS_FONTE}
                   for n in sorted(hist.fontes)},
        "vagas": [hist.vagas[i].para_dict() for i in sorted(hist.vagas)],
    }
    texto = json.dumps(dados, ensure_ascii=False, indent=2) + "\n"
    fd, tmp = tempfile.mkstemp(dir=caminho.parent, prefix=caminho.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
        os.replace(tmp, caminho)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
