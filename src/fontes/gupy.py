"""Fonte Gupy: busca pública de vagas do portal."""
from src.config import ConfigFonte
from src.fontes.base import ErroDeContrato, ErroDeFonte
from src.modelo import Candidata
from src.normalizar import data_brasilia, modelo_gupy, uf

URL = "https://portal.gupy.io/api/job-search/jobs"
_OBRIGATORIOS = ("id", "name", "jobUrl", "type", "publishedDate", "workplaceType")


def _texto(valor) -> str | None:
    return valor if isinstance(valor, str) and valor.strip() else None


def _converter(item) -> Candidata:
    if not isinstance(item, dict):
        raise ErroDeContrato("item inválido")
    for nome in _OBRIGATORIOS:
        if item.get(nome) is None:
            raise ErroDeContrato(f"campo ausente: {nome}")
    for nome in ("name", "jobUrl", "type", "publishedDate", "workplaceType"):
        if not isinstance(item[nome], str):
            raise ErroDeContrato(f"tipo inesperado: {nome}")
    if not isinstance(item["id"], (int, str)) or isinstance(item["id"], bool):
        raise ErroDeContrato("tipo inesperado: id")
    cidade = _texto(item.get("city"))
    return Candidata(
        id_original=str(item["id"]),
        titulo=item["name"],
        link=item["jobUrl"],
        empresa=_texto(item.get("careerPageName")),
        cidade=cidade,
        uf=uf(_texto(item.get("state")), cidade),
        modelo=modelo_gupy(item["workplaceType"]),
        publicada_em=data_brasilia(item["publishedDate"]),
        prazo=data_brasilia(_texto(item.get("applicationDeadline"))),
        tipo_gupy=item["type"],
    )


def _pagina(cliente, termo: str, por_pagina: int, offset: int) -> list:
    resposta = cliente.get_json(URL, params={"jobName": termo, "limit": por_pagina, "offset": offset})
    if not isinstance(resposta, dict) or "data" not in resposta:
        raise ErroDeContrato("campo ausente: data")
    if not isinstance(resposta["data"], list):
        raise ErroDeContrato("tipo inesperado: data")
    return resposta["data"]


def coletar(cliente, fonte: ConfigFonte) -> list[Candidata]:
    vistos: dict[str, Candidata] = {}
    total_itens = 0
    for termo in fonte.termos:
        for n in range(fonte.max_paginas):
            itens = _pagina(cliente, termo, fonte.por_pagina, n * fonte.por_pagina)
            total_itens += len(itens)
            for item in itens:
                candidata = _converter(item)
                vistos.setdefault(candidata.id_original, candidata)
            if len(itens) < fonte.por_pagina:
                break
    if total_itens == 0:
        raise ErroDeFonte("nenhum resultado (possível mudança na API)")
    return list(vistos.values())
