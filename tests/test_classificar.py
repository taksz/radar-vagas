import pytest

from src.classificar import areas, nivel
from src.modelo import Candidata

EXCLUIR = ["senior", "pleno", "especialista", "coordenador", "gerente", "lead", "staff", "aprendiz"]
AREAS = {
    "dados": ["dados", "data", "bi", "power bi", "analytics", "sql", "etl"],
    "automacao": ["automacao", "rpa", "automation"],
    "python": ["python", "django"],
    "ti": ["ti", "suporte", "sistemas", "desenvolvimento"],
}


def cand(titulo, labels=None, tipo_gupy=None):
    return Candidata(id_original="1", titulo=titulo, link="http://x", labels=labels or [], tipo_gupy=tipo_gupy)


@pytest.mark.parametrize(
    "c, esperado",
    [
        (cand("Analista Sênior de Dados"), None),
        (cand("Analista de Dados", labels=["Pleno"]), None),
        (cand("Analista de Dados", labels=["Sênior"]), None),
        (cand("Analista de Dados", tipo_gupy="vacancy_type_talent_pool"), None),
        (cand("Analista de Dados", tipo_gupy="vacancy_type_internship"), "estagio"),
        (cand("Estagiária de BI"), "estagio"),
        (cand("Estagiário de TI"), "estagio"),
        (cand("Programa Trainee TI"), "trainee"),
        (cand("Dev Python Jr"), "junior"),
        (cand("Dev Python Jr."), "junior"),
        (cand("Dev Python Júnior"), "junior"),
        (cand("Dev Python", labels=["Júnior"]), "junior"),
        (cand("Dev Python", labels=["Estágio"]), "estagio"),
        (cand("Dev Python", labels=["Trainee"]), "trainee"),
        (cand("Analista de Dados"), "nao_informado"),
        (cand("Jovem Aprendiz TI"), None),
        (cand("Estágio Lead de Dados"), None),
        (cand("Estágio sênior", labels=["Estágio"]), None),
        (cand("Dev Pleno", tipo_gupy="vacancy_type_internship"), None),
        (cand("Analista", labels=["Pleno"], tipo_gupy="vacancy_type_internship"), None),
        (cand("Analista Majr"), "nao_informado"),
    ],
)
def test_nivel_precedencia(c, esperado):
    assert nivel(c, EXCLUIR) == esperado


@pytest.mark.parametrize(
    "c, esperado",
    [
        (cand("Estágio em Dados e Python"), ["dados", "python"]),
        (cand("Estágio em Engenharia Civil"), []),
        (cand("Estágio em atividades administrativas"), []),
        (cand("Estágio Power BI"), ["dados"]),
        (cand("Estágio", labels=["Python"]), ["python"]),
        (cand("Estágio em Automação com RPA"), ["automacao"]),
        (cand("Estágio em Suporte e Python"), ["python", "ti"]),
        (cand("Dados dados data"), ["dados"]),
    ],
)
def test_areas(c, esperado):
    assert areas(c, AREAS) == esperado


def test_areas_ignora_chave_desconhecida():
    assert areas(cand("Estágio em cozinha"), {"cozinha": ["cozinha"]}) == []
