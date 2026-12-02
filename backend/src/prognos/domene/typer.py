"""Faste typer for domenekjernen (AD-8, AD-15). Story 3.3 bygger videre på dem."""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel

Skilletegn = Literal[",", ";"]
Feilkode = Literal[
    "tegnkoding",
    "skilletegn",
    "mangler_kolonne",
    "ingen_datarader",
    "tom_celle",
    "antall_felt",
    "maaned_format",
    "antall_ugyldig",
    "duplikat",
]
Skallkode = Literal["kjoring", "tidsavbrudd", "opptatt", "ugyldig_forespoersel", "uventet"]


@dataclass(frozen=True)
class Feil:
    kode: Feilkode
    melding: str
    rader: tuple[int, ...] = ()


@dataclass(frozen=True)
class LestRad:
    """Én datarad. `None` betyr at cellen mangler i raden."""

    radnummer: int
    produkt_id: str | None
    maaned: str | None
    antall: str | None
    antall_felt: int


@dataclass(frozen=True)
class LestFil:
    """`mangler` er de påkrevde kolonnene som ikke finnes i overskriften."""

    skilletegn: Skilletegn
    antall_kolonner: int
    rader: tuple[LestRad, ...]
    mangler: tuple[str, ...] = ()


# --- Valideringsrapporten (AD-8) ------------------------------------------------


Rapportkode = Literal[Feilkode, Skallkode]


class RapportFeil(BaseModel):
    kode: Rapportkode
    melding: str
    rader: list[int]


class Advarsel(BaseModel):
    produkt_id: str
    maaneder: list[str]
    melding: str


class PerNivaa(BaseModel):
    ingen: int
    sesongnaiv: int
    ets: int


class Valideringsrapport(BaseModel):
    status: Literal["godkjent", "avvist", "feilet"]
    feil: list[RapportFeil]
    advarsler: list[Advarsel]
    antall_produkter: int
    per_nivaa: PerNivaa
    antall_kort_historikk: int
