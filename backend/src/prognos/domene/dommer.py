"""Dommer, flagget *ETS taper* og `liste_wape` fra metrikkene (AD-7, FR-17).

`dommer` sammenligner heltallene `sum_avvik` for ETS og sesongnaiv, aldri WAPE
som flyttall. `prognosemodell` endres aldri: ETS beholdes selv når den taper.
Modulen importerer ikke `metrikker.py`, så `metrikker.py` kan bruke den.
"""

from collections.abc import Iterable, Mapping
from dataclasses import replace

from prognos.domene.backtest import BACKTEST_MODELLER
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import (
    BacktestMetrikk,
    BacktestNivaa,
    Dommer,
    Produkt,
    Prognosemodell,
)

# Modellen som gir `liste_wape` per `backtest_nivaa` (AD-7).
LISTE_MODELL: dict[BacktestNivaa, Prognosemodell | None] = {
    "ingen": None,
    "sesongnaiv": "sesongnaiv",
    "begge": "ets",
}


def sjekk_samsvar(
    produkter: Iterable[Produkt],
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]],
) -> tuple[Produkt, ...]:
    """Sjekk at produktene og metrikkene stemmer overens. Returnerer produktene
    sortert på `produkt_id`.

    Samme `produkt_id`-er, ingen duplikater, modellene for hvert produkt lik
    `BACKTEST_MODELLER[backtest_nivaa]`, og lik `sum_faktisk` for modellene ved
    `begge`. Ellers `KjoringFeil`.
    """
    sortert = tuple(sorted(produkter, key=lambda p: p.produkt_id))
    ider = [p.produkt_id for p in sortert]
    if len(set(ider)) != len(ider):
        raise KjoringFeil("duplikate produkter")
    if set(ider) != set(metrikker):
        mangler = sorted(set(ider) - set(metrikker))
        ekstra = sorted(set(metrikker) - set(ider))
        raise KjoringFeil(
            f"produktene og metrikkene stemmer ikke: mangler {mangler}, ekstra {ekstra}"
        )
    for p in sortert:
        per_modell = metrikker[p.produkt_id]
        forventet = set(BACKTEST_MODELLER[p.backtest_nivaa])
        if set(per_modell) != forventet:
            raise KjoringFeil(
                f"{p.produkt_id}: metrikker for {sorted(per_modell)}, "
                f"forventet {sorted(forventet)} for backtest_nivaa {p.backtest_nivaa}"
            )
        # `faktisk` kommer fra samme salg, så sum_faktisk er lik for begge modellene.
        if (
            p.backtest_nivaa == "begge"
            and per_modell["ets"].sum_faktisk != per_modell["sesongnaiv"].sum_faktisk
        ):
            raise KjoringFeil(f"{p.produkt_id}: sum_faktisk er ulik for modellene")
    return sortert


def regn_dommer(
    backtest_nivaa: BacktestNivaa,
    per_modell: Mapping[Prognosemodell, BacktestMetrikk],
) -> Dommer | None:
    """`None` uten `begge`, `kan_ikke_sammenlignes` når sum_faktisk = 0, ellers
    heltallene `sum_avvik[ets]` mot `sum_avvik[sesongnaiv]` (AD-7).

    Forutsetter at samsvaret er sjekket med `sjekk_samsvar`: ved `begge` må
    `per_modell` ha begge modellene med lik `sum_faktisk`.
    """
    if backtest_nivaa != "begge":
        return None
    ets = per_modell["ets"]
    baseline = per_modell["sesongnaiv"]
    if baseline.sum_faktisk == 0:
        return "kan_ikke_sammenlignes"
    if ets.sum_avvik < baseline.sum_avvik:
        return "ets_slaar"
    if ets.sum_avvik > baseline.sum_avvik:
        return "ets_taper"
    return "lik"


def sjekk_dommer_satt(
    produkter: Iterable[Produkt],
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]],
) -> tuple[Produkt, ...]:
    """Sjekk at produktene har vært gjennom `sett_dommer` med disse metrikkene.
    Returnerer produktene sortert på `produkt_id`.

    Krever `sjekk_samsvar`, og for hvert produkt at `dommer` er lik
    `regn_dommer`, `flagg_ets_taper` er lik (`dommer == "ets_taper"`) og
    `liste_wape` er lik `wape` for `LISTE_MODELL[backtest_nivaa]` (eller
    `None`). Ellers `KjoringFeil`.
    """
    sortert = sjekk_samsvar(produkter, metrikker)
    for p in sortert:
        per_modell = metrikker[p.produkt_id]
        dommer = regn_dommer(p.backtest_nivaa, per_modell)
        if p.dommer != dommer:
            raise KjoringFeil(
                f"{p.produkt_id}: dommer {p.dommer!r} stemmer ikke med metrikkene ({dommer!r})"
            )
        if p.flagg_ets_taper != (p.dommer == "ets_taper"):
            raise KjoringFeil(
                f"{p.produkt_id}: flagg_ets_taper {p.flagg_ets_taper!r} stemmer ikke med "
                f"dommer {p.dommer!r}"
            )
        modell = LISTE_MODELL[p.backtest_nivaa]
        forventet_wape = None if modell is None else per_modell[modell].wape
        if p.liste_wape != forventet_wape:
            raise KjoringFeil(
                f"{p.produkt_id}: liste_wape {p.liste_wape!r} stemmer ikke med metrikken "
                f"({forventet_wape!r})"
            )
    return sortert


def sett_dommer(
    produkter: Iterable[Produkt],
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]],
) -> tuple[Produkt, ...]:
    """Sett `dommer`, `flagg_ets_taper` og `liste_wape`. Returnerer produktene
    sortert på `produkt_id`. `KjoringFeil` når produktene og metrikkene ikke
    stemmer overens."""
    resultat: list[Produkt] = []
    for p in sjekk_samsvar(produkter, metrikker):
        per_modell = metrikker[p.produkt_id]
        dommer = regn_dommer(p.backtest_nivaa, per_modell)
        modell = LISTE_MODELL[p.backtest_nivaa]
        resultat.append(
            replace(
                p,
                dommer=dommer,
                flagg_ets_taper=dommer == "ets_taper",
                liste_wape=None if modell is None else per_modell[modell].wape,
            )
        )
    return tuple(resultat)
