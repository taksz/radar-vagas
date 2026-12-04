"""Leitura e validação do config.yml."""
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from modelo import NIVEIS

TIPOS_DE_FONTE = ("gupy", "github_issues")
CHAVES_DE_FOCO = ("workplaceType", "state")
TERMOS_FOCADOS_PADRAO = ("estagio", "junior", "trainee")


class ErroDeConfig(Exception):
    """Config ausente ou inválido; a mensagem diz qual chave está errada."""


@dataclass
class ConfigFonte:
    nome: str
    tipo: str
    ativa: bool
    termos: list[str] = field(default_factory=list)
    por_pagina: int = 100
    max_paginas: int = 2
    termos_focados: list[str] = field(default_factory=list)
    focos: list[dict[str, str]] = field(default_factory=list)
    repo: str | None = None
    aceitar_nivel_nao_informado: bool | None = None  # None = usa o global


@dataclass
class Filtros:
    niveis: list[str]
    aceitar_nivel_nao_informado: bool
    excluir_titulos: list[str]
    areas: dict[str, list[str]]


@dataclass
class Config:
    pagina: str
    fontes: list[ConfigFonte]
    filtros: Filtros
    ausencias_para_encerrar: int
    falhas_para_alertar: int
    max_novas: int


def _dicionario(valor, chave: str) -> dict:
    if not isinstance(valor, dict):
        raise ErroDeConfig(f"'{chave}' deve ser um mapeamento, veio: {valor!r}")
    return valor


def _lista_de_textos(valor, chave: str) -> list[str]:
    if not isinstance(valor, list) or not all(isinstance(v, str) for v in valor):
        raise ErroDeConfig(f"'{chave}' deve ser uma lista de textos, veio: {valor!r}")
    return valor


def _inteiro(valor, chave: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ErroDeConfig(f"'{chave}' deve ser um inteiro positivo, veio: {valor!r}")
    return valor


def _booleano(valor, chave: str) -> bool:
    if not isinstance(valor, bool):
        raise ErroDeConfig(f"'{chave}' deve ser true ou false, veio: {valor!r}")
    return valor


def _focos(valor, chave: str) -> list[dict[str, str]]:
    if not isinstance(valor, list):
        raise ErroDeConfig(f"'{chave}' deve ser uma lista, veio: {valor!r}")
    focos = []
    for i, foco in enumerate(valor):
        foco = _dicionario(foco, f"{chave}[{i}]")
        for k, v in foco.items():
            if k not in CHAVES_DE_FOCO:
                raise ErroDeConfig(
                    f"'{chave}[{i}]' tem chave inválida: {k!r} (use {', '.join(CHAVES_DE_FOCO)})")
            if not isinstance(v, str) or not v.strip():
                raise ErroDeConfig(f"'{chave}[{i}].{k}' deve ser um texto não vazio, veio: {v!r}")
        focos.append(dict(foco))
    return focos


def _fonte(nome: str, bruto) -> ConfigFonte:
    chave = f"fontes.{nome}"
    dados = _dicionario(bruto, chave)
    tipo = dados.get("tipo")
    if tipo not in TIPOS_DE_FONTE:
        raise ErroDeConfig(
            f"'{chave}.tipo' inválido: {tipo!r} (use um de {', '.join(TIPOS_DE_FONTE)})")
    fonte = ConfigFonte(nome=str(nome), tipo=tipo, ativa=_booleano(dados.get("ativa", True), f"{chave}.ativa"))
    if tipo == "gupy":
        termos = dados.get("termos")
        if not termos:
            raise ErroDeConfig(f"'{chave}.termos' é obrigatório para fonte do tipo gupy")
        fonte.termos = _lista_de_textos(termos, f"{chave}.termos")
        if dados.get("focos") is not None:
            fonte.focos = _focos(dados["focos"], f"{chave}.focos")
            fonte.termos_focados = list(TERMOS_FOCADOS_PADRAO)
        if dados.get("termos_focados") is not None:
            fonte.termos_focados = _lista_de_textos(dados["termos_focados"], f"{chave}.termos_focados")
    else:
        repo = dados.get("repo")
        if not isinstance(repo, str) or not repo.strip():
            raise ErroDeConfig(f"'{chave}.repo' é obrigatório para fonte do tipo github_issues")
        fonte.repo = repo
    fonte.por_pagina = _inteiro(dados.get("por_pagina", 100), f"{chave}.por_pagina")
    fonte.max_paginas = _inteiro(dados.get("max_paginas", 2), f"{chave}.max_paginas")
    if dados.get("aceitar_nivel_nao_informado") is not None:
        fonte.aceitar_nivel_nao_informado = _booleano(
            dados["aceitar_nivel_nao_informado"], f"{chave}.aceitar_nivel_nao_informado")
    return fonte


def _filtros(bruto) -> Filtros:
    dados = _dicionario(bruto, "filtros")
    niveis = _lista_de_textos(dados.get("niveis"), "filtros.niveis")
    for n in niveis:
        if n not in NIVEIS:
            raise ErroDeConfig(f"'filtros.niveis' tem nível inválido: {n!r} (use {', '.join(NIVEIS)})")
    areas_brutas = _dicionario(dados.get("areas"), "filtros.areas")
    areas = {str(k): _lista_de_textos(v, f"filtros.areas.{k}") for k, v in areas_brutas.items()}
    return Filtros(
        niveis=niveis,
        aceitar_nivel_nao_informado=_booleano(
            dados.get("aceitar_nivel_nao_informado", False), "filtros.aceitar_nivel_nao_informado"),
        excluir_titulos=_lista_de_textos(dados.get("excluir_titulos", []), "filtros.excluir_titulos"),
        areas=areas,
    )


def carregar(caminho: Path) -> Config:
    try:
        texto = Path(caminho).read_text(encoding="utf-8")
    except OSError as erro:
        raise ErroDeConfig(f"não foi possível ler {caminho}: {erro}") from erro
    try:
        dados = yaml.safe_load(texto)
    except yaml.YAMLError as erro:
        raise ErroDeConfig(f"YAML inválido em {caminho}: {erro}") from erro
    dados = _dicionario(dados, "raiz do config")

    pagina = dados.get("pagina")
    if not isinstance(pagina, str) or not pagina.strip():
        raise ErroDeConfig("'pagina' é obrigatória")
    brutas = dados.get("fontes")
    if not brutas:
        raise ErroDeConfig("'fontes' é obrigatória e não pode estar vazia")
    fontes = [_fonte(nome, v) for nome, v in _dicionario(brutas, "fontes").items()]

    historico = _dicionario(dados.get("historico") or {}, "historico")
    readme = _dicionario(dados.get("readme") or {}, "readme")
    return Config(
        pagina=pagina,
        fontes=fontes,
        filtros=_filtros(dados.get("filtros")),
        ausencias_para_encerrar=_inteiro(historico.get("ausencias_para_encerrar", 3), "historico.ausencias_para_encerrar"),
        falhas_para_alertar=_inteiro(historico.get("falhas_para_alertar", 3), "historico.falhas_para_alertar"),
        max_novas=_inteiro(readme.get("max_novas", 15), "readme.max_novas"),
    )
