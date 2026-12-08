"""Rang etter FR-19 med WAPE (AD-7).

Rekkefølgen er (1) flaggede produkter (kort historikk eller *ETS taper*) etter
`liste_wape` synkende med `None` sist, (2) uflaggede uten `liste_wape`, (3)
resten etter `liste_wape` synkende. Like verdier sorteres på `produkt_id` med
Pythons `str`-sammenligning. WAPE sammenlignes som brøken
`Fraction(sum_avvik, sum_faktisk)` fra metrikkene, ikke som flyttall, slik at
rekkefølgen er eksakt.

`sett_rang` krever at produktene har vært gjennom `sett_dommer` med de samme
metrikkene (`sjekk_dommer_satt`), ellers `KjoringFeil`.
"""

from collections.abc import Iterable, Mapping
from dataclasses import replace
from fractions import Fraction

from prognos.domene.dommer import LISTE_MODELL, sjekk_dommer_satt
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import BacktestMetrikk, Produkt, Prognosemodell


def _flagget(produkt: Produkt) -> bool:
    return produkt.flagg_kort_historikk or produkt.flagg_ets_taper


def _broek(
    produkt: Produkt,
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]],
) -> Fraction | None:
    """`liste_wape` som eksakt brøk. `KjoringFeil` når den ikke har en metrikk
    bak seg, eller ikke er lik `sum_avvik / sum_faktisk`."""
    if produkt.liste_wape is None:
        return None
    modell = LISTE_MODELL[produkt.backtest_nivaa]
    metrikk = None if modell is None else metrikker.get(produkt.produkt_id, {}).get(modell)
    if metrikk is None or metrikk.sum_faktisk == 0:
        raise KjoringFeil(f"{produkt.produkt_id}: liste_wape uten tilsvarende metrikk")
    if produkt.liste_wape != metrikk.sum_avvik / metrikk.sum_faktisk:
        raise KjoringFeil(f"{produkt.produkt_id}: liste_wape stemmer ikke med metrikken")
    return Fraction(metrikk.sum_avvik, metrikk.sum_faktisk)


def sett_rang(
    produkter: Iterable[Produkt],
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]],
) -> tuple[Produkt, ...]:
    """Sett `rang` = 1…N etter FR-19. Returnerer produktene sortert på `produkt_id`.

    `KjoringFeil` når produktene ikke stemmer med metrikkene (`sjekk_dommer_satt`).
    """
    produkter = sjekk_dommer_satt(produkter, metrikker)

    def noekkel(p: Produkt) -> tuple[int, int, Fraction, str]:
        broek = _broek(p, metrikker)
        if _flagget(p):
            if broek is None:
                return (0, 1, Fraction(0), p.produkt_id)
            return (0, 0, -broek, p.produkt_id)
        if broek is None:
            return (1, 0, Fraction(0), p.produkt_id)
        return (2, 0, -broek, p.produkt_id)

    rekkefoelge = sorted(produkter, key=noekkel)
    rang = {p.produkt_id: nr for nr, p in enumerate(rekkefoelge, start=1)}
    # `sjekk_dommer_satt` gir produktene sortert på `produkt_id`.
    return tuple(replace(p, rang=rang[p.produkt_id]) for p in produkter)
