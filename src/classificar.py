"""Inferência de nível e áreas de uma vaga candidata."""
import re

from src.modelo import AREAS, Candidata
from src.normalizar import sem_acento


def _contem(texto: str, termo: str) -> bool:
    return re.search(rf"\b{re.escape(sem_acento(termo))}\b", texto) is not None


_LABEL_NIVEL = {
    "estagio": "estagio", "trainee": "trainee", "junior": "junior",
    "pleno": None, "senior": None,
}
_TITULO_NIVEL = (
    (re.compile(r"\bestagi(?:o|aria|ario)\b"), "estagio"),
    (re.compile(r"\btrainee\b"), "trainee"),
    (re.compile(r"\b(?:junior|jr)\b"), "junior"),
)


def nivel(c: Candidata, excluir_titulos: list[str]) -> str | None:
    """Nível da vaga, ou None se deve ser descartada."""
    titulo = sem_acento(c.titulo)
    if any(_contem(titulo, termo) for termo in excluir_titulos):
        return None
    for label in c.labels:
        chave = sem_acento(label).strip()
        if chave in _LABEL_NIVEL:
            return _LABEL_NIVEL[chave]
    if c.tipo_gupy == "vacancy_type_internship":
        return "estagio"
    if c.tipo_gupy == "vacancy_type_talent_pool":
        return None
    for padrao, resultado in _TITULO_NIVEL:
        if padrao.search(titulo):
            return resultado
    return "nao_informado"


def areas(c: Candidata, palavras: dict[str, list[str]]) -> list[str]:
    """Áreas citadas no título ou nas labels, na ordem de AREAS."""
    textos = [sem_acento(c.titulo)] + [sem_acento(label) for label in c.labels]
    return [
        area for area in AREAS
        if any(_contem(t, p) for p in palavras.get(area, []) for t in textos)
    ]
