"""Story 5.3: rang etter FR-19 med WAPE som brøk (AD-7).

Story 3.3 testet rangen uten WAPE. Den delen er de to første testene.
"""

from dataclasses import replace

import pytest

from prognos.domene.dommer import sett_dommer
from prognos.domene.feil import KjoringFeil
from prognos.domene.nivaa import klassifiser, kort_historikk
from prognos.domene.rangering import sett_rang
from prognos.domene.typer import BacktestMetrikk, Produkt


def _produkt(produkt_id: str, lengde: int) -> Produkt:
    nivaa, modell, backtest = klassifiser(lengde)
    return Produkt(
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


def _m(sum_faktisk: int, sum_avvik: int) -> BacktestMetrikk:
    wape = None if sum_faktisk == 0 else sum_avvik / sum_faktisk
    return BacktestMetrikk(6, sum_faktisk, sum_avvik, wape, 3, 0.5)


def _rekkefoelge(produkter: tuple[Produkt, ...]) -> list[str]:
    return [p.produkt_id for p in sorted(produkter, key=lambda p: p.rang)]


def test_uten_wape_flaggede_foerst_og_saa_produkt_id_som_str() -> None:
    produkter = [_produkt("P-9", 36), _produkt("P-10", 36), _produkt("P-2", 12), _produkt("P-11", 12)]
    rangert = sett_rang(produkter, {})
    assert _rekkefoelge(rangert) == ["P-11", "P-2", "P-10", "P-9"]
    # Produktene selv returneres sortert på `produkt_id`.
    assert [(p.produkt_id, p.rang) for p in rangert] == [
        ("P-10", 3),
        ("P-11", 1),
        ("P-2", 2),
        ("P-9", 4),
    ]


def test_ets_taper_alene_gir_flagget() -> None:
    ets_taper = replace(_produkt("P-9", 36), flagg_ets_taper=True)
    rangert = sett_rang([_produkt("P-1", 36), ets_taper], {})
    assert [(p.produkt_id, p.rang) for p in rangert] == [("P-1", 2), ("P-9", 1)]


def test_fr19_alle_gruppene() -> None:
    """Gruppe 1: flaggede etter WAPE synkende, `None` sist. Gruppe 2: uflaggede
    uten WAPE. Gruppe 3: resten etter WAPE synkende. Like verdier på `produkt_id`.

        K-20  kort historikk (20 mnd), baseline 15/30 = 0,5      gruppe 1
        K-19  kort historikk (19 mnd), baseline 1/2   = 0,5      gruppe 1 (lik K-20)
        T-1   ETS taper, ETS 9/10 = 0,9                         gruppe 1
        K-12  kort historikk (12 mnd), ingen backtest → None     gruppe 1, sist
        N-0   begge uten salg → None                            gruppe 2
        U-7   ETS slår, ETS 7/10 = 0,7                          gruppe 3
        U-2b  ETS slår, ETS 2/10 = 0,2                          gruppe 3
        U-2a  ETS slår, ETS 1/5  = 0,2                          gruppe 3 (lik U-2b)
        L-24  bare baseline (24 mnd), 3/10 = 0,3                gruppe 3
    """
    produkter = [
        _produkt("K-20", 20),
        _produkt("K-19", 19),
        _produkt("T-1", 36),
        _produkt("K-12", 12),
        _produkt("N-0", 36),
        _produkt("U-7", 36),
        _produkt("U-2b", 36),
        _produkt("U-2a", 36),
        _produkt("L-24", 24),
    ]
    metrikker = {
        "K-20": {"sesongnaiv": _m(30, 15)},
        "K-19": {"sesongnaiv": _m(2, 1)},
        "T-1": {"ets": _m(10, 9), "sesongnaiv": _m(10, 3)},
        "K-12": {},
        "N-0": {"ets": _m(0, 4), "sesongnaiv": _m(0, 1)},
        "U-7": {"ets": _m(10, 7), "sesongnaiv": _m(10, 8)},
        "U-2b": {"ets": _m(10, 2), "sesongnaiv": _m(10, 3)},
        "U-2a": {"ets": _m(5, 1), "sesongnaiv": _m(5, 2)},
        "L-24": {"sesongnaiv": _m(10, 3)},
    }
    rangert = sett_rang(sett_dommer(produkter, metrikker), metrikker)
    assert _rekkefoelge(rangert) == [
        "T-1",
        "K-19",
        "K-20",
        "K-12",
        "N-0",
        "U-7",
        "L-24",
        "U-2a",
        "U-2b",
    ]
    assert sorted(p.rang for p in rangert) == list(range(1, 10))
    assert [p.produkt_id for p in rangert] == sorted(p.produkt_id for p in produkter)


def test_like_flyttall_ordnes_etter_broeken() -> None:
    """1/3 og 10¹⁶/(3·10¹⁶ + 1) er samme `float`, men 1/3 er størst.
    Som flyttall ville de vært like, og A kommet før B på `produkt_id`."""
    stor = 10**16
    assert 1 / 3 == stor / (3 * stor + 1)
    produkter = [_produkt("A", 24), _produkt("B", 24)]
    metrikker = {"A": {"sesongnaiv": _m(3 * stor + 1, stor)}, "B": {"sesongnaiv": _m(3, 1)}}
    rangert = sett_rang(sett_dommer(produkter, metrikker), metrikker)
    assert _rekkefoelge(rangert) == ["B", "A"]


def test_resultatet_avhenger_ikke_av_rekkefoelgen() -> None:
    produkter = [_produkt("b", 24), _produkt("a", 24), _produkt("c", 12)]
    metrikker = {"a": {"sesongnaiv": _m(10, 1)}, "b": {"sesongnaiv": _m(10, 2)}, "c": {}}
    med_dommer = sett_dommer(produkter, metrikker)
    assert sett_rang(med_dommer, metrikker) == sett_rang(tuple(reversed(med_dommer)), metrikker)


@pytest.mark.parametrize(
    ("produkt", "metrikker"),
    [
        # liste_wape uten metrikk for produktet
        (replace(_produkt("a", 24), liste_wape=0.5), {}),
        # liste_wape uten metrikk for listemodellen
        (replace(_produkt("a", 36), liste_wape=0.5), {"a": {"sesongnaiv": _m(10, 5)}}),
        # liste_wape ulik sum_avvik / sum_faktisk
        (replace(_produkt("a", 24), liste_wape=0.5), {"a": {"sesongnaiv": _m(3, 1)}}),
        # liste_wape ved backtest_nivaa ingen
        (replace(_produkt("a", 12), liste_wape=0.5), {"a": {"sesongnaiv": _m(10, 5)}}),
        # liste_wape når sum_faktisk = 0
        (replace(_produkt("a", 24), liste_wape=0.0), {"a": {"sesongnaiv": _m(0, 0)}}),
    ],
)
def test_liste_wape_uten_tilsvarende_metrikk(
    produkt: Produkt, metrikker: dict  # type: ignore[type-arg]
) -> None:
    with pytest.raises(KjoringFeil):
        sett_rang([produkt], metrikker)
