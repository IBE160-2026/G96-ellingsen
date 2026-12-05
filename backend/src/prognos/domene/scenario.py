"""Scenarioer og scenariototaler fra den avrundede prognosen (AD-1, AD-3, AD-5).

Pessimistisk = P10, Forventet = P50 og Optimistisk = P90 i hver måned.
Totalene er summen av de avrundede heltallene per P-verdi. Ingenting rundes her.
"""

from collections.abc import Mapping

from prognos.domene.feil import KjoringFeil
from prognos.domene.modeller import HORISONT
from prognos.domene.typer import Prognosemaaned, Scenariomaaned, Scenarioer


def lag_scenarioer(prognose: tuple[Prognosemaaned, ...]) -> Scenarioer:
    """Scenarioene for ett produkt.

    En tom prognose (nivå `ingen`) gir ingen måneder og `None` i alle totalene.
    En prognose som ikke er tom og ikke har nøyaktig `HORISONT` måneder, eller
    som bryter P10 ≤ P50 ≤ P90 i en måned, gir `KjoringFeil`.
    """
    if not prognose:
        return Scenarioer(maaneder=(), scenario_p10=None, scenario_p50=None, scenario_p90=None)
    if len(prognose) != HORISONT:
        raise KjoringFeil(f"Prognosen har {len(prognose)} måneder, ikke {HORISONT}")
    for m in prognose:
        if not (m.p10 <= m.p50 <= m.p90):
            raise KjoringFeil(f"P10 ≤ P50 ≤ P90 holder ikke for {m.maaned}")

    maaneder = tuple(
        Scenariomaaned(
            maaned=m.maaned, pessimistisk=m.p10, forventet=m.p50, optimistisk=m.p90
        )
        for m in prognose
    )
    return Scenarioer(
        maaneder=maaneder,
        scenario_p10=int(sum(m.p10 for m in prognose)),
        scenario_p50=int(sum(m.p50 for m in prognose)),
        scenario_p90=int(sum(m.p90 for m in prognose)),
    )


def lag_alle_scenarioer(
    prognoser: Mapping[str, tuple[Prognosemaaned, ...]],
) -> dict[str, Scenarioer]:
    """Scenarioer for alle produktene i `prognoser`, sortert på `produkt_id`."""
    return {produkt_id: lag_scenarioer(prognoser[produkt_id]) for produkt_id in sorted(prognoser)}
