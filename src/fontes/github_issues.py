"""Fonte de vagas publicadas como issues em repositórios do GitHub."""
import os
import re

from config import ConfigFonte
from fontes.base import ErroDeContrato
from modelo import Candidata
from normalizar import data_brasilia, modelo_por_labels_e_titulo, sem_acento, uf

URL = "https://api.github.com/repos/{repo}/issues"
_PARAMS = {"state": "open", "sort": "created", "direction": "desc", "per_page": 100}
_PREFIXO = re.compile(r"^\s*\[([^\]]*)\]")
_SEM_LOCAL = {"remoto", "remote", "hibrido", "presencial"}


def _local(conteudo: str) -> tuple[str | None, str | None]:
    conteudo = conteudo.strip()
    if not conteudo or sem_acento(conteudo) in _SEM_LOCAL:
        return None, None
    corte = max(conteudo.rfind("-"), conteudo.rfind("/"))
    if corte > 0:
        cidade = conteudo[:corte].strip() or None
        return cidade, uf(conteudo[corte + 1:], cidade)
    return conteudo, uf(conteudo, conteudo)


def extrair_local_e_empresa(titulo: str) -> tuple[str | None, str | None, str | None]:
    """Devolve (cidade, uf, empresa) a partir do título da issue."""
    cidade = estado = None
    resto = titulo or ""
    prefixo = _PREFIXO.match(resto)
    if prefixo:
        cidade, estado = _local(prefixo.group(1))
        resto = resto[prefixo.end():]
    empresa = None
    for achado in re.finditer(r"\s(?:na|@)\s+", resto, re.IGNORECASE):
        empresa = resto[achado.end():].strip() or None
    return cidade, estado, empresa


def _cabecalhos() -> dict[str, str]:
    cabecalhos = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    return cabecalhos


def _nomes_das_labels(labels) -> list[str]:
    nomes = []
    for label in labels or []:
        nome = label.get("name") if isinstance(label, dict) else label
        if isinstance(nome, str):
            nomes.append(nome)
    return nomes


def _converter(item) -> Candidata:
    if not isinstance(item, dict):
        raise ErroDeContrato("item inválido")
    for nome, tipo in (("number", int), ("title", str), ("html_url", str)):
        if item.get(nome) is None:
            raise ErroDeContrato(f"campo ausente: {nome}")
        if not isinstance(item[nome], tipo) or isinstance(item[nome], bool):
            raise ErroDeContrato(f"tipo inesperado: {nome}")
    titulo = item["title"].strip()
    labels = _nomes_das_labels(item.get("labels"))
    cidade, estado, empresa = extrair_local_e_empresa(titulo)
    criada = item.get("created_at")
    return Candidata(
        id_original=str(item["number"]),
        titulo=titulo,
        link=item["html_url"],
        empresa=empresa,
        cidade=cidade,
        uf=estado,
        modelo=modelo_por_labels_e_titulo(labels, titulo),
        publicada_em=data_brasilia(criada if isinstance(criada, str) else None),
        labels=labels,
    )


def coletar(cliente, fonte: ConfigFonte) -> list[Candidata]:
    resposta = cliente.get_json(URL.format(repo=fonte.repo), params=dict(_PARAMS), headers=_cabecalhos())
    if not isinstance(resposta, list):
        raise ErroDeContrato("resposta inesperada: esperava uma lista")
    return [_converter(i) for i in resposta if not (isinstance(i, dict) and "pull_request" in i)]
