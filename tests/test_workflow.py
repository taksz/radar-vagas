from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO = RAIZ / ".github" / "workflows" / "coleta.yml"


def _texto():
    return CAMINHO.read_text(encoding="utf-8")


def _carregar():
    return yaml.safe_load(_texto())


def _gatilhos(wf):
    # PyYAML lê a chave `on` como o booleano True
    return wf[True] if True in wf else wf["on"]


def _passos_texto(job):
    return "\n".join(str(p.get("run", "")) for p in job["steps"])


def test_cron_e_dispatch():
    gatilhos = _gatilhos(_carregar())
    assert gatilhos["schedule"] == [{"cron": "17 11 * * 1,2,3,5"}]
    assert "workflow_dispatch" in gatilhos


def test_identidade_do_commit():
    corpo = _passos_texto(_carregar()["jobs"]["coletar"])
    assert 'user.name "Arthur Gomes"' in corpo
    assert 'user.email "203029265+taksz@users.noreply.github.com"' in corpo


def test_sem_commit_vazio_e_sem_trailers():
    texto = _texto()
    assert "--allow-empty" not in texto
    assert "Co-Authored-By" not in texto


def test_permissoes():
    wf = _carregar()
    assert wf["permissions"] == {"contents": "read"}
    assert wf["jobs"]["coletar"]["permissions"]["contents"] == "write"
    # permissões do job substituem as do topo: sem contents: read o checkout falha
    assert wf["jobs"]["publicar"]["permissions"] == {
        "contents": "read", "pages": "write", "id-token": "write"}


def test_testes_exigem_cobertura_minima():
    corpo = _passos_texto(_carregar()["jobs"]["testes"])
    assert "--cov=src" in corpo and "--cov-fail-under=90" in corpo


def test_coleta_depende_dos_testes():
    jobs = _carregar()["jobs"]
    needs = jobs["coletar"]["needs"]
    assert needs == "testes" or "testes" in needs
    checkout = [
        p for p in jobs["publicar"]["steps"]
        if str(p.get("uses", "")).startswith("actions/checkout")
    ]
    assert checkout and checkout[0]["with"]["ref"] == "main"


def test_agenda_decide_se_testes_e_coleta_rodam():
    jobs = _carregar()["jobs"]
    assert "python3 src/agenda.py" in _passos_texto(jobs["agenda"])
    assert jobs["agenda"]["outputs"]["rodar"]
    assert jobs["testes"]["needs"] == "agenda"
    assert "needs.agenda.outputs.rodar == 'true'" in jobs["testes"]["if"]
    assert "agenda" in jobs["coletar"]["needs"] and "testes" in jobs["coletar"]["needs"]
    assert "needs.agenda.outputs.rodar == 'true'" in jobs["coletar"]["if"]


def test_publicar_nao_roda_quando_a_agenda_pula_o_dia():
    # publicar exige testes com sucesso; num dia pulado os testes ficam "skipped".
    assert "needs.testes.result == 'success'" in _carregar()["jobs"]["publicar"]["if"]
