"""Story 3.3: pipelinen fra bytes til `Kjoreresultat` eller `avvist`-rapport (AD-1, AD-8).

Fasiten står som literaler her. Testdata leses som bytes.
"""

from pathlib import Path

import prognos.konstanter
from prognos.domene.pipeline import kjoer
from prognos.domene.typer import Kjoreresultat, Valideringsrapport

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"


def _csv(rader: list[tuple[str, str, int]], skilletegn: str = ",") -> bytes:
    linjer = [skilletegn.join(("produkt_id", "maaned", "antall"))]
    linjer += [skilletegn.join((p, m, str(a))) for p, m, a in rader]
    return ("\n".join(linjer) + "\n").encode("utf-8")


def _serie(produkt_id: str, foerste: str, siste: str) -> list[tuple[str, str, int]]:
    aar, mm = map(int, foerste.split("-"))
    rader: list[tuple[str, str, int]] = []
    while True:
        maaned = f"{aar:04d}-{mm:02d}"
        rader.append((produkt_id, maaned, 3))
        if maaned == siste:
            return rader
        aar, mm = (aar + 1, 1) if mm == 12 else (aar, mm + 1)


def _godkjent(innhold: bytes) -> Kjoreresultat:
    resultat = kjoer(innhold, "test.csv")
    assert isinstance(resultat, Kjoreresultat)
    return resultat


def test_grensene_gjennom_pipelinen() -> None:
    # Siste måned er 2026-10. Første måned gir lengdene 11, 12, 17, 18, 23, 24, 29 og 30.
    foerste = {
        "L11": "2025-12",
        "L12": "2025-11",
        "L17": "2025-06",
        "L18": "2025-05",
        "L23": "2024-12",
        "L24": "2024-11",
        "L29": "2024-06",
        "L30": "2024-05",
    }
    rader = [r for p, f in foerste.items() for r in _serie(p, f, "2026-10")]
    resultat = _godkjent(_csv(rader))
    tabell = {
        p.produkt_id: (
            p.historikklengde,
            p.historikknivaa,
            p.prognosemodell,
            p.backtest_nivaa,
            p.flagg_kort_historikk,
        )
        for p in resultat.produkter
    }
    assert tabell == {
        "L11": (11, "ingen", None, "ingen", True),
        "L12": (12, "sesongnaiv", "sesongnaiv", "ingen", True),
        "L17": (17, "sesongnaiv", "sesongnaiv", "ingen", True),
        "L18": (18, "sesongnaiv", "sesongnaiv", "sesongnaiv", True),
        "L23": (23, "sesongnaiv", "sesongnaiv", "sesongnaiv", True),
        "L24": (24, "ets", "ets", "sesongnaiv", False),
        "L29": (29, "ets", "ets", "sesongnaiv", False),
        "L30": (30, "ets", "ets", "begge", False),
    }


def test_begge_endepunktene_gjennom_pipelinen() -> None:
    # PRD §11.2: 2025-11 til 2026-10 er 12 måneder, 2025-12 til 2026-10 er 11.
    rader = _serie("A", "2025-11", "2026-10") + _serie("B", "2025-12", "2026-10")
    resultat = _godkjent(_csv(rader))
    assert [(p.produkt_id, p.historikklengde, p.historikknivaa) for p in resultat.produkter] == [
        ("A", 12, "sesongnaiv"),
        ("B", 11, "ingen"),
    ]


def test_en_maaned_lik_siste_maaned_gir_lengde_1() -> None:
    rader = _serie("A", "2025-01", "2025-06") + [("B", "2025-06", 2)]
    resultat = _godkjent(_csv(rader))
    assert [(p.produkt_id, p.historikklengde, p.historikknivaa) for p in resultat.produkter] == [
        ("A", 6, "ingen"),
        ("B", 1, "ingen"),
    ]


def test_syntetisk_gir_godkjent_rapport() -> None:
    resultat = _godkjent(SYNTETISK.read_bytes())
    assert resultat.rapport.model_dump() == {
        "status": "godkjent",
        "feil": [],
        "advarsler": [],
        "antall_produkter": 24,
        "per_nivaa": {"ingen": 1, "sesongnaiv": 2, "ets": 21},
        "antall_kort_historikk": 3,
    }
    assert resultat.siste_maaned == "2026-10"
    assert resultat.skilletegn == ","
    assert resultat.filnavn == "test.csv"


def test_syntetisk_rang_wape_og_sammendrag() -> None:
    resultat = _godkjent(SYNTETISK.read_bytes())
    ider = [p.produkt_id for p in resultat.produkter]
    assert ider == sorted(ider)
    assert sorted(p.rang for p in resultat.produkter) == list(range(1, 25))
    assert sorted(p.rang for p in resultat.produkter if p.flagg_kort_historikk) == [1, 2, 3]
    assert all(
        p.liste_wape is None and p.dommer is None and p.flagg_ets_taper is False
        for p in resultat.produkter
    )
    assert resultat.sammendrag.model_dump() == {
        "total_wape": {"sesongnaiv": None, "ets": None},
        "total_dekning": {"sesongnaiv": None, "ets": None},
        "n": 0,
        "m": 0,
    }


def test_salg_er_sortert_og_utfylt() -> None:
    innhold = _csv(
        [("B", "2025-02", 4), ("A", "2025-03", 1), ("A", "2025-01", 2)], skilletegn=";"
    )
    resultat = _godkjent(innhold)
    assert resultat.skilletegn == ";"
    assert [(s.produkt_id, s.maaned, s.antall, s.utfylt) for s in resultat.salg] == [
        ("A", "2025-01", 2, False),
        ("A", "2025-02", 0, True),
        ("A", "2025-03", 1, False),
        ("B", "2025-02", 4, False),
        ("B", "2025-03", 0, True),
    ]
    assert [a.melding for a in resultat.rapport.advarsler] == [
        "A: 1 måned fylt inn med 0 (2025-02)",
        "B: 1 måned fylt inn med 0 (2025-03)",
    ]


def test_samme_bytes_gir_likt_resultat() -> None:
    innhold = SYNTETISK.read_bytes()
    assert kjoer(innhold, "syntetisk.csv") == kjoer(innhold, "syntetisk.csv")


def test_avvist_fil_gir_avvist_rapport() -> None:
    innhold = b"produkt_id,maaned,antall\nP-1,2025-13,5\n"
    resultat = kjoer(innhold, "feil.csv")
    assert isinstance(resultat, Valideringsrapport)
    assert resultat.model_dump() == {
        "status": "avvist",
        "feil": [
            {
                "kode": "maaned_format",
                "melding": "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12",
                "rader": [2],
            }
        ],
        "advarsler": [],
        "antall_produkter": 0,
        "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
        "antall_kort_historikk": 0,
    }
