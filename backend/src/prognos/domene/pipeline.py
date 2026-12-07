"""Pipelinen (AD-1, AD-8): valider → utfylling → nivå → rang → prognose → scenarioer.

Returnerer en `avvist`-rapport eller et `Kjoreresultat` med status `godkjent`.
Backtest, metrikker og dommer kobles inn i Story 5.4. Til da rangeres
produktene uten metrikker.
"""

from itertools import groupby

from prognos.domene.feil import FilAvvist
from prognos.domene.modeller import lag_prognose
from prognos.domene.nivaa import historikklengde, klassifiser, kort_historikk
from prognos.domene.rangering import sett_rang
from prognos.domene.scenario import lag_alle_scenarioer
from prognos.domene.typer import (
    Kjoreresultat,
    ModellVerdier,
    PerNivaa,
    Produkt,
    Sammendrag,
    Valideringsrapport,
)
from prognos.domene.utfylling import fyll_ut
from prognos.domene.validering import avvist_rapport, valider


def _tomt_sammendrag() -> Sammendrag:
    """AD-4 når mengden S er tom: `m = n = 0` og alle `total_*` er `null`."""
    return Sammendrag(
        total_wape=ModellVerdier(sesongnaiv=None, ets=None),
        total_dekning=ModellVerdier(sesongnaiv=None, ets=None),
        n=0,
        m=0,
    )


def kjoer(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
    """Kjør pipelinen på CSV-innholdet (bytes) med filnavnet.

    Returnerer en `avvist`-rapport hvis fila har feil, ellers et `Kjoreresultat`
    med rapportstatus `godkjent`.
    """
    try:
        lest = valider(innhold)
    except FilAvvist as e:
        return avvist_rapport(e.feil)

    siste_maaned = max(rad.maaned for rad in lest.rader if rad.maaned)
    salg, advarsler = fyll_ut(lest.rader, siste_maaned)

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
    # Midlertidig: tomme metrikker til Story 5.4 kobler inn backtesten, så alle
    # `liste_wape` er `None`.
    rangert = sett_rang(produkter, {})
    prognoser = lag_prognose(salg, rangert, siste_maaned)
    scenarioer = lag_alle_scenarioer(prognoser)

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
        sammendrag=_tomt_sammendrag(),
        prognoser=prognoser,
        scenarioer=scenarioer,
    )
