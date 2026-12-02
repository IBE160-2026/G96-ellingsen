"""Story 3.3: utfylling med 0 og advarsler (F14, FR-4).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen).
"""

from prognos.domene.typer import Advarsel, LestRad, Salg
from prognos.domene.utfylling import fyll_ut


def _rad(produkt_id: str, maaned: str, antall: str = "5") -> LestRad:
    return LestRad(2, produkt_id, maaned, antall, 3)


def test_ett_hull_gir_en_utfylt_maaned_og_en_advarsel() -> None:
    salg, advarsler = fyll_ut([_rad("A", "2025-01"), _rad("A", "2025-03", "7")], "2025-03")
    assert salg == (
        Salg("A", "2025-01", 5, False),
        Salg("A", "2025-02", 0, True),
        Salg("A", "2025-03", 7, False),
    )
    assert advarsler == [
        Advarsel(
            produkt_id="A",
            maaneder=["2025-02"],
            melding="A: 1 måned fylt inn med 0 (2025-02)",
        )
    ]


def test_manglende_siste_maaneder_fylles_frem_til_siste_maaned() -> None:
    rader = [_rad("A", m) for m in ("2025-01", "2025-02", "2025-03")] + [
        _rad("B", m)
        for m in ("2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06")
    ]
    salg, advarsler = fyll_ut(rader, "2025-06")
    assert [(s.maaned, s.antall, s.utfylt) for s in salg if s.produkt_id == "A"] == [
        ("2025-01", 5, False),
        ("2025-02", 5, False),
        ("2025-03", 5, False),
        ("2025-04", 0, True),
        ("2025-05", 0, True),
        ("2025-06", 0, True),
    ]
    assert [a.melding for a in advarsler] == [
        "A: 3 måneder fylt inn med 0 (2025-04, 2025-05, 2025-06)"
    ]


def test_advarsler_entall_flertall_og_sortering() -> None:
    rader = [
        _rad("Kjøttboller", "2025-07"),
        _rad("Kjøttboller", "2025-01"),
        _rad("Kjøttboller", "2025-05"),
        _rad("B", "2025-06"),
        _rad("B", "2025-08"),
        _rad("A", "2025-08"),
    ]
    _, advarsler = fyll_ut(rader, "2025-08")
    assert [a.model_dump() for a in advarsler] == [
        {
            "produkt_id": "B",
            "maaneder": ["2025-07"],
            "melding": "B: 1 måned fylt inn med 0 (2025-07)",
        },
        {
            "produkt_id": "Kjøttboller",
            "maaneder": ["2025-02", "2025-03", "2025-04", "2025-06", "2025-08"],
            "melding": "Kjøttboller: 5 måneder fylt inn med 0 "
            "(2025-02, 2025-03, 2025-04, 2025-06, 2025-08)",
        },
    ]


def test_utfylling_over_aarsskifte() -> None:
    salg, _ = fyll_ut([_rad("A", "2024-11"), _rad("A", "2025-02")], "2025-02")
    assert [s.maaned for s in salg] == ["2024-11", "2024-12", "2025-01", "2025-02"]


def test_ingen_hull_gir_ingen_advarsler() -> None:
    salg, advarsler = fyll_ut([_rad("A", "2025-01"), _rad("A", "2025-02")], "2025-02")
    assert advarsler == []
    assert not any(s.utfylt for s in salg)
