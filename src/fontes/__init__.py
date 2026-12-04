"""Registro dos adaptadores de fonte, por tipo."""
from typing import Any, Callable

from config import ConfigFonte
from fontes import github_issues, gupy
from modelo import Candidata

ADAPTADORES: dict[str, Callable[[Any, ConfigFonte], list[Candidata]]] = {
    "gupy": gupy.coletar,
    "github_issues": github_issues.coletar,
}
