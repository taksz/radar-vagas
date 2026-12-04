"""Funções de normalização de texto, estados, modelo de trabalho e datas."""
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

FUSO = timezone(timedelta(hours=-3))

_UFS = {
    "Acre": "AC", "Alagoas": "AL", "Amapá": "AP", "Amazonas": "AM",
    "Bahia": "BA", "Ceará": "CE", "Distrito Federal": "DF",
    "Espírito Santo": "ES", "Goiás": "GO", "Maranhão": "MA",
    "Mato Grosso": "MT", "Mato Grosso do Sul": "MS", "Minas Gerais": "MG",
    "Pará": "PA", "Paraíba": "PB", "Paraná": "PR", "Pernambuco": "PE",
    "Piauí": "PI", "Rio de Janeiro": "RJ", "Rio Grande do Norte": "RN",
    "Rio Grande do Sul": "RS", "Rondônia": "RO", "Roraima": "RR",
    "Santa Catarina": "SC", "São Paulo": "SP", "Sergipe": "SE",
    "Tocantins": "TO",
}


def agora() -> datetime:
    return datetime.now(FUSO)


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


_NOME_PARA_UF = {sem_acento(nome): sigla for nome, sigla in _UFS.items()}
_SIGLAS = {sigla.lower() for sigla in _UFS.values()}


def uf(estado: str | None, cidade: str | None = None) -> str | None:
    if estado:
        chave = sem_acento(estado).strip()
        if chave in _SIGLAS:
            return chave.upper()
        if chave in _NOME_PARA_UF:
            return _NOME_PARA_UF[chave]
    if cidade and sem_acento(cidade).strip() == "brasilia":
        return "DF"
    return None


_MODELO_GUPY = {"remote": "remoto", "hybrid": "hibrido", "on-site": "presencial"}


def modelo_gupy(workplace_type: str | None) -> str:
    return _MODELO_GUPY.get((workplace_type or "").strip().lower(), "nao_informado")


_PALAVRAS_MODELO = (
    ("remoto", "remoto"), ("remote", "remoto"),
    ("hibrido", "hibrido"), ("presencial", "presencial"),
)
_PREFIXO_TITULO = re.compile(r"^\s*\[([^\]]+)\]")
_LOCAL_COM_UF = re.compile(r"[-/,]\s*([a-z]{2})\s*$")


def _parece_local(conteudo: str) -> bool:
    chave = sem_acento(conteudo).strip()
    if chave in _NOME_PARA_UF or chave == "brasilia":
        return True
    achado = _LOCAL_COM_UF.search(chave)
    return bool(achado and achado.group(1) in _SIGLAS)


def modelo_por_labels_e_titulo(labels: list[str], titulo: str) -> str:
    for label in labels:
        chave = sem_acento(label).strip()
        for palavra, modelo in _PALAVRAS_MODELO:
            if chave == palavra:
                return modelo
    prefixo = _PREFIXO_TITULO.match(titulo or "")
    if prefixo:
        chave = sem_acento(prefixo.group(1)).strip()
        for palavra, modelo in _PALAVRAS_MODELO:
            if chave == palavra:
                return modelo
        if _parece_local(prefixo.group(1)):
            return "presencial"
    return "nao_informado"


def data_brasilia(valor: str | None) -> str | None:
    if not valor:
        return None
    texto = valor.strip()
    try:
        if len(texto) == 10:
            return date.fromisoformat(texto).isoformat()
        momento = datetime.fromisoformat(texto)
    except ValueError:
        return None
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(FUSO).date().isoformat()
