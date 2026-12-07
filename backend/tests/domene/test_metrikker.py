"""Story 5.2: metrikker og sammendrag (AD-4). Resten av I/O-matrisen.

Den håndregnede fasiten står i `tests/fasit/test_backtest_fasit.py`.
"""

import pytest

from prognos.domene.feil import KjoringFeil
from prognos.domene.metrikker import lag_metrikker, lag_sammendrag, regn_metrikk
from prognos.domene.nivaa import klassifiser, kort_historikk
from prognos.domene.typer import (
    BacktestMetrikk,
    BacktestPunkt,
    Dommer,
    ModellVerdier,
    Produkt,
    Prognosemodell,
    Sammendrag,
)

MAANEDER = ("2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")
OPPRINNELSER = ("2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09")

TOMT = Sammendrag(
    total_wape=ModellVerdier(sesongnaiv=None, ets=None),
    total_dekning=ModellVerdier(sesongnaiv=None, ets=None),
    n=0,
    m=0,
)


def _punkter(faktisk: int, p50: int, antall: int = 6) -> tuple[BacktestPunkt, ...]:
    """`antall` like punkter: avvik |faktisk − p50|, i spenn når p50 = faktisk."""
    return tuple(
        BacktestPunkt(
            MAANEDER[i % 6], OPPRINNELSER[i % 6], faktisk, p50, p50, p50,
            abs(faktisk - p50), faktisk == p50,
        )
        for i in range(antall)
    )


def _produkt(produkt_id: str, lengde: int, dommer: Dommer | None = None) -> Produkt:
    nivaa, modell, backtest = klassifiser(lengde)
    return Produkt(
        produkt_id=produkt_id,
        historikklengde=lengde,
        historikknivaa=nivaa,
        prognosemodell=modell,
        backtest_nivaa=backtest,
        dommer=dommer,
        flagg_kort_historikk=kort_historikk(nivaa),
        flagg_ets_taper=False,
        liste_wape=None,
        rang=0,
    )


def test_vanlig_produkt() -> None:
    # faktisk 10, p50 12: avvik 2 per punkt, sum 12 av 60, ingen treff.
    assert regn_metrikk(_punkter(10, 12)) == BacktestMetrikk(6, 60, 12, 12 / 60, 0, 0.0)


def test_bruker_lagret_avvik_og_i_spenn() -> None:
    """Punktene er bevisst inkonsistente: lagret avvik og i_spenn skal brukes,
    ikke regnes på nytt fra P-verdiene.

        punkt 1: faktisk 10, p10 11, p50 12, p90 13, lagret avvik 7 (|10 − 12| = 2),
                 i_spenn True (10 er utenfor [11, 13])
        punkt 2–6: faktisk 10, p10 = p50 = p90 = 10, avvik 0, i_spenn False (10 er i spenn)

        sum_faktisk = 60, sum_avvik = 7, wape = 7/60, antall_treff = 1, dekning = 1/6
    """
    punkter = (BacktestPunkt(MAANEDER[0], OPPRINNELSER[0], 10, 11, 12, 13, 7, True),) + tuple(
        BacktestPunkt(m, o, 10, 10, 10, 10, 0, False)
        for m, o in zip(MAANEDER[1:], OPPRINNELSER[1:], strict=True)
    )
    assert regn_metrikk(punkter) == BacktestMetrikk(6, 60, 7, 7 / 60, 1, 1 / 6)


def test_ingen_salg_gir_wape_none_og_vanlig_dekning() -> None:
    assert regn_metrikk(_punkter(0, 0)) == BacktestMetrikk(6, 0, 0, None, 6, 1.0)


@pytest.mark.parametrize("antall", [0, 5, 7])
def test_feil_antall_punkter(antall: int) -> None:
    with pytest.raises(KjoringFeil):
        regn_metrikk(_punkter(10, 10, antall))


def test_metrikker_har_samme_form_som_backtesten() -> None:
    backtest = {
        "b": {"sesongnaiv": _punkter(5, 5)},
        "a": {"ets": _punkter(5, 5), "sesongnaiv": _punkter(5, 5)},
        "c": {},
    }
    metrikker = lag_metrikker(backtest)
    assert list(metrikker) == ["a", "b", "c"]
    assert set(metrikker["a"]) == {"ets", "sesongnaiv"}
    assert set(metrikker["b"]) == {"sesongnaiv"}
    assert metrikker["c"] == {}


def test_tom_s() -> None:
    """Bare baseline, ingen backtest og `begge` uten salg: S er tom."""
    produkter = (_produkt("a", 24), _produkt("b", 12), _produkt("c", 36, "kan_ikke_sammenlignes"))
    metrikker = lag_metrikker(
        {
            "a": {"sesongnaiv": _punkter(5, 4)},
            "b": {},
            "c": {"ets": _punkter(0, 1), "sesongnaiv": _punkter(0, 0)},
        }
    )
    assert lag_sammendrag(produkter, metrikker) == TOMT
    assert lag_sammendrag((), {}) == TOMT


def test_n_teller_bare_produkter_i_s() -> None:
    """`a` er i S med ets_slaar. `b` har bedre ETS, men ingen salg, så dommeren
    er `kan_ikke_sammenlignes` og `b` er utenfor S."""
    produkter = (_produkt("a", 36, "ets_slaar"), _produkt("b", 36, "kan_ikke_sammenlignes"))
    metrikker = lag_metrikker(
        {
            "a": {"ets": _punkter(10, 10), "sesongnaiv": _punkter(10, 12)},
            "b": {"ets": _punkter(0, 0), "sesongnaiv": _punkter(0, 1)},
        }
    )
    sammendrag = lag_sammendrag(produkter, metrikker)
    assert (sammendrag.m, sammendrag.n) == (1, 1)


def test_n_teller_bare_ets_slaar() -> None:
    produkter = (
        _produkt("a", 36, "ets_slaar"),
        _produkt("b", 36, "ets_taper"),
        _produkt("c", 36, "lik"),
    )
    metrikker = lag_metrikker(
        {
            "a": {"ets": _punkter(10, 11), "sesongnaiv": _punkter(10, 12)},
            "b": {"ets": _punkter(10, 12), "sesongnaiv": _punkter(10, 11)},
            "c": {"ets": _punkter(10, 11), "sesongnaiv": _punkter(10, 11)},
        }
    )
    sammendrag = lag_sammendrag(produkter, metrikker)
    assert (sammendrag.m, sammendrag.n) == (3, 1)


@pytest.mark.parametrize(
    ("lengde", "dommer", "backtest"),
    [
        # ets_slaar utenfor S: uten salg skal dommeren være kan_ikke_sammenlignes.
        (36, "ets_slaar", {"ets": _punkter(0, 0), "sesongnaiv": _punkter(0, 1)}),
        # Dommeren er ikke satt ved begge: n ville blitt 0 uten feil.
        (36, None, {"ets": _punkter(10, 10), "sesongnaiv": _punkter(10, 12)}),
        # Feil retning: ETS taper, men dommeren sier ets_slaar.
        (36, "ets_slaar", {"ets": _punkter(10, 12), "sesongnaiv": _punkter(10, 11)}),
        # Lik sum_avvik, men dommeren sier ets_taper.
        (36, "ets_taper", {"ets": _punkter(10, 11), "sesongnaiv": _punkter(10, 11)}),
        # Bare baseline har aldri dommer.
        (24, "ets_slaar", {"sesongnaiv": _punkter(10, 12)}),
    ],
)
def test_vakt_dommer_maa_stemme_med_metrikkene(
    lengde: int, dommer: Dommer | None, backtest: dict[Prognosemodell, tuple[BacktestPunkt, ...]]
) -> None:
    with pytest.raises(KjoringFeil, match="dommer"):
        lag_sammendrag((_produkt("a", lengde, dommer),), lag_metrikker({"a": backtest}))


def _gyldig() -> tuple[tuple[Produkt, ...], dict[str, dict[Prognosemodell, BacktestMetrikk]]]:
    produkter = (_produkt("a", 36, "ets_slaar"), _produkt("b", 24), _produkt("c", 12))
    metrikker = lag_metrikker(
        {
            "a": {"ets": _punkter(5, 5), "sesongnaiv": _punkter(5, 6)},
            "b": {"sesongnaiv": _punkter(5, 5)},
            "c": {},
        }
    )
    return produkter, metrikker


def test_gyldig_form_gir_ingen_feil() -> None:
    produkter, metrikker = _gyldig()
    assert lag_sammendrag(produkter, metrikker).m == 1


def test_manglende_produkt_i_metrikkene() -> None:
    produkter, metrikker = _gyldig()
    del metrikker["c"]
    with pytest.raises(KjoringFeil):
        lag_sammendrag(produkter, metrikker)


def test_ekstra_produkt_i_metrikkene() -> None:
    produkter, metrikker = _gyldig()
    metrikker["d"] = {}
    with pytest.raises(KjoringFeil):
        lag_sammendrag(produkter, metrikker)


def test_duplikat_produkt() -> None:
    produkter, metrikker = _gyldig()
    with pytest.raises(KjoringFeil):
        lag_sammendrag((*produkter, produkter[0]), metrikker)


@pytest.mark.parametrize(
    ("produkt_id", "modeller"),
    [
        ("a", ("sesongnaiv",)),  # begge mangler ets
        ("a", ("ets",)),  # begge mangler sesongnaiv
        ("b", ("ets", "sesongnaiv")),  # bare baseline med ekstra ets
        ("b", ()),  # bare baseline uten metrikk
        ("c", ("sesongnaiv",)),  # ingen backtest med metrikk
    ],
)
def test_modellene_stemmer_ikke(produkt_id: str, modeller: tuple[Prognosemodell, ...]) -> None:
    produkter, metrikker = _gyldig()
    metrikk = regn_metrikk(_punkter(5, 5))
    metrikker[produkt_id] = {m: metrikk for m in modeller}
    with pytest.raises(KjoringFeil):
        lag_sammendrag(produkter, metrikker)


def test_ukjent_modell_i_backtesten() -> None:
    with pytest.raises(KjoringFeil):
        lag_metrikker({"a": {"arima": _punkter(5, 5)}})  # type: ignore[dict-item]


def test_ulik_sum_faktisk_for_modellene() -> None:
    produkter = (_produkt("a", 36, "lik"),)
    metrikker = lag_metrikker({"a": {"ets": _punkter(5, 5), "sesongnaiv": _punkter(6, 6)}})
    with pytest.raises(KjoringFeil):
        lag_sammendrag(produkter, metrikker)


def test_deterministisk_og_uavhengig_av_rekkefoelge() -> None:
    produkter = (
        _produkt("b", 36, "ets_slaar"),
        _produkt("a", 36, "ets_taper"),
        _produkt("c", 24),
    )
    backtest = {
        "b": {"ets": _punkter(7, 8), "sesongnaiv": _punkter(7, 9)},
        "a": {"sesongnaiv": _punkter(3, 3), "ets": _punkter(3, 1)},
        "c": {"sesongnaiv": _punkter(4, 4)},
    }
    snudd = {k: dict(reversed(list(v.items()))) for k, v in reversed(list(backtest.items()))}
    m1, m2 = lag_metrikker(backtest), lag_metrikker(snudd)
    assert m1 == m2
    assert list(m1) == list(m2) == ["a", "b", "c"]
    assert [list(v) for v in m1.values()] == [list(v) for v in m2.values()]
    assert lag_sammendrag(produkter, m1) == lag_sammendrag(tuple(reversed(produkter)), m2)
