"""Modelo de dados: vaga candidata (saída dos adaptadores) e vaga consolidada."""
from dataclasses import asdict, dataclass, field, fields

NIVEIS = ("estagio", "trainee", "junior", "nao_informado")
MODELOS = ("remoto", "hibrido", "presencial", "nao_informado")
AREAS = ("dados", "automacao", "python", "ti")


@dataclass
class Candidata:
    """Vaga como veio da fonte, antes de classificar."""

    id_original: str
    titulo: str
    link: str
    empresa: str | None = None
    cidade: str | None = None
    uf: str | None = None
    modelo: str = "nao_informado"
    publicada_em: str | None = None
    prazo: str | None = None
    tipo_gupy: str | None = None
    labels: list[str] = field(default_factory=list)


@dataclass
class Vaga:
    id: str
    fonte: str
    titulo: str
    empresa: str | None
    cidade: str | None
    uf: str | None
    modelo: str
    nivel: str
    areas: list[str]
    link: str
    publicada_em: str | None
    prazo: str | None = None
    vista_em: str | None = None
    encerrada_em: str | None = None
    ausencias: int = 0

    def para_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def de_dict(cls, d: dict) -> "Vaga":
        nomes = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in nomes})
