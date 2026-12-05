"""NFR-5: håndregnet fasit for scenariototalene (Story 4.2).

Prognosen er skrevet for hånd i heltall og sendes direkte til `lag_scenarioer`.
Totalene er regnet for hånd og står som literaler:

    P10: 8 + 10 + 0 + 12 + 9 + 7    = 46
    P50: 12 + 15 + 3 + 18 + 14 + 11 = 73
    P90: 17 + 21 + 6 + 25 + 20 + 16 = 105
"""

from prognos.domene.scenario import lag_scenarioer
from prognos.domene.typer import Prognosemaaned, Scenariomaaned

PROGNOSE = (
    Prognosemaaned("2026-11", 8, 12, 17),
    Prognosemaaned("2026-12", 10, 15, 21),
    Prognosemaaned("2027-01", 0, 3, 6),
    Prognosemaaned("2027-02", 12, 18, 25),
    Prognosemaaned("2027-03", 9, 14, 20),
    Prognosemaaned("2027-04", 7, 11, 16),
)


def test_haandregnede_scenariototaler() -> None:
    scenarioer = lag_scenarioer(PROGNOSE)
    assert (scenarioer.scenario_p10, scenarioer.scenario_p50, scenarioer.scenario_p90) == (
        46,
        73,
        105,
    )


def test_haandregnede_scenariomaaneder() -> None:
    assert lag_scenarioer(PROGNOSE).maaneder == (
        Scenariomaaned("2026-11", 8, 12, 17),
        Scenariomaaned("2026-12", 10, 15, 21),
        Scenariomaaned("2027-01", 0, 3, 6),
        Scenariomaaned("2027-02", 12, 18, 25),
        Scenariomaaned("2027-03", 9, 14, 20),
        Scenariomaaned("2027-04", 7, 11, 16),
    )
