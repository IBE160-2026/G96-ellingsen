"""Story 3.3: pipelinen fra bytes til `Kjoreresultat` eller `avvist`-rapport (AD-1, AD-8).
Story 5.4: hele løpet med backtest, metrikker, dommer, rang og sammendrag (AD-2).

Fasiten står som literaler her. Testdata leses som bytes.
"""

import logging
import re
from pathlib import Path

import pytest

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
    """Story 5.4: ekte rang, dommer og sammendrag på det syntetiske datasettet.

    Fasiten er egenskaper og tall fra fila (20 produkter med 36 måneder), ikke
    kodens egen output. Totalene regnes på nytt her fra backtest-punktene.
    """
    resultat = _godkjent(SYNTETISK.read_bytes())
    ider = [p.produkt_id for p in resultat.produkter]
    assert ider == sorted(ider)
    assert sorted(p.rang for p in resultat.produkter) == list(range(1, 25))

    begge = [p.produkt_id for p in resultat.produkter if p.backtest_nivaa == "begge"]
    assert begge == [f"P-{n}" for n in range(101, 121)]
    for p in resultat.produkter:
        assert set(resultat.backtest[p.produkt_id]) == set(resultat.metrikker[p.produkt_id])
        if p.backtest_nivaa == "begge":
            assert p.dommer in ("ets_slaar", "ets_taper", "lik")
            assert p.flagg_ets_taper == (p.dommer == "ets_taper")
            assert p.liste_wape is not None
        else:
            assert (p.dommer, p.flagg_ets_taper) == (None, False)
    # P-123 og P-124 har bare baseline-backtest, P-121 og P-122 ingen.
    wape = {p.produkt_id: p.liste_wape for p in resultat.produkter}
    assert wape["P-121"] is None and wape["P-122"] is None
    assert wape["P-123"] is not None and wape["P-124"] is not None

    # FR-19: flaggede først etter WAPE synkende med None sist, så uflaggede uten WAPE,
    # så resten etter WAPE synkende.
    rangert = sorted(resultat.produkter, key=lambda p: p.rang)
    flaggede = [p for p in rangert if p.flagg_kort_historikk or p.flagg_ets_taper]
    assert rangert[: len(flaggede)] == flaggede
    med_wape = [p.liste_wape for p in flaggede if p.liste_wape is not None]
    assert [p.liste_wape for p in flaggede] == med_wape + [None] * (len(flaggede) - len(med_wape))
    assert med_wape == sorted(med_wape, reverse=True)
    resten = [p.liste_wape for p in rangert[len(flaggede) :]]
    assert all(w is not None for w in resten)
    assert resten == sorted(resten, reverse=True)  # type: ignore[type-var]

    # Totalene regnet fra punktene over S (alle 20 har salg i de 6 månedene).
    def total(modell: str) -> tuple[float, float]:
        punkter = [b for i in begge for b in resultat.backtest[i][modell]]  # type: ignore[index]
        assert len(punkter) == 20 * 6
        return (
            sum(b.avvik for b in punkter) / sum(b.faktisk for b in punkter),
            sum(b.i_spenn for b in punkter) / len(punkter),
        )

    s = resultat.sammendrag
    assert s.m == 20
    assert s.n == sum(p.dommer == "ets_slaar" for p in resultat.produkter)
    assert (s.total_wape.ets, s.total_dekning.ets) == total("ets")
    assert (s.total_wape.sesongnaiv, s.total_dekning.sesongnaiv) == total("sesongnaiv")


def test_pipelinen_logger_stegene_i_rekkefoelge_med_tid(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="prognos.domene.pipeline")
    _godkjent(SYNTETISK.read_bytes())
    steg = []
    for r in caplog.records:
        if r.name != "prognos.domene.pipeline":
            continue
        assert r.levelno == logging.INFO
        treff = re.fullmatch(r"Pipelinesteg (\w+): (\d+\.\d{3}) s", r.getMessage())
        assert treff is not None, r.getMessage()
        assert float(treff.group(2)) >= 0
        steg.append(treff.group(1))
    assert steg == [
        "validering",
        "utfylling",
        "klassifisering",
        "prognose",
        "scenarioer",
        "backtest",
        "metrikker",
        "dommer",
        "rang",
        "sammendrag",
    ]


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
