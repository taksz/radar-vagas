"""Orquestra uma coleta: fontes, classificação, histórico, README e mensagem."""
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import classificar
import commit
import filtrar
import historico
import readme
import resumo as resumo_mod
from config import ConfigFonte, ErroDeConfig, Filtros, carregar
from fontes import ADAPTADORES
from fontes.base import ResultadoFonte
from historico import ErroDeHistorico
from modelo import Vaga
from normalizar import FUSO
from readme import ErroDeReadme
from resumo import Resumo

ERRO_MAX = 200


@dataclass
class Execucao:
    codigo: int
    resumo: Resumo | None
    mensagem: str | None
    erro: str | None = None


def processar_fonte(cliente, fonte: ConfigFonte, filtros: Filtros, adaptador) -> ResultadoFonte:
    candidatas = adaptador(cliente, fonte)
    vagas = []
    for c in candidatas:
        nivel = classificar.nivel(c, filtros.excluir_titulos)
        if nivel is None:
            continue
        areas = classificar.areas(c, filtros.areas)
        if not filtrar.passa(nivel, areas, filtros, fonte):
            continue
        vagas.append(Vaga(
            id=f"{fonte.nome}:{c.id_original}", fonte=fonte.nome, titulo=c.titulo,
            empresa=c.empresa, cidade=c.cidade, uf=c.uf, modelo=c.modelo, nivel=nivel,
            areas=areas, link=c.link, publicada_em=c.publicada_em, prazo=c.prazo))
    return ResultadoFonte(nome=fonte.nome, status="ok", vagas=vagas, coletadas=len(candidatas))


def _falha(erro: Exception) -> Execucao:
    return Execucao(codigo=2, resumo=None, mensagem=None, erro=str(erro))


def _avisar(texto: str) -> None:
    prefixo = "::warning::" if os.environ.get("GITHUB_ACTIONS") else "aviso: "
    print(f"{prefixo}{texto}")


def executar(raiz: Path, cliente, seco: bool = False, agora: datetime | None = None,
             adaptadores: dict | None = None) -> Execucao:
    raiz = Path(raiz)
    adaptadores = ADAPTADORES if adaptadores is None else adaptadores
    agora = (agora or datetime.now(FUSO)).astimezone(FUSO)
    hoje = agora.date().isoformat()
    caminho_json = raiz / "docs" / "dados" / "vagas.json"
    caminho_readme = raiz / "README.md"
    try:
        config = carregar(raiz / "config.yml")
        hist = historico.carregar(caminho_json)
        readme.verificar(caminho_readme)
    except (ErroDeConfig, ErroDeHistorico, ErroDeReadme) as e:
        return _falha(e)
    hist.pagina = config.pagina

    resultados = []
    for fonte in config.fontes:
        if not fonte.ativa:
            resultados.append(ResultadoFonte(nome=fonte.nome, status="desativada"))
            continue
        try:
            resultados.append(processar_fonte(cliente, fonte, config.filtros, adaptadores[fonte.tipo]))
        except Exception as e:  # uma fonte quebrada não derruba as outras
            resultados.append(ResultadoFonte(nome=fonte.nome, status="falhou",
                                             erro=str(e)[:ERRO_MAX]))

    historico.mesclar(hist, resultados, hoje, agora.isoformat(timespec="seconds"),
                      config.ausencias_para_encerrar)
    resumo = resumo_mod.calcular(hist, hoje)
    mensagem = commit.mensagem(resumo)
    bloco = readme.gerar_bloco(hist, resumo, config.max_novas)
    if not seco:
        try:
            historico.salvar(hist, caminho_json)
            readme.atualizar(caminho_readme, bloco)
        except (OSError, ErroDeReadme) as e:
            return _falha(e)

    ativas = [r for r in resultados if r.status != "desativada"]
    for r in ativas:
        if r.status == "falhou":
            _avisar(f"fonte {r.nome} falhou: {r.erro}")
    todas_falharam = bool(ativas) and all(r.status == "falhou" for r in ativas)
    alerta = any((hist.fontes[r.nome].get("falhas_seguidas") or 0) >= config.falhas_para_alertar
                 for r in ativas)
    print(f"Abertas: {resumo.abertas} | novas: {len(resumo.novas)} | "
          f"encerradas hoje: {resumo.encerradas_hoje}"
          + (" | execução seca, nada gravado" if seco else ""))
    for nome, n in resumo.abertas_por_fonte.items():
        print(f"  {nome}: {n} abertas")
    print(mensagem)
    return Execucao(codigo=1 if (todas_falharam or alerta) else 0, resumo=resumo, mensagem=mensagem)
