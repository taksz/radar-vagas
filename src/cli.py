"""Linha de comando: coletar, readme, mensagem."""
import argparse
import sys
import traceback
from pathlib import Path

import coleta
import commit
import historico
import readme
import resumo as resumo_mod
from cliente_http import ClienteHttp
from config import ErroDeConfig, carregar
from historico import ErroDeHistorico
from readme import ErroDeReadme

RAIZ = Path(__file__).resolve().parent.parent


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="radar-vagas")
    sub = p.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("coletar", help="coleta as fontes e atualiza o histórico e o README")
    c.add_argument("--mensagem", metavar="ARQ", help="grava a mensagem do commit neste arquivo")
    c.add_argument("--seco", action="store_true", help="não grava nada")
    sub.add_parser("readme", help="regera o bloco do README a partir do histórico")
    m = sub.add_parser("mensagem", help="imprime a mensagem de commit do histórico")
    m.add_argument("--mensagem", metavar="ARQ", help="grava também neste arquivo")
    return p


def _gravar(caminho: str | None, texto: str) -> None:
    if caminho:
        with open(caminho, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto + "\n")


def _do_historico(raiz: Path):
    config = carregar(raiz / "config.yml")
    hist = historico.carregar(raiz / "docs" / "dados" / "vagas.json")
    resumo = resumo_mod.calcular(hist, resumo_mod.hoje_do_historico(hist))
    return config, hist, resumo


def main(argv: list[str] | None = None, raiz: Path | None = None, cliente=None,
         agora=None, adaptadores=None) -> int:
    args = _parser().parse_args(argv)
    raiz = Path(raiz) if raiz else RAIZ
    try:
        return _executar(args, raiz, cliente, agora, adaptadores)
    except Exception:  # erro inesperado: mostra o traceback e sai com 2, como os erros previstos
        traceback.print_exc()
        return 2


def _executar(args, raiz: Path, cliente, agora, adaptadores) -> int:
    if args.comando == "coletar":
        exec_ = coleta.executar(raiz, cliente or ClienteHttp(), seco=args.seco, agora=agora,
                                adaptadores=adaptadores)
        if exec_.erro:
            print(f"erro: {exec_.erro}", file=sys.stderr)
        elif exec_.mensagem:
            _gravar(args.mensagem, exec_.mensagem)
        return exec_.codigo
    try:
        config, hist, resumo = _do_historico(raiz)
        if args.comando == "readme":
            bloco = readme.gerar_bloco(hist, resumo, config.max_novas)
            readme.atualizar(raiz / "README.md", bloco)
        else:
            texto = commit.mensagem(resumo)
            print(texto)
            _gravar(args.mensagem, texto)
    except (ErroDeConfig, ErroDeHistorico, ErroDeReadme, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")
    sys.exit(main())
