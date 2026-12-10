"""Rullerende backtest per produkt med statsforecast (AD-1, AD-5, AD-6).

Ett `cross_validation`-kall per modell, over alle produktene som backtestes med
den: `sesongnaiv` for `backtest_nivaa` ∈ {`sesongnaiv`, `begge`}, `ets` for
`begge`. Grensene leses bare fra `Produkt.backtest_nivaa` (`nivaa.py`).
Modelloppsettet, inputrammen og etterbehandlingen av P-verdiene er de samme
som i prognosen (`modeller.py`).
"""

from collections.abc import Iterable, Mapping, Sequence

import numpy as np
import pandas as pd
from statsforecast import StatsForecast

from prognos.domene.feil import KjoringFeil
from prognos.domene.modeller import (
    INTERVALLNIVAA,
    MODELLNAVN,
    MODELLREKKEFOELGE,
    inputramme,
    kjoer_modellkall,
    maaned_tekst,
    rund_p_verdier,
    sjekk_kolonner,
    sjekk_serier,
)
from prognos.domene.typer import (
    BacktestNivaa,
    BacktestPunkt,
    Produkt,
    Prognosemodell,
    Salg,
)
from prognos.domene.utfylling import maaned_fra_indeks, maanedsindeks

ANTALL_VINDUER = 6
BACKTEST_HORISONT = 1
STEG = 1

# Modellene som backtestes per `backtest_nivaa` (AD-6).
BACKTEST_MODELLER: dict[BacktestNivaa, tuple[Prognosemodell, ...]] = {
    "ingen": (),
    "sesongnaiv": ("sesongnaiv",),
    "begge": ("ets", "sesongnaiv"),
}


def backtest_maaneder(siste_maaned: str) -> tuple[str, ...]:
    """De `ANTALL_VINDUER` siste månedene til og med `siste_maaned`, stigende."""
    siste = maanedsindeks(siste_maaned)
    return tuple(maaned_fra_indeks(siste - i) for i in range(ANTALL_VINDUER - 1, -1, -1))


def etterbehandle_backtest(
    raa: pd.DataFrame,
    modellnavn: str,
    produkt_ider: Sequence[str],
    maaneder: tuple[str, ...],
    faktisk: Mapping[tuple[str, str], int],
) -> dict[str, tuple[BacktestPunkt, ...]]:
    """Gjør det rå `cross_validation`-resultatet om til backtest-punkter.

    P-verdiene går gjennom samme etterbehandling som prognosen
    (`rund_p_verdier`). Deretter må produktene være `produkt_ider`, hvert produkt ha
    nøyaktig `maaneder` med `maaned` = `opprinnelse` + 1, og `faktisk` ha en
    verdi per (`produkt_id`, `maaned`). Brudd gir `KjoringFeil`. `avvik` og
    `i_spenn` regnes fra de avrundede heltallene.
    """
    sjekk_kolonner(raa, modellnavn, ("unique_id", "ds", "cutoff"))
    ramme = raa.sort_values(["unique_id", "ds"], kind="stable").reset_index(drop=True)
    p10, p50, p90 = rund_p_verdier(ramme, modellnavn)

    unike = ramme["unique_id"].astype(str).to_numpy()
    if sorted(set(unike)) != sorted(produkt_ider):
        raise KjoringFeil(f"{modellnavn}: produktene i backtesten stemmer ikke")

    resultat: dict[str, tuple[BacktestPunkt, ...]] = {}
    for produkt_id in sorted(produkt_ider):
        rader = np.flatnonzero(unike == produkt_id)
        mnd = tuple(maaned_tekst(pd.Timestamp(ds)) for ds in ramme["ds"].iloc[rader])
        if mnd != maaneder:
            raise KjoringFeil(f"{modellnavn}: feil backtest-måneder for {produkt_id}: {mnd}")
        opprinnelser = tuple(
            maaned_tekst(pd.Timestamp(c)) for c in ramme["cutoff"].iloc[rader]
        )
        punkter: list[BacktestPunkt] = []
        for m, o, i in zip(mnd, opprinnelser, rader, strict=True):
            if maanedsindeks(m) != maanedsindeks(o) + 1:
                raise KjoringFeil(
                    f"{modellnavn}: {produkt_id} {m} har opprinnelse {o}, ikke måneden før"
                )
            if (produkt_id, m) not in faktisk:
                raise KjoringFeil(f"{modellnavn}: mangler faktisk salg for {produkt_id} {m}")
            f = int(faktisk[(produkt_id, m)])
            lav, mid, hoey = int(p10[i]), int(p50[i]), int(p90[i])
            punkter.append(
                BacktestPunkt(
                    maaned=m,
                    opprinnelse=o,
                    faktisk=f,
                    p10=lav,
                    p50=mid,
                    p90=hoey,
                    avvik=abs(f - mid),
                    i_spenn=lav <= f <= hoey,
                )
            )
        resultat[produkt_id] = tuple(punkter)
    return resultat


def _cross_validation(sf: StatsForecast, df: pd.DataFrame) -> pd.DataFrame:
    return sf.cross_validation(
        df=df,
        h=BACKTEST_HORISONT,
        n_windows=ANTALL_VINDUER,
        step_size=STEG,
        level=[INTERVALLNIVAA],
    )


def lag_backtest(
    salg: Iterable[Salg], produkter: Iterable[Produkt], siste_maaned: str
) -> dict[str, dict[Prognosemodell, tuple[BacktestPunkt, ...]]]:
    """Backtest for alle produktene, sortert på `produkt_id`.

    Hvert produkt har en nøkkel. Det indre oppslaget har bare modellene som er
    backtestet etter `backtest_nivaa` (`{}` for `ingen`), hver med de
    `ANTALL_VINDUER` siste månedene stigende. Har serien til et backtestet
    produkt hull eller duplikate måneder, eller slutter den ikke i
    `siste_maaned`, gir det `KjoringFeil`.
    """
    salg = tuple(salg)
    sortert = sorted(produkter, key=lambda p: p.produkt_id)
    maaneder = backtest_maaneder(siste_maaned)
    resultat: dict[str, dict[Prognosemodell, tuple[BacktestPunkt, ...]]] = {
        p.produkt_id: {} for p in sortert
    }
    backtestet = [p.produkt_id for p in sortert if BACKTEST_MODELLER[p.backtest_nivaa]]
    sjekk_serier(salg, backtestet, siste_maaned)

    ider_backtestet = set(backtestet)
    mnd_mengde = set(maaneder)
    faktisk = {
        (s.produkt_id, s.maaned): s.antall
        for s in salg
        if s.produkt_id in ider_backtestet and s.maaned in mnd_mengde
    }

    for modell in MODELLREKKEFOELGE:
        ider = [p.produkt_id for p in sortert if modell in BACKTEST_MODELLER[p.backtest_nivaa]]
        if not ider:
            continue
        raa = kjoer_modellkall(modell, inputramme(salg, ider), _cross_validation)
        punkter = etterbehandle_backtest(raa, MODELLNAVN[modell], ider, maaneder, faktisk)
        for produkt_id, p in punkter.items():
            resultat[produkt_id][modell] = p

    return {produkt_id: resultat[produkt_id] for produkt_id in sorted(resultat)}
