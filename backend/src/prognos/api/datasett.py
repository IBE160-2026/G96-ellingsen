"""Opplasting og lesing av datasett (AD-9, AD-10).

Lesingen kjører aldri pipelinen og tar aldri innlastingslåsen (Story 3.6).
"""

from typing import Annotated, Any

from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status
from fastapi.responses import JSONResponse

from prognos.api.feil import OPPLASTING_STI
from prognos.api.skjema import (
    Backtest,
    BacktestMetrikkSvar,
    BacktestPunktSvar,
    DatasettElement,
    DatasettSvar,
    HistorikkPunkt,
    ModellBacktest,
    OpplastingSvar,
    ProduktDetaljSvar,
    ProduktElement,
    PrognosePunkt,
    RapportSvar,
    Scenariototal,
)
from prognos.db.innlasting import (
    FIL_FOR_STOR_MELDING,
    avvist_rapport,
    last_inn_datasett,
)
from prognos.db.lesing import (
    ProduktMedHistorikk,
    hent_datasett,
    hent_datasettliste,
    hent_produkt,
    hent_produktliste,
)
from prognos.domene.typer import Valideringsrapport
from prognos.konstanter import MAKS_FILSTOERRELSE

ruter = APIRouter()

UKJENT_DATASETT_MELDING = "Fant ikke datasettet."
UKJENT_PRODUKT_MELDING = "Fant ikke produktet."

_RAPPORTSVAR: dict[int | str, dict[str, Any]] = {
    kode: {"model": RapportSvar} for kode in (400, 409, 413, 422, 500)
}


def _statuskode(rapport: Valideringsrapport) -> int:
    """413 for stor fil og 409 opptatt (beslutningsloggen 2026-12-03), ellers AD-9."""
    koder = {f.kode for f in rapport.feil}
    if rapport.status == "avvist":
        return 413 if "fil_for_stor" in koder else 422
    return 409 if "opptatt" in koder else 500


@ruter.post(
    OPPLASTING_STI,
    status_code=status.HTTP_201_CREATED,
    response_model=OpplastingSvar,
    responses=_RAPPORTSVAR,
)
async def last_opp_datasett(
    request: Request, fil: Annotated[UploadFile, File()]
) -> OpplastingSvar | JSONResponse:
    # Høyst grensen + 1 byte, så en for stor fil holdes aldri i minnet.
    innhold = await fil.read(MAKS_FILSTOERRELSE + 1)
    if len(innhold) > MAKS_FILSTOERRELSE:
        # Før låsen og pipelinen.
        datasett_id, rapport = None, avvist_rapport("fil_for_stor", FIL_FOR_STOR_MELDING)
    else:
        datasett_id, rapport = await last_inn_datasett(
            request.app.state.motor,
            innhold,
            fil.filename or "",
            request.app.state.innlastingslaas,
            request.app.state.serverfrist_s,
        )
    if rapport.status == "godkjent" and datasett_id is not None:
        return OpplastingSvar(datasett_id=datasett_id, rapport=rapport)
    return JSONResponse(
        status_code=_statuskode(rapport),
        content=RapportSvar(rapport=rapport).model_dump(mode="json"),
    )


# --- Lesing (Story 3.6) ------------------------------------------------------------


@ruter.get(OPPLASTING_STI, response_model=list[DatasettElement])
async def list_datasett(request: Request) -> list[DatasettElement]:
    rader = await hent_datasettliste(request.app.state.motor)
    return [DatasettElement.model_validate(d, from_attributes=True) for d in rader]


@ruter.get(OPPLASTING_STI + "/{id}", response_model=DatasettSvar)
async def hent_ett_datasett(request: Request, id: int) -> DatasettSvar:
    datasett = await hent_datasett(request.app.state.motor, id)
    if datasett is None:
        raise HTTPException(404, detail=UKJENT_DATASETT_MELDING)
    return DatasettSvar.model_validate(datasett, from_attributes=True)


@ruter.get(OPPLASTING_STI + "/{id}/products", response_model=list[ProduktElement])
async def list_produkter(request: Request, id: int) -> list[ProduktElement]:
    produkter = await hent_produktliste(request.app.state.motor, id)
    if produkter is None:
        raise HTTPException(404, detail=UKJENT_DATASETT_MELDING)
    return [ProduktElement.model_validate(p, from_attributes=True) for p in produkter]


def _modell_backtest(funn: ProduktMedHistorikk, modell: str) -> ModellBacktest | None:
    """De lagrede radene for modellen, uendret. `None` når modellen ikke er backtestet."""
    metrikk = next((m for m in funn.backtest_metrikker if m.modell == modell), None)
    if metrikk is None:
        return None
    return ModellBacktest(
        metrikk=BacktestMetrikkSvar.model_validate(metrikk, from_attributes=True),
        # Radene er lest sortert på `modell` og `maaned`.
        punkter=[
            BacktestPunktSvar.model_validate(b, from_attributes=True)
            for b in funn.backtest_punkter
            if b.modell == modell
        ],
    )


def _backtest(funn: ProduktMedHistorikk) -> Backtest:
    return Backtest(
        sesongnaiv=_modell_backtest(funn, "sesongnaiv"),
        ets=_modell_backtest(funn, "ets"),
    )


@ruter.get(OPPLASTING_STI + "/{id}/products/{produkt_id:path}", response_model=ProduktDetaljSvar)
async def hent_ett_produkt(request: Request, id: int, produkt_id: str) -> ProduktDetaljSvar:
    motor = request.app.state.motor
    if await hent_datasett(motor, id) is None:
        raise HTTPException(404, detail=UKJENT_DATASETT_MELDING)
    funn = await hent_produkt(motor, id, produkt_id)
    if funn is None:
        raise HTTPException(404, detail=UKJENT_PRODUKT_MELDING)
    p = funn.produkt
    # De lagrede verdiene serialiseres uendret. Ingen summer regnes her (AD-9).
    scenariototal = (
        None
        if p.scenario_p10 is None or p.scenario_p50 is None or p.scenario_p90 is None
        else Scenariototal(p10=p.scenario_p10, p50=p.scenario_p50, p90=p.scenario_p90)
    )
    return ProduktDetaljSvar(
        produkt_id=p.produkt_id,
        historikklengde=p.historikklengde,
        historikknivaa=p.historikknivaa,
        prognosemodell=p.prognosemodell,
        backtest_nivaa=p.backtest_nivaa,
        dommer=p.dommer,
        flagg_kort_historikk=p.flagg_kort_historikk,
        flagg_ets_taper=p.flagg_ets_taper,
        historikk=[HistorikkPunkt.model_validate(s, from_attributes=True) for s in funn.historikk],
        prognose=[PrognosePunkt.model_validate(m, from_attributes=True) for m in funn.prognose],
        scenariototal=scenariototal,
        backtest=_backtest(funn),
    )
