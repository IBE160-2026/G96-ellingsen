"""Prognose per produkt med statsforecast (AD-1, AD-5, AD-6).

Ett `forecast`-kall per `prognosemodell`, over alle produktene med den modellen.
Etter kallet er rekkefølgen fast: endelighet → `rund_ikke_negativ` →
P10 ≤ P50 ≤ P90 → horisont. Modellvalget leses fra `Produkt.prognosemodell`
(`nivaa.py`), så grensene finnes ikke her. `lag_modell`, `inputramme`,
`sjekk_serier`, `rund_p_verdier` og `kjoer_modellkall` brukes også av `backtest.py`.
"""

from collections.abc import Callable, Iterable, Sequence

import numpy as np
import numpy.typing as npt
import pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import AutoETS, SeasonalNaive

from prognos.domene.avrunding import rund_ikke_negativ
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import Produkt, Prognosemaaned, Prognosemodell, Salg
from prognos.domene.utfylling import maaned_fra_indeks, maanedsindeks

HORISONT = 6
INTERVALLNIVAA = 80
SESONGLENGDE = 12
FREKVENS = "MS"

# Modellkolonnen i statsforecast-resultatet per `prognosemodell`.
MODELLNAVN: dict[Prognosemodell, str] = {"ets": "AutoETS", "sesongnaiv": "SeasonalNaive"}
MODELLREKKEFOELGE: tuple[Prognosemodell, ...] = ("ets", "sesongnaiv")


def lag_modell(modell: Prognosemodell) -> AutoETS | SeasonalNaive:
    """Modelloppsettet per `prognosemodell`, felles for prognose og backtest."""
    if modell == "ets":
        return AutoETS(season_length=SESONGLENGDE)
    return SeasonalNaive(season_length=SESONGLENGDE)


def horisont(siste_maaned: str) -> tuple[str, ...]:
    """De `HORISONT` månedene etter `siste_maaned` som `ÅÅÅÅ-MM`."""
    siste = maanedsindeks(siste_maaned)
    return tuple(maaned_fra_indeks(siste + i) for i in range(1, HORISONT + 1))


def maaned_tekst(ds: pd.Timestamp) -> str:
    """Et tidsstempel fra statsforecast som `ÅÅÅÅ-MM`."""
    return f"{ds.year:04d}-{ds.month:02d}"


def p_kolonner(modellnavn: str) -> dict[str, str]:
    """Kolonnene for P10, P50 og P90 i statsforecast-resultatet."""
    return {
        "p10": f"{modellnavn}-lo-{INTERVALLNIVAA}",
        "p50": modellnavn,
        "p90": f"{modellnavn}-hi-{INTERVALLNIVAA}",
    }


def sjekk_kolonner(raa: pd.DataFrame, modellnavn: str, noekler: Sequence[str]) -> None:
    """`noekler` og P-kolonnene finnes i rammen, ellers `KjoringFeil`."""
    paakrevd = (*noekler, *p_kolonner(modellnavn).values())
    mangler = [k for k in paakrevd if k not in raa.columns]
    if mangler:
        raise KjoringFeil(f"{modellnavn}: mangler kolonnene {mangler}")


def rund_p_verdier(
    ramme: pd.DataFrame, modellnavn: str
) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64], npt.NDArray[np.int64]]:
    """Felles etterbehandling av P-verdiene for prognose og backtest (AD-5).

    (1) Alle P-verdier er endelige, (2) `rund_ikke_negativ`, (3) P10 ≤ P50 ≤ P90
    på de avrundede heltallene. Brudd gir `KjoringFeil`. Gir (p10, p50, p90) i
    radrekkefølgen til `ramme`.
    """
    verdier = {
        p: ramme[k].to_numpy(dtype=np.float64) for p, k in p_kolonner(modellnavn).items()
    }

    # (1) Endelighet før avrundingen.
    for p, v in verdier.items():
        if not np.isfinite(v).all():
            raise KjoringFeil(f"{modellnavn}: {p} har NaN eller inf")

    # (2) Nullgrense og avrunding.
    p10, p50, p90 = (rund_ikke_negativ(verdier[p]) for p in ("p10", "p50", "p90"))

    # (3) Rekkefølgen på de avrundede heltallene.
    if not ((p10 <= p50) & (p50 <= p90)).all():
        raise KjoringFeil(f"{modellnavn}: P10 ≤ P50 ≤ P90 holder ikke")
    return p10, p50, p90


def etterbehandle(
    raa: pd.DataFrame,
    modellnavn: str,
    produkt_ider: Sequence[str],
    maaneder: tuple[str, ...],
) -> dict[str, tuple[Prognosemaaned, ...]]:
    """Gjør det rå statsforecast-resultatet om til avrundede prognoser.

    (1)–(3) i `rund_p_verdier`, så (4) hvert produkt har nøyaktig `maaneder`.
    Brudd gir `KjoringFeil`.
    """
    sjekk_kolonner(raa, modellnavn, ("unique_id", "ds"))
    ramme = raa.sort_values(["unique_id", "ds"], kind="stable").reset_index(drop=True)
    p10, p50, p90 = rund_p_verdier(ramme, modellnavn)

    # (4) Horisonten og produktene.
    unike = ramme["unique_id"].astype(str).to_numpy()
    if sorted(set(unike)) != sorted(produkt_ider):
        raise KjoringFeil(f"{modellnavn}: produktene i resultatet stemmer ikke")

    resultat: dict[str, tuple[Prognosemaaned, ...]] = {}
    for produkt_id in sorted(produkt_ider):
        rader = np.flatnonzero(unike == produkt_id)
        mnd = tuple(maaned_tekst(pd.Timestamp(ds)) for ds in ramme["ds"].iloc[rader])
        if mnd != maaneder:
            raise KjoringFeil(f"{modellnavn}: feil horisont for {produkt_id}: {mnd}")
        resultat[produkt_id] = tuple(
            Prognosemaaned(m, int(p10[i]), int(p50[i]), int(p90[i]))
            for m, i in zip(mnd, rader, strict=True)
        )
    return resultat


def inputramme(salg: Iterable[Salg], produkt_ider: Sequence[str]) -> pd.DataFrame:
    """Inputrammen til statsforecast (`unique_id`, `ds`, `y`), sortert på produkt og måned."""
    ider = set(produkt_ider)
    rader = sorted(
        ((s.produkt_id, s.maaned, s.antall) for s in salg if s.produkt_id in ider),
        key=lambda r: (r[0], r[1]),
    )
    return pd.DataFrame(
        {
            "unique_id": [r[0] for r in rader],
            "ds": [pd.Timestamp(f"{r[1]}-01") for r in rader],
            "y": [float(r[2]) for r in rader],
        }
    )


def kjoer_modellkall(
    modell: Prognosemodell,
    df: pd.DataFrame,
    kall: Callable[[StatsForecast, pd.DataFrame], pd.DataFrame],
) -> pd.DataFrame:
    """Lag `StatsForecast` for `modell` og kjør `kall` på `df`.

    Et unntak fra modelloppsettet eller modellkallet er en kjøringsfeil
    (beslutningsloggen 2026-12-05) og gir `KjoringFeil` med årsaken i
    `__cause__`. En `KjoringFeil` slippes gjennom uendret.
    """
    try:
        sf = StatsForecast(models=[lag_modell(modell)], freq=FREKVENS, n_jobs=1)
        return kall(sf, df)
    except KjoringFeil:
        raise
    except Exception as e:
        raise KjoringFeil(f"{MODELLNAVN[modell]}: modellkallet feilet") from e


def sjekk_serier(salg: Iterable[Salg], produkt_ider: Sequence[str], siste_maaned: str) -> None:
    """Hver serie er sammenhengende, uten duplikater, og slutter i `siste_maaned`."""
    ider = set(produkt_ider)
    indekser: dict[str, list[int]] = {p: [] for p in produkt_ider}
    for s in salg:
        if s.produkt_id in ider:
            indekser[s.produkt_id].append(maanedsindeks(s.maaned))
    siste = maanedsindeks(siste_maaned)
    for produkt_id in produkt_ider:
        serie = sorted(indekser[produkt_id])
        if not serie or serie[-1] != siste:
            raise KjoringFeil(f"Serien for {produkt_id} slutter ikke i {siste_maaned}")
        if serie != list(range(serie[0], siste + 1)):
            raise KjoringFeil(f"Serien for {produkt_id} har hull eller duplikate måneder")


def lag_prognose(
    salg: Iterable[Salg], produkter: Iterable[Produkt], siste_maaned: str
) -> dict[str, tuple[Prognosemaaned, ...]]:
    """Prognose for alle produktene, sortert på `produkt_id`.

    Produkter uten `prognosemodell` (nivå `ingen`) får `()`. Har serien til et
    produkt med modell hull eller duplikate måneder, eller slutter den ikke i
    `siste_maaned`, gir det `KjoringFeil` (walkthrough 2026-12-05).
    """
    salg = tuple(salg)
    sortert = sorted(produkter, key=lambda p: p.produkt_id)
    maaneder = horisont(siste_maaned)
    resultat: dict[str, tuple[Prognosemaaned, ...]] = {p.produkt_id: () for p in sortert}
    sjekk_serier(salg, [p.produkt_id for p in sortert if p.prognosemodell], siste_maaned)

    for modell in MODELLREKKEFOELGE:
        ider = [p.produkt_id for p in sortert if p.prognosemodell == modell]
        if not ider:
            continue
        raa = kjoer_modellkall(
            modell,
            inputramme(salg, ider),
            lambda sf, df: sf.forecast(df=df, h=HORISONT, level=[INTERVALLNIVAA]),
        )
        resultat.update(etterbehandle(raa, MODELLNAVN[modell], ider, maaneder))

    return {produkt_id: resultat[produkt_id] for produkt_id in sorted(resultat)}
