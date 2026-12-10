"""Story 5.1: rullerende backtest i kjernen (AD-1, AD-5, AD-6).

Kjernen testes uten database. Fasiten står som literaler, bestemt på forhånd
ut fra inputdataene. Bare determinismetesten og testen for at data etter
opprinnelsen ikke påvirker punktet, sammenligner to kjøringer.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsforecast import StatsForecast

import prognos.konstanter
from prognos.domene.backtest import (
    backtest_maaneder,
    etterbehandle_backtest,
    lag_backtest,
)
from prognos.domene.feil import KjoringFeil
from prognos.domene.modeller import lag_prognose
from prognos.domene.nivaa import klassifiser, kort_historikk
from prognos.domene.pipeline import kjoer
from prognos.domene.typer import BacktestPunkt, Kjoreresultat, Produkt, Salg
from prognos.domene.utfylling import maaned_fra_indeks, maanedsindeks

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
SISTE = "2026-10"
MAANEDER_2026_10 = ("2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")
OPPRINNELSER_2026_10 = ("2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09")


def _serie(produkt_id: str, verdier: list[int], siste: str = SISTE) -> list[Salg]:
    """Salg som slutter i `siste`, med `verdier` i stigende måned."""
    start = maanedsindeks(siste) - len(verdier) + 1
    return [
        Salg(produkt_id, maaned_fra_indeks(start + i), v, utfylt=False)
        for i, v in enumerate(verdier)
    ]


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


def _sesongserie(lengde: int) -> list[int]:
    """Et tydelig sesongmønster med litt trend, så ETS får noe å tilpasse."""
    return [50 + 3 * i + (20 if i % 12 in (5, 6, 7) else 0) + (i * 7) % 5 for i in range(lengde)]


def _data(lengder: dict[str, int]) -> tuple[list[Salg], list[Produkt]]:
    salg = [s for p, n in lengder.items() for s in _serie(p, _sesongserie(n))]
    return salg, [_produkt(p, n) for p, n in lengder.items()]


Kall = list[tuple[str, tuple[str, ...]]]


@pytest.fixture
def spion(monkeypatch: pytest.MonkeyPatch) -> Kall:
    """Registrerer (modellnavn, sorterte `unique_id`) per `cross_validation`-kall."""
    kall: Kall = []
    original = StatsForecast.cross_validation

    def cross_validation(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        assert not args
        modeller = [type(m).__name__ for m in self.models]
        assert len(modeller) == 1
        assert self.models[0].season_length == 12
        kall.append((modeller[0], tuple(sorted(kwargs["df"]["unique_id"].unique()))))
        assert kwargs["h"] == 1
        assert kwargs["n_windows"] == 6
        assert kwargs["step_size"] == 1
        assert kwargs["level"] == [80]
        assert self.freq == "MS"
        assert self.n_jobs == 1
        assert getattr(self, "fallback_model", None) is None
        return original(self, *args, **kwargs)

    monkeypatch.setattr(StatsForecast, "cross_validation", cross_validation)
    return kall


@pytest.fixture
def prognosespion(monkeypatch: pytest.MonkeyPatch) -> Kall:
    """Registrerer (modellnavn, sorterte `unique_id`) per `forecast`-kall."""
    kall: Kall = []
    original = StatsForecast.forecast

    def forecast(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        kall.append(
            (type(self.models[0]).__name__, tuple(sorted(kwargs["df"]["unique_id"].unique())))
        )
        return original(self, *args, **kwargs)

    monkeypatch.setattr(StatsForecast, "forecast", forecast)
    return kall


@pytest.fixture(scope="module")
def syntetisk() -> Kjoreresultat:
    resultat = kjoer(SYNTETISK.read_bytes(), "syntetisk.csv")
    assert isinstance(resultat, Kjoreresultat)
    return resultat


def _sjekk_punkter(punkter: tuple[BacktestPunkt, ...]) -> None:
    assert tuple(p.maaned for p in punkter) == MAANEDER_2026_10
    assert tuple(p.opprinnelse for p in punkter) == OPPRINNELSER_2026_10
    for p in punkter:
        for v in (p.faktisk, p.p10, p.p50, p.p90, p.avvik):
            assert type(v) is int
        assert type(p.i_spenn) is bool
        assert 0 <= p.p10 <= p.p50 <= p.p90


# --- Månedene --------------------------------------------------------------------


def test_backtest_maaneder() -> None:
    assert backtest_maaneder("2026-10") == MAANEDER_2026_10
    assert backtest_maaneder("2027-02") == (
        "2026-09",
        "2026-10",
        "2026-11",
        "2026-12",
        "2027-01",
        "2027-02",
    )


def test_36_maaneder_gir_6_punkter_per_modell(spion: Kall) -> None:
    salg, produkter = _data({"A": 36})
    backtest = lag_backtest(salg, produkter, SISTE)

    assert list(backtest) == ["A"]
    assert set(backtest["A"]) == {"ets", "sesongnaiv"}
    for punkter in backtest["A"].values():
        _sjekk_punkter(punkter)
    assert spion == [("AutoETS", ("A",)), ("SeasonalNaive", ("A",))]


def test_faktisk_er_antall_fra_salget() -> None:
    # A: 2024-05 … 2026-10 = _sesongserie(30), så 2026-05 … 2026-10 er indeks 24 … 29:
    # 50 + 3·i + (20 for i % 12 i 5, 6, 7) + (7·i) % 5:
    # 122+0+3, 125+0+0, 128+0+2, 131+0+4, 134+0+1, 137+20+3.
    salg, produkter = _data({"A": 30})
    backtest = lag_backtest(salg, produkter, SISTE)
    forventet = [125, 125, 130, 135, 135, 160]
    for punkter in backtest["A"].values():
        assert [p.faktisk for p in punkter] == forventet


# --- Sesongnaiv ------------------------------------------------------------------


def test_sesongnaiv_p50_er_samme_maaned_aaret_foer(spion: Kall) -> None:
    # S18: 2025-05 … 2026-10 = 101 … 118, så 2025-05 … 2025-10 = 101 … 106.
    # S20: 2025-03 … 2026-10 = 201 … 220, så 2025-05 … 2025-10 = 203 … 208
    # og 2026-05 … 2026-10 = 215 … 220. Ulike lengder går i samme kall.
    salg = _serie("S18", list(range(101, 119))) + _serie("S20", list(range(201, 221)))
    backtest = lag_backtest(salg, [_produkt("S20", 20), _produkt("S18", 18)], SISTE)

    assert list(backtest) == ["S18", "S20"]
    s18 = backtest["S18"]["sesongnaiv"]
    s20 = backtest["S20"]["sesongnaiv"]
    assert [p.p50 for p in s18] == [101, 102, 103, 104, 105, 106]
    assert [p.faktisk for p in s18] == [113, 114, 115, 116, 117, 118]
    assert [p.avvik for p in s18] == [12, 12, 12, 12, 12, 12]
    assert [p.p50 for p in s20] == [203, 204, 205, 206, 207, 208]
    assert [p.faktisk for p in s20] == [215, 216, 217, 218, 219, 220]
    assert [p.avvik for p in s20] == [12, 12, 12, 12, 12, 12]
    for punkter in (s18, s20):
        _sjekk_punkter(punkter)
    # S18 trener første opprinnelse på 12 punkter: P10 = P50 = P90 (akseptert).
    assert (s18[0].p10, s18[0].p50, s18[0].p90) == (101, 101, 101)
    assert s18[0].i_spenn is False
    assert spion == [("SeasonalNaive", ("S18", "S20"))]


# --- Grensene og kallene ---------------------------------------------------------


def test_grensene_17_18_29_30(spion: Kall) -> None:
    salg, produkter = _data({"L30": 30, "L29": 29, "L18": 18, "L17": 17})
    backtest = lag_backtest(salg, produkter, SISTE)

    assert list(backtest) == ["L17", "L18", "L29", "L30"]
    assert backtest["L17"] == {}
    assert set(backtest["L18"]) == {"sesongnaiv"}
    assert set(backtest["L29"]) == {"sesongnaiv"}
    assert set(backtest["L30"]) == {"ets", "sesongnaiv"}
    assert spion == [("AutoETS", ("L30",)), ("SeasonalNaive", ("L18", "L29", "L30"))]


def test_ingen_kall_naar_alle_er_ingen(spion: Kall) -> None:
    salg, produkter = _data({"K2": 17, "K1": 3})
    assert lag_backtest(salg, produkter, SISTE) == {"K1": {}, "K2": {}}
    assert spion == []


def test_ingen_tas_ikke_med_i_kallet(spion: Kall) -> None:
    salg, produkter = _data({"A": 18, "B": 12})
    backtest = lag_backtest(salg, produkter, SISTE)
    assert backtest["B"] == {}
    assert spion == [("SeasonalNaive", ("A",))]


def test_26_maaneder_ets_prognose_men_bare_sesongnaiv_backtest(
    spion: Kall, prognosespion: Kall
) -> None:
    salg, produkter = _data({"M": 26})

    prognose = lag_prognose(salg, produkter, SISTE)
    assert len(prognose["M"]) == 6
    assert prognosespion == [("AutoETS", ("M",))]

    backtest = lag_backtest(salg, produkter, SISTE)
    assert set(backtest["M"]) == {"sesongnaiv"}
    _sjekk_punkter(backtest["M"]["sesongnaiv"])
    assert spion == [("SeasonalNaive", ("M",))]


# --- Ingen data etter opprinnelsen -----------------------------------------------


def test_endret_siste_maaned_endrer_ikke_p_verdiene() -> None:
    verdier = _sesongserie(30)
    endret = [*verdier[:-1], verdier[-1] + 500]
    produkter = [_produkt("A", 30)]

    foer = lag_backtest(_serie("A", verdier), produkter, SISTE)["A"]
    etter = lag_backtest(_serie("A", endret), produkter, SISTE)["A"]

    assert set(foer) == set(etter) == {"ets", "sesongnaiv"}
    for modell in ("ets", "sesongnaiv"):
        for a, b in zip(foer[modell], etter[modell], strict=True):
            assert (a.maaned, a.opprinnelse, a.p10, a.p50, a.p90) == (
                b.maaned,
                b.opprinnelse,
                b.p10,
                b.p50,
                b.p90,
            )
        # De fem første punktene er helt like. Bare 2026-10 får ny `faktisk`.
        assert foer[modell][:5] == etter[modell][:5]
        assert etter[modell][5].faktisk == verdier[-1] + 500


# --- Etterbehandlingen med konstruerte rammer ------------------------------------


def _ramme(
    p10: list[float],
    p50: list[float],
    p90: list[float],
    maaneder: tuple[str, ...] = MAANEDER_2026_10,
    opprinnelser: tuple[str, ...] = OPPRINNELSER_2026_10,
    produkt_id: str = "X",
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "unique_id": [produkt_id] * len(maaneder),
            "ds": [pd.Timestamp(f"{m}-01") for m in maaneder],
            "cutoff": [pd.Timestamp(f"{o}-01") for o in opprinnelser],
            "y": [0.0] * len(maaneder),
            "SeasonalNaive": p50,
            "SeasonalNaive-lo-80": p10,
            "SeasonalNaive-hi-80": p90,
        }
    )


def _faktisk(verdier: list[int], produkt_id: str = "X") -> dict[tuple[str, str], int]:
    return {(produkt_id, m): v for m, v in zip(MAANEDER_2026_10, verdier, strict=True)}


def test_avvik_og_spenn_fra_heltallene() -> None:
    # Regnet for hånd. Rå → heltall med `rund_ikke_negativ` (halvt opp, minst 0).
    #   2026-05: faktisk 10, P (8, 12, 15)          → avvik 2, i spenn
    #   2026-06: faktisk 20, P (8, 12, 15)          → avvik 8, ikke i spenn
    #   2026-07: faktisk 10, P (10, 12, 15)         → p10 = faktisk, i spenn
    #   2026-08: faktisk 10, P (5, 8, 10)           → p90 = faktisk, i spenn
    #   2026-09: faktisk 10, P (7,2, 11,6, 13,0) → (7, 12, 13): avvik 2 (rått 1,6)
    #   2026-10: faktisk 10, P (6,0, 8,4, 9,6)   → (6, 8, 10): i spenn (rått 9,6 < 10)
    ramme = _ramme(
        [8.0, 8.0, 10.0, 5.0, 7.2, 6.0],
        [12.0, 12.0, 12.0, 8.0, 11.6, 8.4],
        [15.0, 15.0, 15.0, 10.0, 13.0, 9.6],
    )
    faktisk = _faktisk([10, 20, 10, 10, 10, 10])
    assert etterbehandle_backtest(ramme, "SeasonalNaive", ["X"], MAANEDER_2026_10, faktisk) == {
        "X": (
            BacktestPunkt("2026-05", "2026-04", 10, 8, 12, 15, 2, True),
            BacktestPunkt("2026-06", "2026-05", 20, 8, 12, 15, 8, False),
            BacktestPunkt("2026-07", "2026-06", 10, 10, 12, 15, 2, True),
            BacktestPunkt("2026-08", "2026-07", 10, 5, 8, 10, 2, True),
            BacktestPunkt("2026-09", "2026-08", 10, 7, 12, 13, 2, True),
            BacktestPunkt("2026-10", "2026-09", 10, 6, 8, 10, 2, True),
        )
    }


def test_etterbehandling_sorterer_paa_produkt_og_maaned() -> None:
    a = _ramme([1.0] * 6, [2.0] * 6, [3.0] * 6, produkt_id="B")
    b = _ramme([4.0] * 6, [5.0] * 6, [6.0] * 6, produkt_id="A")
    ramme = pd.concat([a, b]).iloc[::-1].reset_index(drop=True)
    faktisk = {**_faktisk([2] * 6, "B"), **_faktisk([5] * 6, "A")}
    resultat = etterbehandle_backtest(ramme, "SeasonalNaive", ["B", "A"], MAANEDER_2026_10, faktisk)
    assert list(resultat) == ["A", "B"]
    assert tuple(p.maaned for p in resultat["A"]) == MAANEDER_2026_10
    assert [p.p50 for p in resultat["A"]] == [5] * 6
    assert [p.p50 for p in resultat["B"]] == [2] * 6


@pytest.mark.parametrize("ugyldig", [np.nan, np.inf, -np.inf])
@pytest.mark.parametrize("kolonne", [0, 1, 2])
def test_ikke_endelig_gir_kjoringfeil(ugyldig: float, kolonne: int) -> None:
    verdier = [[1.0] * 6, [2.0] * 6, [3.0] * 6]
    verdier[kolonne][3] = ugyldig
    p = ("p10", "p50", "p90")[kolonne]
    with pytest.raises(KjoringFeil, match=f"{p} har NaN eller inf"):
        etterbehandle_backtest(
            _ramme(*verdier), "SeasonalNaive", ["X"], MAANEDER_2026_10, _faktisk([2] * 6)
        )


@pytest.mark.parametrize(
    ("p10", "p50", "p90"),
    [(5.0, 4.0, 6.0), (1.0, 4.0, 3.0), (2.6, 2.4, 9.0)],
)
def test_rekkefoelgebrudd_etter_avrunding_gir_kjoringfeil(
    p10: float, p50: float, p90: float
) -> None:
    ramme = _ramme([1.0] * 5 + [p10], [2.0] * 5 + [p50], [3.0] * 5 + [p90])
    with pytest.raises(KjoringFeil, match="P10 ≤ P50 ≤ P90"):
        etterbehandle_backtest(ramme, "SeasonalNaive", ["X"], MAANEDER_2026_10, _faktisk([2] * 6))


@pytest.mark.parametrize(
    "kolonne",
    ["unique_id", "ds", "cutoff", "SeasonalNaive", "SeasonalNaive-lo-80", "SeasonalNaive-hi-80"],
)
def test_manglende_kolonne_gir_kjoringfeil(kolonne: str) -> None:
    ramme = _ramme([1.0] * 6, [2.0] * 6, [3.0] * 6).drop(columns=[kolonne])
    with pytest.raises(KjoringFeil, match="mangler kolonnene"):
        etterbehandle_backtest(ramme, "SeasonalNaive", ["X"], MAANEDER_2026_10, _faktisk([2] * 6))


@pytest.mark.parametrize(
    "maaneder",
    [
        ("2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"),
        MAANEDER_2026_10[:5],
        (*MAANEDER_2026_10[:5], "2026-09"),
    ],
)
def test_feil_maaneder_gir_kjoringfeil(maaneder: tuple[str, ...]) -> None:
    n = len(maaneder)
    opprinnelser = tuple(maaned_fra_indeks(maanedsindeks(m) - 1) for m in maaneder)
    ramme = _ramme([1.0] * n, [2.0] * n, [3.0] * n, maaneder, opprinnelser)
    with pytest.raises(KjoringFeil, match="feil backtest-måneder"):
        etterbehandle_backtest(ramme, "SeasonalNaive", ["X"], MAANEDER_2026_10, _faktisk([2] * 6))


def test_maaned_ikke_opprinnelse_pluss_en_gir_kjoringfeil() -> None:
    opprinnelser = (*OPPRINNELSER_2026_10[:4], "2026-07", "2026-09")
    ramme = _ramme([1.0] * 6, [2.0] * 6, [3.0] * 6, opprinnelser=opprinnelser)
    with pytest.raises(KjoringFeil, match="2026-09 har opprinnelse 2026-07"):
        etterbehandle_backtest(ramme, "SeasonalNaive", ["X"], MAANEDER_2026_10, _faktisk([2] * 6))


@pytest.mark.parametrize("ider", [["X", "Y"], ["Y"], []])
def test_feil_produkter_gir_kjoringfeil(ider: list[str]) -> None:
    ramme = _ramme([1.0] * 6, [2.0] * 6, [3.0] * 6)
    with pytest.raises(KjoringFeil, match="produktene"):
        etterbehandle_backtest(ramme, "SeasonalNaive", ider, MAANEDER_2026_10, _faktisk([2] * 6))


def test_manglende_faktisk_gir_kjoringfeil() -> None:
    faktisk = _faktisk([2] * 6)
    del faktisk[("X", "2026-08")]
    ramme = _ramme([1.0] * 6, [2.0] * 6, [3.0] * 6)
    with pytest.raises(KjoringFeil, match="mangler faktisk salg for X 2026-08"):
        etterbehandle_backtest(ramme, "SeasonalNaive", ["X"], MAANEDER_2026_10, faktisk)


# --- Serien inn til modellen -----------------------------------------------------


def test_serie_med_hull_gir_kjoringfeil() -> None:
    salg = _serie("H", _sesongserie(24))
    del salg[10]
    with pytest.raises(KjoringFeil, match="Serien for H har hull"):
        lag_backtest(salg, [_produkt("H", 24)], SISTE)


def test_serie_med_duplikat_maaned_gir_kjoringfeil() -> None:
    salg = _serie("D", _sesongserie(24))
    salg.append(salg[5])
    with pytest.raises(KjoringFeil, match="Serien for D har hull"):
        lag_backtest(salg, [_produkt("D", 24)], SISTE)


def test_serie_som_ikke_slutter_paa_siste_maaned_gir_kjoringfeil() -> None:
    salg = _serie("T", _sesongserie(24), siste="2026-09")
    with pytest.raises(KjoringFeil, match="Serien for T slutter ikke i 2026-10"):
        lag_backtest(salg, [_produkt("T", 24)], SISTE)


def test_serie_uten_backtest_sjekkes_ikke() -> None:
    # 17 måneder: `backtest_nivaa = ingen`, så serien går ikke inn i backtesten.
    salg = _serie("K", _sesongserie(17), siste="2026-09")
    assert lag_backtest(salg, [_produkt("K", 17)], SISTE) == {"K": {}}


# --- Unntak fra modellkallet -----------------------------------------------------


class _Spionfeil(RuntimeError):
    pass


@pytest.mark.parametrize("metode", ["cross_validation", "__init__"])
def test_unntak_fra_modellkallet_gir_kjoringfeil_med_aarsak(
    monkeypatch: pytest.MonkeyPatch, metode: str
) -> None:
    unntak = _Spionfeil(f"spionen i StatsForecast.{metode} kastet")

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise unntak

    monkeypatch.setattr(StatsForecast, metode, kaster)
    salg, produkter = _data({"A": 18})
    with pytest.raises(KjoringFeil) as feil:
        lag_backtest(salg, produkter, SISTE)
    assert feil.value.__cause__ is unntak


def test_kjoringfeil_fra_cross_validation_pakkes_ikke_inn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unntak = KjoringFeil("fra modellen")

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise unntak

    monkeypatch.setattr(StatsForecast, "cross_validation", kaster)
    salg, produkter = _data({"A": 18})
    with pytest.raises(KjoringFeil) as feil:
        lag_backtest(salg, produkter, SISTE)
    assert feil.value is unntak


# --- syntetisk.csv ---------------------------------------------------------------


def test_syntetisk(syntetisk: Kjoreresultat, spion: Kall) -> None:
    backtest = lag_backtest(syntetisk.salg, syntetisk.produkter, syntetisk.siste_maaned)
    alle = tuple(f"P-{n}" for n in range(101, 125))

    assert tuple(backtest) == alle
    nivaa = {p.produkt_id: p.backtest_nivaa for p in syntetisk.produkter}
    begge = tuple(p for p in alle if nivaa[p] == "begge")
    bare_sesongnaiv = tuple(p for p in alle if nivaa[p] == "sesongnaiv")
    ingen = tuple(p for p in alle if nivaa[p] == "ingen")
    assert begge
    assert bare_sesongnaiv
    assert ingen
    forventet = {"ingen": set(), "sesongnaiv": {"sesongnaiv"}, "begge": {"ets", "sesongnaiv"}}
    for produkt_id in alle:
        assert set(backtest[produkt_id]) == forventet[nivaa[produkt_id]]
        for punkter in backtest[produkt_id].values():
            _sjekk_punkter(punkter)

    assert spion == [
        ("AutoETS", begge),
        ("SeasonalNaive", tuple(sorted(begge + bare_sesongnaiv))),
    ]


def test_determinisme(syntetisk: Kjoreresultat) -> None:
    foerste = lag_backtest(syntetisk.salg, syntetisk.produkter, syntetisk.siste_maaned)
    andre = lag_backtest(
        reversed(syntetisk.salg), reversed(syntetisk.produkter), syntetisk.siste_maaned
    )
    assert foerste == andre
