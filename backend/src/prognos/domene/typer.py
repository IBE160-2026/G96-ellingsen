"""Faste typer for domenekjernen (AD-15). Story 3.2 og 3.3 bygger videre på dem."""

from dataclasses import dataclass
from typing import Literal

Skilletegn = Literal[",", ";"]
Feilkode = Literal["tegnkoding", "skilletegn", "mangler_kolonne", "ingen_datarader"]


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
    skilletegn: Skilletegn
    antall_kolonner: int
    rader: tuple[LestRad, ...]
