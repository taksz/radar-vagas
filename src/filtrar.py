"""Decide se uma vaga já classificada entra no resultado."""
from src.config import ConfigFonte, Filtros


def passa(nivel: str, areas: list[str], filtros: Filtros, fonte: ConfigFonte) -> bool:
    if not areas:
        return False
    if nivel == "nao_informado":
        if fonte.aceitar_nivel_nao_informado is not None:
            return fonte.aceitar_nivel_nao_informado
        return filtros.aceitar_nivel_nao_informado
    return nivel in filtros.niveis
