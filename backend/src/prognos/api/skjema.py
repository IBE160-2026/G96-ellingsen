"""Svarmodellene i API-et. Pydantic-skjemaene her er kontrakten (AD-9)."""

from datetime import UTC, datetime

from pydantic import BaseModel, field_serializer

from prognos.domene.typer import (
    BacktestNivaa,
    Dommer,
    Historikknivaa,
    Prognosemodell,
    Sammendrag,
    Valideringsrapport,
)


class OpplastingSvar(BaseModel):
    """`201` fra `POST /api/datasets`."""

    datasett_id: int
    rapport: Valideringsrapport


class RapportSvar(BaseModel):
    """`422`, `500` og `400` fra `POST /api/datasets`: rapporten alene."""

    rapport: Valideringsrapport


# --- Lesing (Story 3.6) ------------------------------------------------------------


class DatasettElement(BaseModel):
    """Ett element i `GET /api/datasets`. `opplastet` er lagret som naiv UTC."""

    id: int
    filnavn: str
    opplastet: datetime

    @field_serializer("opplastet")
    def _utc(self, v: datetime) -> str:
        return v.replace(tzinfo=UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


class DatasettSvar(DatasettElement):
    """`GET /api/datasets/{id}`: rapporten og sammendraget slik de ble lagret."""

    skilletegn: str
    siste_maaned: str
    rapport: Valideringsrapport
    sammendrag: Sammendrag


class ProduktElement(BaseModel):
    """Ett element i `GET /api/datasets/{id}/products`."""

    produkt_id: str
    historikknivaa: Historikknivaa
    backtest_nivaa: BacktestNivaa
    liste_wape: float | None
    flagg_kort_historikk: bool
    flagg_ets_taper: bool
    rang: int


class HistorikkPunkt(BaseModel):
    maaned: str
    antall: int
    utfylt: bool


class PrognosePunkt(BaseModel):
    """Én horisontmåned med de lagrede, avrundede P-verdiene."""

    maaned: str
    p10: int
    p50: int
    p90: int


class Scenariototal(BaseModel):
    """De lagrede scenariototalene: summen av de 6 avrundede månedsverdiene."""

    p10: int
    p50: int
    p90: int


class BacktestMetrikkSvar(BaseModel):
    """De lagrede metrikkene for én modell. `wape` er `null` når `sum_faktisk` = 0."""

    antall_punkt: int
    sum_faktisk: int
    sum_avvik: int
    wape: float | None
    antall_treff: int
    dekning: float


class BacktestPunktSvar(BaseModel):
    """Ett lagret backtest-punkt."""

    maaned: str
    opprinnelse: str
    faktisk: int
    p10: int
    p50: int
    p90: int
    avvik: int
    i_spenn: bool


class ModellBacktest(BaseModel):
    """Backtesten for én modell: metrikkene og punktene stigende på `maaned`."""

    metrikk: BacktestMetrikkSvar
    punkter: list[BacktestPunktSvar]


class Backtest(BaseModel):
    """`null` for en modell som ikke er backtestet (AD-9)."""

    sesongnaiv: ModellBacktest | None
    ets: ModellBacktest | None


class ProduktDetaljSvar(BaseModel):
    """`GET /api/datasets/{id}/products/{produkt_id}`."""

    produkt_id: str
    historikklengde: int
    historikknivaa: Historikknivaa
    prognosemodell: Prognosemodell | None
    backtest_nivaa: BacktestNivaa
    dommer: Dommer | None
    flagg_kort_historikk: bool
    flagg_ets_taper: bool
    historikk: list[HistorikkPunkt]
    prognose: list[PrognosePunkt]
    scenariototal: Scenariototal | None
    backtest: Backtest
