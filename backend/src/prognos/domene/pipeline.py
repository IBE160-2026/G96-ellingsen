"""Pipelinen (AD-1, AD-2, AD-8): validering, utfylling, klassifisering, prognose,
scenarioer, backtest, metrikker, dommer, rang og sammendrag.

Returnerer en `avvist`-rapport eller et `Kjoreresultat` med status `godkjent`.
Kjøretiden for hvert steg logges på INFO fra loggeren `prognos.domene.pipeline`.
"""

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from itertools import groupby

from prognos.domene.backtest import lag_backtest
from prognos.domene.dommer import sett_dommer
from prognos.domene.feil import FilAvvist
from prognos.domene.metrikker import lag_metrikker, lag_sammendrag
from prognos.domene.modeller import lag_prognose
from prognos.domene.nivaa import historikklengde, klassifiser, kort_historikk
from prognos.domene.rangering import sett_rang
from prognos.domene.scenario import lag_alle_scenarioer
from prognos.domene.typer import (
    Kjoreresultat,
    PerNivaa,
    Produkt,
    Salg,
    Valideringsrapport,
)
from prognos.domene.utfylling import fyll_ut
from prognos.domene.validering import avvist_rapport, valider

logger = logging.getLogger(__name__)


@contextmanager
def _steg(navn: str) -> Iterator[None]:
    """Logg kjøretiden for steget på INFO når det er ferdig uten unntak."""
    start = time.perf_counter()
    yield
    logger.info("Pipelinesteg %s: %.3f s", navn, time.perf_counter() - start)


def _klassifiser(salg: tuple[Salg, ...], siste_maaned: str) -> list[Produkt]:
    """Lag produktene fra `salg` (sortert på `produkt_id` og `maaned`) med nivå og flagg,
    `rang=0`."""
    produkter: list[Produkt] = []
    # `salg` er sortert på `produkt_id` og `maaned`, så første rad er første måned.
    for produkt_id, rader in groupby(salg, key=lambda s: s.produkt_id):
        lengde = historikklengde(next(rader).maaned, siste_maaned)
        nivaa, modell, backtest = klassifiser(lengde)
        produkter.append(
            Produkt(
                produkt_id=produkt_id,
                historikklengde=lengde,
                historikknivaa=nivaa,
                prognosemodell=modell,
                backtest_nivaa=backtest,
                dommer=None,
                flagg_kort_historikk=kort_historikk(nivaa),
                flagg_ets_taper=False,
                liste_wape=None,
                rang=0,
            )
        )
    return produkter


def kjoer(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
    """Kjør pipelinen på CSV-innholdet (bytes) med filnavnet.

    Returnerer en `avvist`-rapport hvis fila har feil, ellers et `Kjoreresultat`
    med rapportstatus `godkjent`.
    """
    try:
        with _steg("validering"):
            lest = valider(innhold)
    except FilAvvist as e:
        return avvist_rapport(e.feil)

    siste_maaned = max(rad.maaned for rad in lest.rader if rad.maaned)
    with _steg("utfylling"):
        salg, advarsler = fyll_ut(lest.rader, siste_maaned)
    with _steg("klassifisering"):
        produkter = _klassifiser(salg, siste_maaned)
    with _steg("prognose"):
        prognoser = lag_prognose(salg, produkter, siste_maaned)
    with _steg("scenarioer"):
        scenarioer = lag_alle_scenarioer(prognoser)
    with _steg("backtest"):
        backtest = lag_backtest(salg, produkter, siste_maaned)
    with _steg("metrikker"):
        metrikker = lag_metrikker(backtest)
    with _steg("dommer"):
        med_dommer = sett_dommer(produkter, metrikker)
    with _steg("rang"):
        rangert = sett_rang(med_dommer, metrikker)
    with _steg("sammendrag"):
        sammendrag = lag_sammendrag(rangert, metrikker)

    per_nivaa = PerNivaa(
        ingen=sum(p.historikknivaa == "ingen" for p in rangert),
        sesongnaiv=sum(p.historikknivaa == "sesongnaiv" for p in rangert),
        ets=sum(p.historikknivaa == "ets" for p in rangert),
    )
    rapport = Valideringsrapport(
        status="godkjent",
        feil=[],
        advarsler=advarsler,
        antall_produkter=len(rangert),
        per_nivaa=per_nivaa,
        antall_kort_historikk=per_nivaa.ingen + per_nivaa.sesongnaiv,
    )
    return Kjoreresultat(
        filnavn=filnavn,
        skilletegn=lest.skilletegn,
        siste_maaned=siste_maaned,
        salg=salg,
        produkter=rangert,
        rapport=rapport,
        sammendrag=sammendrag,
        prognoser=prognoser,
        scenarioer=scenarioer,
        backtest=backtest,
        metrikker=metrikker,
    )
