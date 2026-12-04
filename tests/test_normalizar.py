import pytest

import normalizar
from normalizar import (
    data_brasilia, modelo_gupy, modelo_por_labels_e_titulo, sem_acento, uf,
)

UFS = {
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


def test_sem_acento():
    assert sem_acento("Estágio em Análise") == "estagio em analise"


def test_fuso_e_agora():
    assert normalizar.FUSO.utcoffset(None).total_seconds() == -3 * 3600
    assert normalizar.agora().utcoffset() == normalizar.FUSO.utcoffset(None)


@pytest.mark.parametrize("nome,sigla", list(UFS.items()))
def test_uf_todas(nome, sigla):
    assert uf(nome) == sigla
    assert uf(nome.upper()) == sigla
    assert uf(sem_acento(nome)) == sigla
    assert uf(sigla) == sigla
    assert uf(sigla.lower()) == sigla


def test_uf_brasilia_sem_estado():
    assert uf(None, "Brasília") == "DF"
    assert uf("", "brasilia") == "DF"
    assert uf("Narnia", "Brasília") == "DF"


def test_uf_desconhecida():
    assert uf("Narnia") is None
    assert uf(None) is None


def test_modelo_gupy():
    assert modelo_gupy("remote") == "remoto"
    assert modelo_gupy("hybrid") == "hibrido"
    assert modelo_gupy("on-site") == "presencial"
    assert modelo_gupy(None) == "nao_informado"
    assert modelo_gupy("xyz") == "nao_informado"


def test_modelo_por_labels_e_titulo():
    assert modelo_por_labels_e_titulo(["Remoto"], "x") == "remoto"
    assert modelo_por_labels_e_titulo(["Híbrido"], "x") == "hibrido"
    assert modelo_por_labels_e_titulo(["Hibrido"], "x") == "hibrido"
    assert modelo_por_labels_e_titulo(["Presencial"], "x") == "presencial"
    assert modelo_por_labels_e_titulo([], "[Remoto] Dev") == "remoto"
    assert modelo_por_labels_e_titulo([], "[Remote] Dev") == "remoto"
    assert modelo_por_labels_e_titulo([], "[Híbrido] Dev") == "hibrido"
    assert modelo_por_labels_e_titulo([], "[São Paulo-SP] Dev") == "presencial"
    assert modelo_por_labels_e_titulo([], "[Brasília/DF] Dev") == "presencial"
    assert modelo_por_labels_e_titulo([], "Dev") == "nao_informado"


def test_labels_tem_precedencia_sobre_titulo():
    assert modelo_por_labels_e_titulo(["Presencial"], "[Remoto] Dev") == "presencial"


def test_data_brasilia_virada():
    assert data_brasilia("2026-12-05T02:00:00.000Z") == "2026-12-04"
    assert data_brasilia("2026-12-04T15:00:00Z") == "2026-12-04"
    assert data_brasilia(None) is None
    assert data_brasilia("lixo") is None


def test_data_brasilia_formatos():
    assert data_brasilia("2026-12-20") == "2026-12-20"
    assert data_brasilia("2026-12-05T01:00:00+00:00") == "2026-12-04"
    assert data_brasilia("2026-12-04T23:30:00-03:00") == "2026-12-04"
    assert data_brasilia("2026-12-05T02:00:00") == "2026-12-04"
