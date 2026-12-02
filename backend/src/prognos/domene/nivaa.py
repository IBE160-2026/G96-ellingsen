"""Historikklengde og nivå (AD-6). Eneste kilde for grensene 12, 18, 24 og 30."""

from prognos.domene.typer import BacktestNivaa, Historikknivaa, Prognosemodell
from prognos.domene.utfylling import maanedsindeks

GRENSE_SESONGNAIV = 12
GRENSE_BACKTEST_SESONGNAIV = 18
GRENSE_ETS = 24
GRENSE_BACKTEST_BEGGE = 30


def historikklengde(foerste: str, siste: str) -> int:
    """Antall måneder fra `foerste` til og med `siste`, med begge endepunktene."""
    return maanedsindeks(siste) - maanedsindeks(foerste) + 1


def klassifiser(lengde: int) -> tuple[Historikknivaa, Prognosemodell | None, BacktestNivaa]:
    """(`historikknivaa`, `prognosemodell`, `backtest_nivaa`) etter tabellen i AD-6."""
    if lengde < GRENSE_SESONGNAIV:
        return "ingen", None, "ingen"
    if lengde < GRENSE_BACKTEST_SESONGNAIV:
        return "sesongnaiv", "sesongnaiv", "ingen"
    if lengde < GRENSE_ETS:
        return "sesongnaiv", "sesongnaiv", "sesongnaiv"
    if lengde < GRENSE_BACKTEST_BEGGE:
        return "ets", "ets", "sesongnaiv"
    return "ets", "ets", "begge"


def kort_historikk(nivaa: Historikknivaa) -> bool:
    """`flagg_kort_historikk` (AD-7)."""
    return nivaa in ("ingen", "sesongnaiv")
