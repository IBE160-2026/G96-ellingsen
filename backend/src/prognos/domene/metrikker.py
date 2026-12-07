"""WAPE, intervalldekning og totaler fra backtest-punktene (AD-1, AD-4).

Metrikkene regnes fra de lagrede `avvik` og `i_spenn` i punktene. Totalene
regnes over mengden S: produktene med `backtest_nivaa = begge` og
`sum_faktisk > 0`. Total WAPE er Σ sum_avvik / Σ sum_faktisk over S, ikke
snittet av WAPE per produkt. Brøkene rundes ikke av.
"""

from collections.abc import Iterable, Mapping, Sequence

from prognos.domene.backtest import ANTALL_VINDUER, BACKTEST_MODELLER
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

    Produktene og metrikkene må stemme overens: samme `produkt_id`-er, og
    modellene for hvert produkt lik `BACKTEST_MODELLER[backtest_nivaa]`.
    Ellers `KjoringFeil`. Tom S gir `m = n = 0` og `None` i alle totalene.
    """
    sortert = sorted(produkter, key=lambda p: p.produkt_id)
    ider = [p.produkt_id for p in sortert]
    if len(set(ider)) != len(ider):
        raise KjoringFeil("duplikate produkter i sammendraget")
    if set(ider) != set(metrikker):
        mangler = sorted(set(ider) - set(metrikker))
        ekstra = sorted(set(metrikker) - set(ider))
        raise KjoringFeil(
            f"produktene og metrikkene stemmer ikke: mangler {mangler}, ekstra {ekstra}"
        )

    s: list[tuple[Produkt, Mapping[Prognosemodell, BacktestMetrikk]]] = []
    for p in sortert:
        per_modell = metrikker[p.produkt_id]
        forventet = set(BACKTEST_MODELLER[p.backtest_nivaa])
        if set(per_modell) != forventet:
            raise KjoringFeil(
                f"{p.produkt_id}: metrikker for {sorted(per_modell)}, "
                f"forventet {sorted(forventet)} for backtest_nivaa {p.backtest_nivaa}"
            )
        if p.backtest_nivaa != "begge":
            continue
        # `faktisk` kommer fra samme salg, så sum_faktisk er lik for begge modellene.
        if per_modell["ets"].sum_faktisk != per_modell["sesongnaiv"].sum_faktisk:
            raise KjoringFeil(f"{p.produkt_id}: sum_faktisk er ulik for modellene")
        if per_modell["sesongnaiv"].sum_faktisk > 0:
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
