"""Story 5.3: dommer, flagget *ETS taper* og `liste_wape` (AD-7, FR-17).

Metrikkene er skrevet for hånd. `ets_taper.csv` går gjennom de ekte modellene.
"""

from collections.abc import Mapping
from pathlib import Path

import pytest

import prognos.konstanter
from prognos.domene.backtest import lag_backtest
from prognos.domene.dommer import regn_dommer, sett_dommer, sjekk_samsvar
from prognos.domene.feil import KjoringFeil
from prognos.domene.metrikker import lag_metrikker
from prognos.domene.nivaa import klassifiser, kort_historikk
from prognos.domene.pipeline import kjoer
from prognos.domene.rangering import sett_rang
from prognos.domene.typer import BacktestMetrikk, Kjoreresultat, Produkt, Prognosemodell

Metrikker = Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]]

ETS_TAPER = Path(prognos.konstanter.BACKEND_MAPPE) / "tests" / "data" / "ets_taper.csv"


def _m(sum_faktisk: int, sum_avvik: int, wape: float | None = None) -> BacktestMetrikk:
    """Metrikk med `wape` = sum_avvik / sum_faktisk, med mindre `wape` gis eksplisitt."""
    if wape is None and sum_faktisk:
        wape = sum_avvik / sum_faktisk
    return BacktestMetrikk(6, sum_faktisk, sum_avvik, wape, 3, 0.5)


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


@pytest.mark.parametrize(
    ("ets_avvik", "baseline_avvik", "dommer", "flagget"),
    [
        (10, 20, "ets_slaar", False),
        (20, 10, "ets_taper", True),
        (15, 15, "lik", False),
    ],
)
def test_ets_slaar_taper_lik(
    ets_avvik: int, baseline_avvik: int, dommer: str, flagget: bool
) -> None:
    produkt = sett_dommer(
        [_produkt("a", 36)], {"a": {"ets": _m(100, ets_avvik), "sesongnaiv": _m(100, baseline_avvik)}}
    )[0]
    assert produkt.dommer == dommer
    assert produkt.flagg_ets_taper is flagget
    assert produkt.liste_wape == ets_avvik / 100
    assert produkt.prognosemodell == "ets"


def test_dommer_sammenligner_sum_avvik_ikke_wape() -> None:
    """Krav 1 fra Mathias: `wape`-feltet peker motsatt vei av `sum_avvik`.
    Heltallene sier at ETS slår baseline (10 < 20)."""
    per_modell = {"ets": _m(100, 10, wape=0.9), "sesongnaiv": _m(100, 20, wape=0.1)}
    assert regn_dommer("begge", per_modell) == "ets_slaar"
    produkt = sett_dommer([_produkt("a", 36)], {"a": per_modell})[0]
    assert (produkt.dommer, produkt.flagg_ets_taper) == ("ets_slaar", False)


def test_lik_sum_avvik_gir_lik_og_ikke_flagg() -> None:
    """Krav 2 fra Mathias: lik `sum_avvik` gir `lik`, verken `ets_slaar` eller
    `ets_taper`, og ingen flagg."""
    per_modell = {"ets": _m(50, 7), "sesongnaiv": _m(50, 7)}
    assert regn_dommer("begge", per_modell) == "lik"
    produkt = sett_dommer([_produkt("a", 36)], {"a": per_modell})[0]
    assert produkt.dommer == "lik"
    assert produkt.flagg_ets_taper is False


def test_ingen_salg_kan_ikke_sammenlignes() -> None:
    per_modell = {"ets": _m(0, 4), "sesongnaiv": _m(0, 1)}
    produkt = sett_dommer([_produkt("a", 36)], {"a": per_modell})[0]
    assert produkt.dommer == "kan_ikke_sammenlignes"
    assert produkt.flagg_ets_taper is False
    assert produkt.liste_wape is None


def test_bare_baseline_aldri_flagget_og_baseline_wape() -> None:
    """Bare baseline gir dommer `None` og ingen flagg, selv med høy WAPE."""
    produkt = sett_dommer([_produkt("a", 24)], {"a": {"sesongnaiv": _m(30, 29)}})[0]
    assert produkt.dommer is None
    assert produkt.flagg_ets_taper is False
    assert produkt.liste_wape == 29 / 30
    assert produkt.prognosemodell == "ets"


def test_ingen_backtest() -> None:
    produkt = sett_dommer([_produkt("a", 12)], {"a": {}})[0]
    assert (produkt.dommer, produkt.flagg_ets_taper, produkt.liste_wape) == (None, False, None)
    assert regn_dommer("ingen", {}) is None


def test_returnerer_sortert_paa_produkt_id() -> None:
    produkter = [_produkt("b", 12), _produkt("a", 24)]
    metrikker = {"a": {"sesongnaiv": _m(10, 1)}, "b": {}}
    assert [p.produkt_id for p in sett_dommer(produkter, metrikker)] == ["a", "b"]
    assert [p.produkt_id for p in sjekk_samsvar(produkter, metrikker)] == ["a", "b"]


@pytest.mark.parametrize(
    ("produkter", "metrikker"),
    [
        ([_produkt("a", 36)], {}),  # mangler metrikk
        ([_produkt("a", 12)], {"a": {}, "b": {}}),  # ekstra metrikk
        ([_produkt("a", 12), _produkt("a", 12)], {"a": {}}),  # duplikat
        ([_produkt("a", 36)], {"a": {"sesongnaiv": _m(10, 1)}}),  # begge uten ets
        ([_produkt("a", 24)], {"a": {}}),  # bare baseline uten metrikk
        ([_produkt("a", 12)], {"a": {"sesongnaiv": _m(10, 1)}}),  # ingen med metrikk
        ([_produkt("a", 36)], {"a": {"ets": _m(10, 1), "sesongnaiv": _m(11, 1)}}),  # ulik sum
    ],
)
def test_samsvarsfeil(produkter: list[Produkt], metrikker: Metrikker) -> None:
    with pytest.raises(KjoringFeil):
        sett_dommer(produkter, metrikker)


@pytest.fixture(scope="module")
def ets_taper() -> tuple[Kjoreresultat, Metrikker, Produkt]:
    resultat = kjoer(ETS_TAPER.read_bytes(), "ets_taper.csv")
    assert isinstance(resultat, Kjoreresultat)
    backtest = lag_backtest(resultat.salg, resultat.produkter, resultat.siste_maaned)
    metrikker = lag_metrikker(backtest)
    (produkt,) = sett_dommer(resultat.produkter, metrikker)
    return resultat, metrikker, produkt


def test_ets_taper_csv_gjennom_de_ekte_modellene(
    ets_taper: tuple[Kjoreresultat, Metrikker, Produkt],
) -> None:
    """AC: `ets_taper.csv` gir `ets_taper`, flagget, begge WAPE-tallene og ETS
    som prognosemodell (FR-17)."""
    resultat, metrikker, produkt = ets_taper
    assert resultat.siste_maaned == "2026-10"
    assert produkt.produkt_id == "ETS-TAPER"
    assert produkt.historikklengde == 36
    assert produkt.backtest_nivaa == "begge"
    assert produkt.dommer == "ets_taper"
    assert produkt.flagg_ets_taper is True
    assert produkt.prognosemodell == "ets"
    per_modell = metrikker["ETS-TAPER"]
    assert per_modell["ets"].wape is not None
    assert per_modell["sesongnaiv"].wape is not None
    assert produkt.liste_wape == per_modell["ets"].wape


def test_ets_taper_csv_baseline_treffer_eksakt(
    ets_taper: tuple[Kjoreresultat, Metrikker, Produkt],
) -> None:
    """Siste år gjentar året før, så sesongnaiv treffer eksakt. Faktisk for
    2026-05…2026-10 er 150 + 140 + 90 + 70 + 55 + 45 = 550."""
    _, metrikker, _ = ets_taper
    baseline = metrikker["ETS-TAPER"]["sesongnaiv"]
    assert (baseline.sum_faktisk, baseline.sum_avvik) == (550, 0)
    assert metrikker["ETS-TAPER"]["ets"].sum_faktisk == 550


def test_ets_taper_csv_ets_avvik(ets_taper: tuple[Kjoreresultat, Metrikker, Produkt]) -> None:
    """ETS `sum_avvik` = 135 er målt med de ekte modellene i planleggingen
    (Design Notes i speccen), ikke håndregnet."""
    _, metrikker, _ = ets_taper
    assert metrikker["ETS-TAPER"]["ets"].sum_avvik == 135


def test_ets_taper_csv_rangeres_med_ekte_metrikker(
    ets_taper: tuple[Kjoreresultat, Metrikker, Produkt],
) -> None:
    resultat, metrikker, _ = ets_taper
    (rangert,) = sett_rang(sett_dommer(resultat.produkter, metrikker), metrikker)
    assert rangert.produkt_id == "ETS-TAPER"
    assert rangert.rang == 1
