"""NFR-5: håndregnet fasit for WAPE, intervalldekning og totaler (Story 5.2).

Backtest-punktene er skrevet for hånd i heltall og sendes direkte til
`lag_metrikker` og `lag_sammendrag`, uten AutoETS. Hvert punkt er
(faktisk, p10, p50, p90, avvik, i_spenn), med avvik = |faktisk − p50| og
i_spenn = p10 ≤ faktisk ≤ p90.

Produktene:

    A  begge, dommer ets_slaar        faktisk 10+20+30+40+50+50 = 200
       ets:        avvik 2+2+0+5+0+3 = 12, treff 4  → WAPE 12/200 = 0,06,  dekning 4/6
       sesongnaiv: avvik 2+5+4+0+5+5 = 21, treff 3  → WAPE 21/200 = 0,105, dekning 3/6
    B  begge, dommer ets_taper        faktisk 1+2+3+0+2+2 = 10
       ets:        avvik 2+0+2+1+2+2 = 9,  treff 5  → WAPE 9/10 = 0,9,     dekning 5/6
       sesongnaiv: avvik 0+1+0+1+0+1 = 3,  treff 3  → WAPE 3/10 = 0,3,     dekning 3/6
    C  begge, kan_ikke_sammenlignes   faktisk 0+0+0+0+0+0 = 0
       ets:        avvik 1+0+2+0+1+0 = 4,  treff 5  → WAPE None, dekning 5/6
       sesongnaiv: avvik 0+0+1+0+0+0 = 1,  treff 5  → WAPE None, dekning 5/6
    D  bare sesongnaiv                faktisk 5·6 = 30
       sesongnaiv: avvik 1+1+0+0+2+0 = 4,  treff 3  → WAPE 4/30, dekning 3/6
    E  ingen                          ingen punkter → {}

S = {A, B} (C har sum_faktisk = 0, D har bare baseline, E ingen backtest):

    total WAPE ets        = (12 + 9) / (200 + 10) = 21/210 = 0,1
    total WAPE sesongnaiv = (21 + 3) / (200 + 10) = 24/210
    total dekning ets        = (4 + 5) / (6 + 6) = 9/12 = 0,75
    total dekning sesongnaiv = (3 + 3) / (6 + 6) = 6/12 = 0,5
    m = 2, n = 1 (bare A har ets_slaar)

Snittet av ETS-WAPE per produkt i S er (0,06 + 0,9) / 2 = 0,48 ≠ 0,1.
"""

from prognos.domene.metrikker import lag_metrikker, lag_sammendrag
from prognos.domene.nivaa import klassifiser, kort_historikk
from prognos.domene.typer import BacktestMetrikk, BacktestPunkt, Dommer, Produkt

MAANEDER = ("2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")
OPPRINNELSER = ("2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09")

Rad = tuple[int, int, int, int, int, bool]


def _punkter(rader: tuple[Rad, ...]) -> tuple[BacktestPunkt, ...]:
    return tuple(
        BacktestPunkt(m, o, faktisk, p10, p50, p90, avvik, i_spenn)
        for m, o, (faktisk, p10, p50, p90, avvik, i_spenn) in zip(
            MAANEDER, OPPRINNELSER, rader, strict=True
        )
    )


# (faktisk, p10, p50, p90, avvik, i_spenn)
BACKTEST = {
    "A": {
        "ets": _punkter(
            (
                (10, 9, 12, 15, 2, True),
                (20, 15, 18, 21, 2, True),
                (30, 25, 30, 35, 0, True),
                (40, 41, 45, 49, 5, False),
                (50, 45, 50, 55, 0, True),
                (50, 44, 47, 49, 3, False),
            )
        ),
        "sesongnaiv": _punkter(
            (
                (10, 8, 8, 8, 2, False),
                (20, 20, 25, 30, 5, True),
                (30, 20, 26, 32, 4, True),
                (40, 35, 40, 45, 0, True),
                (50, 51, 55, 59, 5, False),
                (50, 51, 55, 60, 5, False),
            )
        ),
    },
    "B": {
        "ets": _punkter(
            (
                (1, 1, 3, 5, 2, True),
                (2, 1, 2, 4, 0, True),
                (3, 3, 5, 7, 2, True),
                (0, 0, 1, 2, 1, True),
                (2, 0, 0, 1, 2, False),
                (2, 2, 4, 6, 2, True),
            )
        ),
        "sesongnaiv": _punkter(
            (
                (1, 1, 1, 1, 0, True),
                (2, 3, 3, 3, 1, False),
                (3, 3, 3, 3, 0, True),
                (0, 1, 1, 1, 1, False),
                (2, 2, 2, 2, 0, True),
                (2, 1, 1, 1, 1, False),
            )
        ),
    },
    "C": {
        "ets": _punkter(
            (
                (0, 0, 1, 2, 1, True),
                (0, 0, 0, 1, 0, True),
                (0, 1, 2, 3, 2, False),
                (0, 0, 0, 0, 0, True),
                (0, 0, 1, 2, 1, True),
                (0, 0, 0, 1, 0, True),
            )
        ),
        "sesongnaiv": _punkter(
            (
                (0, 0, 0, 0, 0, True),
                (0, 0, 0, 0, 0, True),
                (0, 1, 1, 1, 1, False),
                (0, 0, 0, 0, 0, True),
                (0, 0, 0, 0, 0, True),
                (0, 0, 0, 0, 0, True),
            )
        ),
    },
    "D": {
        "sesongnaiv": _punkter(
            (
                (5, 4, 4, 4, 1, False),
                (5, 6, 6, 6, 1, False),
                (5, 5, 5, 5, 0, True),
                (5, 5, 5, 5, 0, True),
                (5, 7, 7, 7, 2, False),
                (5, 3, 5, 7, 0, True),
            )
        ),
    },
    "E": {},
}


def _produkt(produkt_id: str, lengde: int, dommer: Dommer | None) -> Produkt:
    nivaa, modell, backtest = klassifiser(lengde)
    return Produkt(
        produkt_id=produkt_id,
        historikklengde=lengde,
        historikknivaa=nivaa,
        prognosemodell=modell,
        backtest_nivaa=backtest,
        dommer=dommer,
        flagg_kort_historikk=kort_historikk(nivaa),
        flagg_ets_taper=dommer == "ets_taper",
        liste_wape=None,
        rang=0,
    )


PRODUKTER = (
    _produkt("A", 36, "ets_slaar"),
    _produkt("B", 36, "ets_taper"),
    _produkt("C", 36, "kan_ikke_sammenlignes"),
    _produkt("D", 24, None),
    _produkt("E", 12, None),
)


def test_produktene_har_forventet_backtest_nivaa() -> None:
    assert [p.backtest_nivaa for p in PRODUKTER] == [
        "begge",
        "begge",
        "begge",
        "sesongnaiv",
        "ingen",
    ]


def test_haandskrevne_punkter_er_konsistente() -> None:
    """Hvert punkt har avvik = |faktisk − p50| og i_spenn = p10 ≤ faktisk ≤ p90."""
    for produkt_id, per_modell in BACKTEST.items():
        for modell, punkter in per_modell.items():
            for p in punkter:
                hvor = (produkt_id, modell, p.maaned)
                assert p.avvik == abs(p.faktisk - p.p50), hvor
                assert p.i_spenn == (p.p10 <= p.faktisk <= p.p90), hvor


def test_haandregnede_metrikker_per_produkt_og_modell() -> None:
    assert lag_metrikker(BACKTEST) == {
        "A": {
            "ets": BacktestMetrikk(6, 200, 12, 12 / 200, 4, 4 / 6),
            "sesongnaiv": BacktestMetrikk(6, 200, 21, 21 / 200, 3, 3 / 6),
        },
        "B": {
            "ets": BacktestMetrikk(6, 10, 9, 9 / 10, 5, 5 / 6),
            "sesongnaiv": BacktestMetrikk(6, 10, 3, 3 / 10, 3, 3 / 6),
        },
        "C": {
            "ets": BacktestMetrikk(6, 0, 4, None, 5, 5 / 6),
            "sesongnaiv": BacktestMetrikk(6, 0, 1, None, 5, 5 / 6),
        },
        "D": {"sesongnaiv": BacktestMetrikk(6, 30, 4, 4 / 30, 3, 3 / 6)},
        "E": {},
    }


def test_haandregnede_totaler() -> None:
    sammendrag = lag_sammendrag(PRODUKTER, lag_metrikker(BACKTEST))
    assert sammendrag.total_wape.ets == 21 / 210
    assert sammendrag.total_wape.sesongnaiv == 24 / 210
    assert sammendrag.total_dekning.ets == 9 / 12
    assert sammendrag.total_dekning.sesongnaiv == 6 / 12
    assert (sammendrag.m, sammendrag.n) == (2, 1)


def test_total_wape_er_ikke_snittet_per_produkt() -> None:
    sammendrag = lag_sammendrag(PRODUKTER, lag_metrikker(BACKTEST))
    assert sammendrag.total_wape.ets == 0.1
    assert sammendrag.total_wape.ets != (12 / 200 + 9 / 10) / 2


def test_ingen_salg_gir_wape_none_og_er_utenfor_s() -> None:
    """Krav fra Mathias: C har `begge` og sum_faktisk = 0. WAPE er `None` for
    begge modellene, og sammendraget er det samme som når C er fjernet."""
    metrikker = lag_metrikker(BACKTEST)
    assert metrikker["C"]["ets"].wape is None
    assert metrikker["C"]["sesongnaiv"].wape is None

    uten_c = {k: v for k, v in metrikker.items() if k != "C"}
    produkter_uten_c = tuple(p for p in PRODUKTER if p.produkt_id != "C")
    med = lag_sammendrag(PRODUKTER, metrikker)
    uten = lag_sammendrag(produkter_uten_c, uten_c)
    assert med == uten
    assert med.m == 2


def test_bare_baseline_er_utenfor_s() -> None:
    """D har WAPE per produkt, men er ikke med i totalen. Med D som `begge`
    (og samme metrikk for ETS) ville m blitt 3."""
    metrikker = lag_metrikker(BACKTEST)
    assert metrikker["D"]["sesongnaiv"].wape == 4 / 30
    sammendrag = lag_sammendrag(PRODUKTER, metrikker)
    assert sammendrag.m == 2
    assert sammendrag.total_wape.sesongnaiv == 24 / 210

    d_begge = _produkt("D", 36, "lik")
    med_d = {**metrikker, "D": {**metrikker["D"], "ets": metrikker["D"]["sesongnaiv"]}}
    assert lag_sammendrag((*PRODUKTER[:3], d_begge, PRODUKTER[4]), med_d).m == 3
