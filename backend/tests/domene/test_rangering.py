"""Story 3.3: rang uten WAPE (FR-19, første del; AD-7)."""

from dataclasses import replace

import pytest

from prognos.domene.rangering import sett_rang
from prognos.domene.typer import Produkt


def _produkt(produkt_id: str, flagget: bool, liste_wape: float | None = None) -> Produkt:
    return Produkt(
        produkt_id=produkt_id,
        historikklengde=12 if flagget else 36,
        historikknivaa="sesongnaiv" if flagget else "ets",
        prognosemodell="sesongnaiv" if flagget else "ets",
        backtest_nivaa="ingen" if flagget else "begge",
        dommer=None,
        flagg_kort_historikk=flagget,
        flagg_ets_taper=False,
        liste_wape=liste_wape,
        rang=0,
    )


def test_flaggede_foerst_og_saa_produkt_id_som_str() -> None:
    produkter = [
        _produkt("P-9", False),
        _produkt("P-10", False),
        _produkt("P-2", True),
        _produkt("P-11", True),
    ]
    rangert = sett_rang(produkter)
    assert [p.produkt_id for p in sorted(rangert, key=lambda p: p.rang)] == [
        "P-11",
        "P-2",
        "P-10",
        "P-9",
    ]
    # Produktene selv returneres sortert på `produkt_id`.
    assert [(p.produkt_id, p.rang) for p in rangert] == [
        ("P-10", 3),
        ("P-11", 1),
        ("P-2", 2),
        ("P-9", 4),
    ]


def test_ets_taper_alene_gir_flagget() -> None:
    ets_taper = replace(_produkt("P-9", False), flagg_ets_taper=True)
    rangert = sett_rang([_produkt("P-1", False), ets_taper])
    assert [(p.produkt_id, p.rang) for p in rangert] == [("P-1", 2), ("P-9", 1)]


def test_wape_avvises_til_epic_5() -> None:
    with pytest.raises(ValueError, match="Epic 5"):
        sett_rang([_produkt("P-1", False, 0.5)])
