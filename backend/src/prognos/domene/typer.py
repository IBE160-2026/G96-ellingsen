"""Faste typer for domenekjernen (AD-8, AD-15). Story 3.3 la til kjøreresultatet."""

from collections.abc import Mapping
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
    "fil_for_stor",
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


# --- Kjøreresultatet (AD-3, AD-4, AD-6, AD-7) ------------------------------------


Historikknivaa = Literal["ingen", "sesongnaiv", "ets"]
Prognosemodell = Literal["sesongnaiv", "ets"]
BacktestNivaa = Literal["ingen", "sesongnaiv", "begge"]
Dommer = Literal["kan_ikke_sammenlignes", "ets_slaar", "ets_taper", "lik"]


@dataclass(frozen=True)
class Salg:
    """Én måned for ett produkt etter utfylling. `utfylt` er sant for fylte måneder."""

    produkt_id: str
    maaned: str
    antall: int
    utfylt: bool


@dataclass(frozen=True)
class Produkt:
    """Lagrede verdier per produkt: nivå, dommer, flagg, `liste_wape`, `rang` (AD-3, AD-7)."""

    produkt_id: str
    historikklengde: int
    historikknivaa: Historikknivaa
    prognosemodell: Prognosemodell | None
    backtest_nivaa: BacktestNivaa
    dommer: Dommer | None
    flagg_kort_historikk: bool
    flagg_ets_taper: bool
    liste_wape: float | None
    rang: int


@dataclass(frozen=True)
class Prognosemaaned:
    """Én horisontmåned med avrundede P-verdier, der P10 ≤ P50 ≤ P90 (AD-5, AD-6)."""

    maaned: str
    p10: int
    p50: int
    p90: int


@dataclass(frozen=True)
class BacktestPunkt:
    """Ett backtest-punkt for én modell (AD-6, AD-9). Feltene i rekkefølgen fra AD-9.

    P-verdiene er avrundede heltall med P10 ≤ P50 ≤ P90. `avvik` = |faktisk − p50|
    og `i_spenn` = p10 ≤ faktisk ≤ p90, regnet fra heltallene (AD-5).
    """

    maaned: str
    opprinnelse: str
    faktisk: int
    p10: int
    p50: int
    p90: int
    avvik: int
    i_spenn: bool


@dataclass(frozen=True)
class BacktestMetrikk:
    """Metrikkene for én modell og ett produkt over backtest-punktene (AD-4, AD-9).

    Feltene i rekkefølgen fra AD-9. `wape` = `sum_avvik / sum_faktisk`, `None`
    når `sum_faktisk` = 0 (udefinert, aldri 0). `dekning` = `antall_treff /
    antall_punkt`. Brøkene er urundede.
    """

    antall_punkt: int
    sum_faktisk: int
    sum_avvik: int
    wape: float | None
    antall_treff: int
    dekning: float


@dataclass(frozen=True)
class Scenariomaaned:
    """Én horisontmåned som scenarioer: Pessimistisk = P10, Forventet = P50, Optimistisk = P90."""

    maaned: str
    pessimistisk: int
    forventet: int
    optimistisk: int


@dataclass(frozen=True)
class Scenarioer:
    """Scenarioene for ett produkt. Totalene er summen av de avrundede heltallene (AD-5).

    Uten prognose (nivå `ingen`) er `maaneder` tom og alle totalene `None` (udefinert, aldri 0).
    """

    maaneder: tuple[Scenariomaaned, ...]
    scenario_p10: int | None
    scenario_p50: int | None
    scenario_p90: int | None


class ModellVerdier(BaseModel):
    sesongnaiv: float | None
    ets: float | None


class Sammendrag(BaseModel):
    """Totalene over mengden S (AD-4): `m` = |S|, `n` = antall i S med `dommer = ets_slaar`."""

    total_wape: ModellVerdier
    total_dekning: ModellVerdier
    n: int
    m: int


@dataclass(frozen=True)
class Kjoreresultat:
    """Alt pipelinen regner ut for et godkjent datasett (AD-1, AD-3).

    `prognoser` og `scenarioer` har én nøkkel per `produkt_id`. Produkter uten
    prognose (nivå `ingen`) har `()` og scenarioer med `None` i totalene.

    `backtest` og `metrikker` har også én nøkkel per `produkt_id`. Det indre
    oppslaget har bare modellene som er backtestet etter `backtest_nivaa`
    (`{}` for `ingen`). Story 5.4.
    """

    filnavn: str
    skilletegn: Skilletegn
    siste_maaned: str
    salg: tuple[Salg, ...]
    produkter: tuple[Produkt, ...]
    rapport: Valideringsrapport
    sammendrag: Sammendrag
    prognoser: Mapping[str, tuple[Prognosemaaned, ...]]
    scenarioer: Mapping[str, Scenarioer]
    backtest: Mapping[str, Mapping[Prognosemodell, tuple[BacktestPunkt, ...]]]
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]]
