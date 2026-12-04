import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_sem_prefixo_src():
    ruins = []
    for pasta in ("src", "tests"):
        for arq in (RAIZ / pasta).rglob("*.py"):
            if arq.name == "test_imports.py":
                continue
            for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
                if linha.lstrip().startswith(("from src.", "import src.", "from src import")):
                    ruins.append(f"{arq.relative_to(RAIZ)}:{n}")
    assert not ruins, ruins


def test_entrada_direta():
    ambiente = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    subprocess.run(
        [sys.executable, "-c", "import fontes.gupy, cliente_http, config, classificar, filtrar"],
        cwd=RAIZ / "src", check=True, env=ambiente)
