"""Modelo del cuestionario (RF-5Q-01, RF-5Q-02, RN-5Q-01).

Son preguntas de selección única cuyas alternativas tienen identificadores estables. Los textos viven en
`textos.py`.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Alternativa:
    id: str
    texto: str
    detalle: str | None = None
    complemento: "Complemento | None" = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", str(self.id))  # los StrEnum del vocabulario quedan como texto


@dataclass(frozen=True, slots=True)
class Complemento:
    """Selección múltiple que se abre al elegir una alternativa: en P4, los alérgenos (#17)."""

    id: str
    titulo: str
    ayuda: str
    alternativas: tuple[Alternativa, ...]

    def __post_init__(self) -> None:
        ids = [a.id for a in self.alternativas]
        if not ids or len(set(ids)) != len(ids):
            raise ValueError(f"el complemento «{self.id}» necesita alternativas con ids únicos")

    def ids(self) -> frozenset[str]:
        return frozenset(a.id for a in self.alternativas)


@dataclass(frozen=True, slots=True)
class Pregunta:
    id: str
    etiqueta: str
    titulo: str
    ayuda: str
    alternativas: tuple[Alternativa, ...]
    aviso: str | None = None
    consentimiento: str | None = None

    def __post_init__(self) -> None:
        ids = [a.id for a in self.alternativas]
        if len(ids) < 2 or len(set(ids)) != len(ids):
            raise ValueError(f"la pregunta «{self.id}» necesita al menos dos alternativas con ids únicos")

    def alternativa(self, id_alternativa: str) -> Alternativa | None:
        return next((a for a in self.alternativas if a.id == id_alternativa), None)


@dataclass(frozen=True, slots=True)
class Cuestionario:
    preguntas: tuple[Pregunta, ...]

    def __post_init__(self) -> None:
        ids = [p.id for p in self.preguntas]
        if len(set(ids)) != len(ids):
            raise ValueError("los ids de las preguntas deben ser únicos")

    def pregunta(self, id_pregunta: str) -> Pregunta | None:
        return next((p for p in self.preguntas if p.id == id_pregunta), None)
