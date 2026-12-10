"""Den eneste veien inn i databasen (AD-2, AD-10).

`last_inn_datasett` kjører pipelinen i trådpool og skriver `datasett`, `salg`,
`produkt`, `prognose`, `backtest_punkt` og `backtest_metrikk` i én
`AsyncSession`-transaksjon. Den fanger alle unntak selv og gir da
en `feilet`-rapport, så ingenting lagres og ruten aldri ser et ubehandlet unntak.

Én innlasting om gangen: låsen tas før pipelinen og holdes til pipelinetråden og
skrivingen er ferdige, også etter tidsavbrudd (Story 3.5).
"""

import asyncio
import logging
import math
from datetime import UTC, datetime
from typing import NamedTuple

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from starlette.concurrency import run_in_threadpool

from prognos.db.modeller import (
    BacktestMetrikk,
    BacktestPunkt,
    Base,
    Datasett,
    Produkt,
    Prognose,
    Salg,
)
from prognos.domene import pipeline
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import (
    Feilkode,
    Kjoreresultat,
    PerNivaa,
    RapportFeil,
    Skallkode,
    Valideringsrapport,
)
from prognos.konstanter import SERVERFRIST_S

logger = logging.getLogger(__name__)

KJORING_MELDING = "Beregningen ga et ugyldig resultat."
UVENTET_MELDING = "Det oppstod en uventet feil i PROGNOS. Feilen er logget."
OPPTATT_MELDING = "En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen."
TIDSAVBRUDD_MELDING = "Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret."
FIL_FOR_STOR_MELDING = (
    "Filen er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen."
)


class Innlasting(NamedTuple):
    """`datasett_id` er `None` når ingenting ble lagret."""

    datasett_id: int | None
    rapport: Valideringsrapport


def feilet_rapport(kode: Skallkode, melding: str) -> Valideringsrapport:
    """Rapporten skallet bygger når kjøringen feiler: én feil, ingen rader (AD-8)."""
    return Valideringsrapport(
        status="feilet",
        feil=[RapportFeil(kode=kode, melding=melding, rader=[])],
        advarsler=[],
        antall_produkter=0,
        per_nivaa=PerNivaa(ingen=0, sesongnaiv=0, ets=0),
        antall_kort_historikk=0,
    )


def avvist_rapport(kode: Feilkode, melding: str) -> Valideringsrapport:
    """En `avvist`-rapport som skallet bygger før pipelinen, for eksempel for stor fil."""
    return Valideringsrapport(
        status="avvist",
        feil=[RapportFeil(kode=kode, melding=melding, rader=[])],
        advarsler=[],
        antall_produkter=0,
        per_nivaa=PerNivaa(ingen=0, sesongnaiv=0, ets=0),
        antall_kort_historikk=0,
    )


def _ikke_endelige_verdier(resultat: Kjoreresultat) -> bool:
    """Sant hvis et flyttall i resultatet er NaN eller inf (AD-1)."""
    sammendrag = resultat.sammendrag
    verdier = [p.liste_wape for p in resultat.produkter] + [
        sammendrag.total_wape.sesongnaiv,
        sammendrag.total_wape.ets,
        sammendrag.total_dekning.sesongnaiv,
        sammendrag.total_dekning.ets,
    ]
    for per_modell in resultat.metrikker.values():
        for metrikk in per_modell.values():
            verdier += [metrikk.wape, metrikk.dekning]
    return any(v is not None and not math.isfinite(v) for v in verdier)


def _barnerader(datasett_id: int, resultat: Kjoreresultat) -> list[Base]:
    """Radene i `salg`, `produkt`, `prognose`, `backtest_punkt` og `backtest_metrikk`
    for datasettet."""
    salg: list[Base] = [
        Salg(
            datasett_id=datasett_id,
            produkt_id=s.produkt_id,
            maaned=s.maaned,
            antall=s.antall,
            utfylt=s.utfylt,
        )
        for s in resultat.salg
    ]
    produkter: list[Base] = [
        Produkt(
            datasett_id=datasett_id,
            produkt_id=p.produkt_id,
            historikklengde=p.historikklengde,
            historikknivaa=p.historikknivaa,
            prognosemodell=p.prognosemodell,
            backtest_nivaa=p.backtest_nivaa,
            dommer=p.dommer,
            flagg_kort_historikk=p.flagg_kort_historikk,
            flagg_ets_taper=p.flagg_ets_taper,
            liste_wape=p.liste_wape,
            rang=p.rang,
            scenario_p10=resultat.scenarioer[p.produkt_id].scenario_p10,
            scenario_p50=resultat.scenarioer[p.produkt_id].scenario_p50,
            scenario_p90=resultat.scenarioer[p.produkt_id].scenario_p90,
        )
        for p in resultat.produkter
    ]
    prognose: list[Base] = [
        Prognose(
            datasett_id=datasett_id,
            produkt_id=produkt_id,
            maaned=m.maaned,
            p10=m.p10,
            p50=m.p50,
            p90=m.p90,
        )
        for produkt_id, maaneder in resultat.prognoser.items()
        for m in maaneder
    ]
    backtest_punkt: list[Base] = [
        BacktestPunkt(
            datasett_id=datasett_id,
            produkt_id=produkt_id,
            modell=modell,
            maaned=b.maaned,
            opprinnelse=b.opprinnelse,
            faktisk=b.faktisk,
            p10=b.p10,
            p50=b.p50,
            p90=b.p90,
            avvik=b.avvik,
            i_spenn=b.i_spenn,
        )
        for produkt_id, per_modell in resultat.backtest.items()
        for modell, punkter in per_modell.items()
        for b in punkter
    ]
    backtest_metrikk: list[Base] = [
        BacktestMetrikk(
            datasett_id=datasett_id,
            produkt_id=produkt_id,
            modell=modell,
            antall_punkt=m.antall_punkt,
            sum_faktisk=m.sum_faktisk,
            sum_avvik=m.sum_avvik,
            wape=m.wape,
            antall_treff=m.antall_treff,
            dekning=m.dekning,
        )
        for produkt_id, per_modell in resultat.metrikker.items()
        for modell, m in per_modell.items()
    ]
    return salg + produkter + prognose + backtest_punkt + backtest_metrikk


async def _skriv(motor: AsyncEngine, resultat: Kjoreresultat) -> int:
    """Skriv alt i én transaksjon. Et unntak ruller tilbake alt (AD-2)."""
    opplastet = datetime.now(UTC).replace(tzinfo=None)
    async with AsyncSession(motor) as okt, okt.begin():
        datasett = Datasett(
            filnavn=resultat.filnavn,
            opplastet=opplastet,
            skilletegn=resultat.skilletegn,
            siste_maaned=resultat.siste_maaned,
            rapport=resultat.rapport.model_dump(mode="json"),
            sammendrag=resultat.sammendrag.model_dump(mode="json"),
        )
        okt.add(datasett)
        await okt.flush()
        datasett_id = datasett.id
        okt.add_all(_barnerader(datasett_id, resultat))
    return datasett_id


def _slipp_naar_ferdig(
    oppgave: "asyncio.Future[Kjoreresultat | Valideringsrapport]",
    laas: asyncio.Lock,
    filnavn: str,
) -> None:
    """Slipp låsen når pipelinetråden er ferdig etter et tidsavbrudd.

    Resultatet er alt forkastet. Et unntak hentes her og logges med stakk, så
    asyncio aldri advarer om et unntak som ikke ble hentet.
    """

    def ferdig(f: "asyncio.Future[Kjoreresultat | Valideringsrapport]") -> None:
        try:
            if not f.cancelled() and (unntak := f.exception()) is not None:
                logger.error(
                    "Kjøringen av %r feilet etter tidsavbruddet.", filnavn, exc_info=unntak
                )
        finally:
            laas.release()

    oppgave.add_done_callback(ferdig)


async def last_inn_datasett(
    motor: AsyncEngine,
    innhold: bytes,
    filnavn: str,
    laas: asyncio.Lock,
    frist_s: float = SERVERFRIST_S,
    *,
    vent: bool = False,
) -> Innlasting:
    """Kjør pipelinen og lagre et godkjent datasett, én innlasting om gangen.

    Gir `(datasett_id, godkjent rapport)`, `(None, avvist rapport)` eller
    `(None, feilet rapport)` med koden `opptatt`, `tidsavbrudd`, `kjoring` eller `uventet`.

    `vent=True` (seed ved oppstart) venter på låsen i stedet for å svare `opptatt`.
    """
    # `acquire` på en ledig lås gir ikke fra seg kontrollen, så sjekk og opptak er atomiske.
    if not vent and laas.locked():
        return Innlasting(None, feilet_rapport("opptatt", OPPTATT_MELDING))
    await laas.acquire()
    oppgave = asyncio.ensure_future(run_in_threadpool(pipeline.kjoer, innhold, filnavn))
    try:
        # `asyncio.wait` avbryter aldri oppgaven, verken ved fristen eller når ruten avbrytes.
        await asyncio.wait({oppgave}, timeout=frist_s)
        if not oppgave.done():
            logger.error("Kjøringen av %r gikk over fristen på %s s.", filnavn, frist_s)
            return Innlasting(None, feilet_rapport("tidsavbrudd", TIDSAVBRUDD_MELDING))
        resultat = oppgave.result()
        if isinstance(resultat, Valideringsrapport):
            return Innlasting(None, resultat)
        if _ikke_endelige_verdier(resultat):
            raise KjoringFeil("Resultatet har en ikke-endelig verdi (NaN eller inf).")
        datasett_id = await _skriv(motor, resultat)
    except KjoringFeil:
        logger.exception("Kjøringen av %r ga et ugyldig resultat.", filnavn)
        return Innlasting(None, feilet_rapport("kjoring", KJORING_MELDING))
    except Exception:
        logger.exception("Uventet feil ved innlasting av %r.", filnavn)
        return Innlasting(None, feilet_rapport("uventet", UVENTET_MELDING))
    finally:
        if oppgave.done():
            laas.release()
        else:
            _slipp_naar_ferdig(oppgave, laas, filnavn)
    return Innlasting(datasett_id, resultat.rapport)
