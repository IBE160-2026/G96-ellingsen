"""Story 4.1: prognose per produkt (AD-1, AD-5, AD-6).

Kjernen testes uten database. Fasiten står som literaler, bestemt på forhånd
ut fra inputdataene. Bare determinismetesten sammenligner to kjøringer.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsforecast import StatsForecast

import prognos.konstanter
from prognos.domene.feil import KjoringFeil
from prognos.domene.modeller import etterbehandle, horisont, lag_prognose
from prognos.domene.nivaa import historikklengde, klassifiser, kort_historikk
from prognos.domene.pipeline import kjoer
from prognos.domene.typer import Kjoreresultat, Produkt, Prognosemaaned, Salg
from prognos.domene.utfylling import maaned_fra_indeks, maanedsindeks

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
SISTE = "2026-10"
HORISONT_2026_10 = ("2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-04")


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
    produkter = []
    for p, n in lengder.items():
        foerste = maaned_fra_indeks(maanedsindeks(SISTE) - n + 1)
        assert historikklengde(foerste, SISTE) == n
        produkter.append(_produkt(p, n))
    return salg, produkter


@pytest.fixture
def spion(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, tuple[str, ...]]]:
    """Registrerer (modellnavn, sorterte `unique_id`) per `StatsForecast.forecast`-kall."""
    kall: list[tuple[str, tuple[str, ...]]] = []
    original = StatsForecast.forecast

    def forecast(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        modeller = [type(m).__name__ for m in self.models]
        assert len(modeller) == 1
        assert self.models[0].season_length == 12
        kall.append((modeller[0], tuple(sorted(kwargs["df"]["unique_id"].unique()))))
        assert kwargs["h"] == 6
        assert kwargs["level"] == [80]
        assert self.freq == "MS"
        assert self.n_jobs == 1
        assert getattr(self, "fallback_model", None) is None
        return original(self, *args, **kwargs)

    monkeypatch.setattr(StatsForecast, "forecast", forecast)
    return kall


@pytest.fixture(scope="module")
def syntetisk() -> Kjoreresultat:
    resultat = kjoer(SYNTETISK.read_bytes(), "syntetisk.csv")
    assert isinstance(resultat, Kjoreresultat)
    return resultat


# --- Horisont --------------------------------------------------------------------


def test_horisont() -> None:
    assert horisont("2026-10") == HORISONT_2026_10
    assert horisont("2026-12") == (
        "2027-01",
        "2027-02",
        "2027-03",
        "2027-04",
        "2027-05",
        "2027-06",
    )


# --- Modellvalg ------------------------------------------------------------------


def test_modellvalg_paa_grensene(spion: list[tuple[str, tuple[str, ...]]]) -> None:
    salg, produkter = _data({"L11": 11, "L12": 12, "L23": 23, "L24": 24})
    prognose = lag_prognose(salg, produkter, SISTE)

    assert list(prognose) == ["L11", "L12", "L23", "L24"]
    assert prognose["L11"] == ()
    for p in ("L12", "L23", "L24"):
        assert tuple(m.maaned for m in prognose[p]) == HORISONT_2026_10
    assert spion == [("AutoETS", ("L24",)), ("SeasonalNaive", ("L12", "L23"))]


def test_ett_kall_naar_alle_er_ets(spion: list[tuple[str, tuple[str, ...]]]) -> None:
    salg, produkter = _data({"B": 30, "A": 24})
    prognose = lag_prognose(salg, produkter, SISTE)
    assert list(prognose) == ["A", "B"]
    assert spion == [("AutoETS", ("A", "B"))]


def test_ingen_kall_naar_alle_er_ingen(spion: list[tuple[str, tuple[str, ...]]]) -> None:
    salg, produkter = _data({"K2": 11, "K1": 3})
    assert lag_prognose(salg, produkter, SISTE) == {"K1": (), "K2": ()}
    assert spion == []


# --- F1 og sesongnaiv ------------------------------------------------------------


def test_f1_ett_produkt_24_maaneder() -> None:
    salg, produkter = _data({"E": 24})
    prognose = lag_prognose(salg, produkter, SISTE)
    assert tuple(m.maaned for m in prognose["E"]) == HORISONT_2026_10
    for m in prognose["E"]:
        for v in (m.p10, m.p50, m.p90):
            assert type(v) is int
        assert 0 <= m.p10 <= m.p50 <= m.p90


def test_sesongnaiv_p50_er_samme_maaned_aaret_foer() -> None:
    # S12: 2025-11 … 2026-10 = 101 … 112. S23: 2024-12 … 2026-10 = 200 … 222,
    # så 2025-11 … 2026-04 = 211 … 216 (og 2024-12 = 200 er to år før).
    salg = _serie("S12", list(range(101, 113))) + _serie("S23", list(range(200, 223)))
    produkter = [_produkt("S12", 12), _produkt("S23", 23)]
    prognose = lag_prognose(salg, produkter, SISTE)

    assert [m.p50 for m in prognose["S12"]] == [101, 102, 103, 104, 105, 106]
    assert [m.p50 for m in prognose["S23"]] == [211, 212, 213, 214, 215, 216]
    for p in ("S12", "S23"):
        assert tuple(m.maaned for m in prognose[p]) == HORISONT_2026_10
        assert all(0 <= m.p10 <= m.p50 <= m.p90 for m in prognose[p])


def test_naer_null_gir_ikke_negative_verdier() -> None:
    # 2024-12 … 2026-10: 19 × 0, så 1, 0, 0, 1. Rå lo-80 ≈ −0,55 og hi-80 ≈ 0,55.
    salg = _serie("N", [0] * 19 + [1, 0, 0, 1])
    prognose = lag_prognose(salg, [_produkt("N", 23)], SISTE)
    assert prognose["N"] == tuple(Prognosemaaned(m, 0, 0, 1) for m in HORISONT_2026_10)


# --- Serien inn til modellen (walkthrough 2026-12-05) -----------------------------


def test_serie_med_hull_gir_kjoringfeil() -> None:
    salg = _serie("H", _sesongserie(24))
    del salg[10]  # 2025-09 mangler
    with pytest.raises(KjoringFeil, match="Serien for H har hull"):
        lag_prognose(salg, [_produkt("H", 24)], SISTE)


def test_serie_med_duplikat_maaned_gir_kjoringfeil() -> None:
    salg = _serie("D", _sesongserie(24))
    salg.append(salg[5])
    with pytest.raises(KjoringFeil, match="Serien for D har hull"):
        lag_prognose(salg, [_produkt("D", 24)], SISTE)


def test_serie_som_ikke_slutter_paa_siste_maaned_gir_kjoringfeil() -> None:
    salg = _serie("T", _sesongserie(24), siste="2026-09")
    with pytest.raises(KjoringFeil, match="Serien for T slutter ikke i 2026-10"):
        lag_prognose(salg, [_produkt("T", 24)], SISTE)


def test_produkt_med_modell_uten_salg_gir_kjoringfeil() -> None:
    with pytest.raises(KjoringFeil, match="Serien for U slutter ikke i 2026-10"):
        lag_prognose([], [_produkt("U", 12)], SISTE)


# --- Etterbehandlingen med konstruerte rammer ------------------------------------


def _ramme(
    p10: list[float], p50: list[float], p90: list[float], maaneder: tuple[str, ...]
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "unique_id": ["X"] * len(maaneder),
            "ds": [pd.Timestamp(f"{m}-01") for m in maaneder],
            "SeasonalNaive": p50,
            "SeasonalNaive-lo-80": p10,
            "SeasonalNaive-hi-80": p90,
        }
    )


def test_etterbehandle_gyldig_ramme() -> None:
    # Rå P10 2,4 > P50 2,3, men begge blir 2: rekkefølgen sjekkes etter avrundingen.
    ramme = _ramme([-0.6, 2.4, 0.5], [-0.4, 2.3, 1.49], [0.5, 3.5, 2.5], HORISONT_2026_10[:3])
    assert etterbehandle(ramme, "SeasonalNaive", ["X"], HORISONT_2026_10[:3]) == {
        "X": (
            Prognosemaaned("2026-11", 0, 0, 1),
            Prognosemaaned("2026-12", 2, 2, 4),
            Prognosemaaned("2027-01", 1, 1, 3),
        )
    }


@pytest.mark.parametrize("ugyldig", [np.nan, np.inf, -np.inf])
@pytest.mark.parametrize("kolonne", [0, 1, 2])
def test_etterbehandle_ikke_endelig_gir_kjoringfeil(ugyldig: float, kolonne: int) -> None:
    verdier = [[1.0, 1.0], [2.0, 2.0], [3.0, 3.0]]
    verdier[kolonne][1] = ugyldig
    ramme = _ramme(*verdier, HORISONT_2026_10[:2])
    # Meldingen fra `etterbehandle` nevner kolonnen. Den skiller sjekken her fra
    # vakten i `rund_ikke_negativ`, slik at testen feiler hvis sjekken fjernes.
    p = ("p10", "p50", "p90")[kolonne]
    with pytest.raises(KjoringFeil, match=f"{p} har NaN eller inf"):
        etterbehandle(ramme, "SeasonalNaive", ["X"], HORISONT_2026_10[:2])


@pytest.mark.parametrize(
    ("p10", "p50", "p90"),
    [([5.0], [4.0], [6.0]), ([1.0], [4.0], [3.0]), ([2.6], [2.4], [9.0])],
)
def test_etterbehandle_rekkefoelgebrudd_gir_kjoringfeil(
    p10: list[float], p50: list[float], p90: list[float]
) -> None:
    ramme = _ramme(p10, p50, p90, HORISONT_2026_10[:1])
    with pytest.raises(KjoringFeil, match="P10 ≤ P50 ≤ P90"):
        etterbehandle(ramme, "SeasonalNaive", ["X"], HORISONT_2026_10[:1])


@pytest.mark.parametrize(
    "kolonne",
    ["unique_id", "ds", "SeasonalNaive", "SeasonalNaive-lo-80", "SeasonalNaive-hi-80"],
)
def test_etterbehandle_manglende_kolonne_gir_kjoringfeil(kolonne: str) -> None:
    ramme = _ramme([1.0], [2.0], [3.0], HORISONT_2026_10[:1]).drop(columns=[kolonne])
    with pytest.raises(KjoringFeil, match="mangler kolonnene"):
        etterbehandle(ramme, "SeasonalNaive", ["X"], HORISONT_2026_10[:1])


def test_etterbehandle_feil_horisont_gir_kjoringfeil() -> None:
    feil = ("2026-10", "2026-11")
    ramme = _ramme([1.0, 1.0], [2.0, 2.0], [3.0, 3.0], feil)
    with pytest.raises(KjoringFeil, match="feil horisont"):
        etterbehandle(ramme, "SeasonalNaive", ["X"], HORISONT_2026_10[:2])


def test_etterbehandle_feil_produkter_gir_kjoringfeil() -> None:
    ramme = _ramme([1.0], [2.0], [3.0], HORISONT_2026_10[:1])
    with pytest.raises(KjoringFeil, match="produktene"):
        etterbehandle(ramme, "SeasonalNaive", ["X", "Y"], HORISONT_2026_10[:1])


# --- syntetisk.csv ---------------------------------------------------------------


def test_syntetisk(
    syntetisk: Kjoreresultat, spion: list[tuple[str, tuple[str, ...]]]
) -> None:
    prognose = lag_prognose(syntetisk.salg, syntetisk.produkter, syntetisk.siste_maaned)
    alle = tuple(f"P-{n}" for n in range(101, 125))

    assert tuple(prognose) == alle
    assert prognose["P-121"] == ()
    for produkt_id, maaneder in prognose.items():
        if produkt_id == "P-121":
            continue
        assert tuple(m.maaned for m in maaneder) == HORISONT_2026_10
        for m in maaneder:
            assert 0 <= m.p10 <= m.p50 <= m.p90

    assert [navn for navn, _ in spion] == ["AutoETS", "SeasonalNaive"]
    assert len(spion[0][1]) == 21
    assert len(spion[1][1]) == 2
    assert "P-121" not in spion[0][1] + spion[1][1]


def test_determinisme(syntetisk: Kjoreresultat) -> None:
    foerste = lag_prognose(syntetisk.salg, syntetisk.produkter, syntetisk.siste_maaned)
    andre = lag_prognose(
        reversed(syntetisk.salg), reversed(syntetisk.produkter), syntetisk.siste_maaned
    )
    assert foerste == andre


# --- Story 4.3: unntak fra modellkallet blir `KjoringFeil` -------------------------


class _Spionfeil(RuntimeError):
    pass


def test_unntak_fra_forecast_gir_kjoringfeil_med_aarsak(monkeypatch: pytest.MonkeyPatch) -> None:
    unntak = _Spionfeil("spionen kastet")

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise unntak

    monkeypatch.setattr(StatsForecast, "forecast", kaster)
    salg, produkter = _data({"A": 24})
    with pytest.raises(KjoringFeil) as feil:
        lag_prognose(salg, produkter, SISTE)
    assert feil.value.__cause__ is unntak


def test_kjoringfeil_fra_forecast_pakkes_ikke_inn(monkeypatch: pytest.MonkeyPatch) -> None:
    unntak = KjoringFeil("fra modellen")

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise unntak

    monkeypatch.setattr(StatsForecast, "forecast", kaster)
    salg, produkter = _data({"A": 24})
    with pytest.raises(KjoringFeil) as feil:
        lag_prognose(salg, produkter, SISTE)
    assert feil.value is unntak


def test_unntak_fra_modelloppsettet_gir_kjoringfeil_med_aarsak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unntak = _Spionfeil("spionen i StatsForecast.__init__ kastet")

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise unntak

    monkeypatch.setattr(StatsForecast, "__init__", kaster)
    salg, produkter = _data({"A": 24})
    with pytest.raises(KjoringFeil) as feil:
        lag_prognose(salg, produkter, SISTE)
    assert feil.value.__cause__ is unntak
