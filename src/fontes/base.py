"""Tipos comuns às fontes de vagas."""
from dataclasses import dataclass, field

from src.modelo import Vaga


class ErroDeFonte(Exception):
    """Falha de rede ou HTTP; a mensagem nunca contém token."""


class ErroDeContrato(ErroDeFonte):
    """A resposta não tem o formato esperado (campo ausente ou tipo errado)."""


@dataclass
class ResultadoFonte:
    nome: str
    status: str  # "ok" | "falhou" | "desativada"
    vagas: list[Vaga] = field(default_factory=list)
    coletadas: int = 0
    erro: str | None = None  # até 200 caracteres, sem token
