"""WAPE, intervalldekning og totaler fra backtest-punktene (AD-1, AD-4).

Metrikkene regnes fra de lagrede `avvik` og `i_spenn` i punktene. Totalene
regnes over mengden S: produktene med `backtest_nivaa = begge` og
`sum_faktisk > 0`. Total WAPE er Σ sum_avvik / Σ sum_faktisk over S, ikke
snittet av WAPE per produkt. Brøkene rundes ikke av.
"""

from collections.abc import Iterable, Mapping, Sequence

from prognos.domene.backtest import ANTALL_VINDUER
from prognos.domene.dommer import regn_dommer, sjekk_samsvar
from prognos.domene.feil import KjoringFeil
from prognos.domene.modeller import MODELLREKKEFOELGE
from prognos.domene.typer import (
    BacktestMetrikk,
    BacktestPunkt,
    ModellVerdier,
    Produkt,
    Prognosemodell,
    Sammendrag,
)


def regn_metrikk(punkter: Sequence[BacktestPunkt]) -> BacktestMetrikk:
    """Metrikken for én modell og ett produkt. Krever nøyaktig `ANTALL_VINDUER` punkter."""
    if len(punkter) != ANTALL_VINDUER:
        raise KjoringFeil(
            f"backtesten har {len(punkter)} punkter, ikke {ANTALL_VINDUER}"
        )
    antall_punkt = len(punkter)
    sum_faktisk = sum(p.faktisk for p in punkter)
    sum_avvik = sum(p.avvik for p in punkter)
    antall_treff = sum(1 for p in punkter if p.i_spenn)
    return BacktestMetrikk(
        antall_punkt=antall_punkt,
        sum_faktisk=sum_faktisk,
        sum_avvik=sum_avvik,
        wape=None if sum_faktisk == 0 else sum_avvik / sum_faktisk,
        antall_treff=antall_treff,
        dekning=antall_treff / antall_punkt,
    )


def lag_metrikker(
    backtest: Mapping[str, Mapping[Prognosemodell, Sequence[BacktestPunkt]]],
) -> dict[str, dict[Prognosemodell, BacktestMetrikk]]:
    """Metrikker per produkt og backtestet modell, sortert på `produkt_id`.

    Samme form som `lag_backtest`: en nøkkel per produkt, og bare modellene som
    finnes i backtesten (`{}` for produkter uten backtest).
    """
    resultat: dict[str, dict[Prognosemodell, BacktestMetrikk]] = {}
    for produkt_id in sorted(backtest):
        per_modell = backtest[produkt_id]
        ukjente = set(per_modell) - set(MODELLREKKEFOELGE)
        if ukjente:
            raise KjoringFeil(f"ukjent modell i backtesten for {produkt_id}: {sorted(ukjente)}")
        resultat[produkt_id] = {
            modell: regn_metrikk(per_modell[modell])
            for modell in MODELLREKKEFOELGE
            if modell in per_modell
        }
    return resultat


def lag_sammendrag(
    produkter: Iterable[Produkt],
    metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]],
) -> Sammendrag:
    """Totalene over S (AD-4). `m` = |S|, `n` = antall i S med `dommer = ets_slaar`.

    Produktene og metrikkene må stemme overens (`sjekk_samsvar`), og `dommer`
    for hvert produkt må være lik `regn_dommer` fra metrikkene. Ellers
    `KjoringFeil`. Tom S gir `m = n = 0` og `None` i alle totalene.
    """
    s: list[tuple[Produkt, Mapping[Prognosemodell, BacktestMetrikk]]] = []
    for p in sjekk_samsvar(produkter, metrikker):
        per_modell = metrikker[p.produkt_id]
        # Vakten: `n` leses fra `dommer`, så dommeren må stemme med metrikkene.
        forventet_dommer = regn_dommer(p.backtest_nivaa, per_modell)
        if p.dommer != forventet_dommer:
            raise KjoringFeil(
                f"{p.produkt_id}: dommer {p.dommer!r} stemmer ikke med metrikkene "
                f"({forventet_dommer!r})"
            )
        if p.backtest_nivaa == "begge" and per_modell["sesongnaiv"].sum_faktisk > 0:
            s.append((p, per_modell))

    def total(modell: Prognosemodell) -> tuple[float | None, float | None]:
        if not s:
            return None, None
        sum_avvik = sum(pm[modell].sum_avvik for _, pm in s)
        sum_faktisk = sum(pm[modell].sum_faktisk for _, pm in s)
        antall_treff = sum(pm[modell].antall_treff for _, pm in s)
        antall_punkt = sum(pm[modell].antall_punkt for _, pm in s)
        return sum_avvik / sum_faktisk, antall_treff / antall_punkt

    wape_sn, dekning_sn = total("sesongnaiv")
    wape_ets, dekning_ets = total("ets")
    return Sammendrag(
        total_wape=ModellVerdier(sesongnaiv=wape_sn, ets=wape_ets),
        total_dekning=ModellVerdier(sesongnaiv=dekning_sn, ets=dekning_ets),
        n=sum(1 for p, _ in s if p.dommer == "ets_slaar"),
        m=len(s),
    )
