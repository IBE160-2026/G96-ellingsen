"""Story 4.2: scenarioer og scenariototaler (AD-1, AD-3, AD-5).

Kjernen testes uten database. Forventede verdier står som literaler.
"""

from pathlib import Path

import numpy as np
import pytest

import prognos.konstanter
from prognos.domene.feil import KjoringFeil
from prognos.domene.modeller import lag_prognose
from prognos.domene.pipeline import kjoer
from prognos.domene.scenario import lag_alle_scenarioer, lag_scenarioer
from prognos.domene.typer import Kjoreresultat, Prognosemaaned, Scenarioer

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
MAANEDER = ("2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-04", "2027-05")


def _prognose(antall: int) -> tuple[Prognosemaaned, ...]:
    """`antall` gyldige måneder med P10 < P50 < P90."""
    return tuple(Prognosemaaned(MAANEDER[i], i, i + 1, i + 3) for i in range(antall))


# --- ingen, lengde og rekkefølge ---------------------------------------------------


def test_ingen_gir_tomme_scenarioer_og_none_totaler() -> None:
    scenarioer = lag_scenarioer(())
    assert scenarioer.maaneder == ()
    assert scenarioer.scenario_p10 is None
    assert scenarioer.scenario_p50 is None
    assert scenarioer.scenario_p90 is None


@pytest.mark.parametrize("antall", [1, 5, 7])
def test_feil_lengde_gir_kjoringfeil(antall: int) -> None:
    with pytest.raises(KjoringFeil):
        lag_scenarioer(_prognose(antall))


@pytest.mark.parametrize(
    "brudd",
    [
        Prognosemaaned("2027-01", 5, 4, 9),  # p10 > p50
        Prognosemaaned("2027-01", 2, 9, 8),  # p50 > p90
    ],
)
def test_rekkefoelgebrudd_gir_kjoringfeil(brudd: Prognosemaaned) -> None:
    prognose = list(_prognose(6))
    prognose[2] = brudd
    with pytest.raises(KjoringFeil):
        lag_scenarioer(tuple(prognose))


def test_like_verdier_er_lov() -> None:
    prognose = tuple(Prognosemaaned(m, 4, 4, 4) for m in MAANEDER[:6])
    scenarioer = lag_scenarioer(prognose)
    assert (scenarioer.scenario_p10, scenarioer.scenario_p50, scenarioer.scenario_p90) == (
        24,
        24,
        24,
    )


# --- F6 og typer -------------------------------------------------------------------


def test_scenariomaaned_er_identisk_med_p_verdiene() -> None:
    prognose = (
        Prognosemaaned("2026-11", 1, 20, 300),
        Prognosemaaned("2026-12", 2, 30, 400),
        Prognosemaaned("2027-01", 3, 40, 500),
        Prognosemaaned("2027-02", 4, 50, 600),
        Prognosemaaned("2027-03", 5, 60, 700),
        Prognosemaaned("2027-04", 6, 70, 800),
    )
    maaneder = lag_scenarioer(prognose).maaneder
    assert [(m.maaned, m.pessimistisk, m.forventet, m.optimistisk) for m in maaneder] == [
        ("2026-11", 1, 20, 300),
        ("2026-12", 2, 30, 400),
        ("2027-01", 3, 40, 500),
        ("2027-02", 4, 50, 600),
        ("2027-03", 5, 60, 700),
        ("2027-04", 6, 70, 800),
    ]


def test_totalene_er_int_og_ikke_numpy() -> None:
    # P-verdier som `numpy.int64` skal likevel gi Python-`int` i totalene.
    prognose = tuple(
        Prognosemaaned(m, np.int64(1), np.int64(2), np.int64(3))  # type: ignore[arg-type]
        for m in MAANEDER[:6]
    )
    scenarioer = lag_scenarioer(prognose)
    totaler = (scenarioer.scenario_p10, scenarioer.scenario_p50, scenarioer.scenario_p90)
    assert totaler == (6, 12, 18)
    assert all(type(t) is int for t in totaler)


def test_alle_scenarioer_er_sortert_og_beholder_alle_produkter() -> None:
    prognoser = {"P-3": _prognose(6), "P-1": (), "P-2": _prognose(6)}
    resultat = lag_alle_scenarioer(prognoser)
    assert list(resultat) == ["P-1", "P-2", "P-3"]
    assert resultat["P-1"] == Scenarioer((), None, None, None)


# --- syntetisk.csv -----------------------------------------------------------------


def test_syntetisk() -> None:
    kjoring = kjoer(SYNTETISK.read_bytes(), "syntetisk.csv")
    assert isinstance(kjoring, Kjoreresultat)
    prognoser = lag_prognose(kjoring.salg, kjoring.produkter, kjoring.siste_maaned)
    resultat = lag_alle_scenarioer(prognoser)

    assert list(resultat) == [f"P-{n}" for n in range(101, 125)]
    med_prognose = {p: s for p, s in resultat.items() if s.maaneder}
    uten_prognose = {p: s for p, s in resultat.items() if not s.maaneder}

    assert len(med_prognose) == 23
    assert list(uten_prognose) == ["P-121"]
    assert uten_prognose["P-121"] == Scenarioer((), None, None, None)

    for scenarioer in med_prognose.values():
        assert len(scenarioer.maaneder) == 6
        totaler = (scenarioer.scenario_p10, scenarioer.scenario_p50, scenarioer.scenario_p90)
        assert all(type(t) is int for t in totaler)
        assert scenarioer.scenario_p10 <= scenarioer.scenario_p50 <= scenarioer.scenario_p90
        for m in scenarioer.maaneder:
            assert m.pessimistisk <= m.forventet <= m.optimistisk
