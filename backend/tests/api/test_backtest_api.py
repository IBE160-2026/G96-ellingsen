"""Story 5.4: backtest i opplastingen og i API-et (AD-2, AD-3, AD-4, AD-7, AD-9).

Fasiten er uavhengige literaler (månedene, feltrekkefølgen, tallene fra fila) og
egenskaper (NFR-5: summene og brøkene i samme svar). ETS-verdiene håndregnes ikke.
Databasen leses og endres med `sqlite3`, uavhengig av SQLAlchemy-modellene.
"""

import csv
import io
import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import httpx
import pytest
from statsforecast import StatsForecast

import prognos.konstanter
from tests.conftest import SyntetiskOpplastet

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
TABELLER = ("datasett", "salg", "produkt", "prognose", "backtest_punkt", "backtest_metrikk")
# De 6 siste månedene i det syntetiske datasettet, som slutter i 2026-10.
BACKTEST_MAANEDER = ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
OPPRINNELSER = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"]
PUNKTFELT = ["maaned", "opprinnelse", "faktisk", "p10", "p50", "p90", "avvik", "i_spenn"]
METRIKKFELT = ["antall_punkt", "sum_faktisk", "sum_avvik", "wape", "antall_treff", "dekning"]
BEGGE = [f"P-{n}" for n in range(101, 121)]
BARE_BASELINE = ["P-123", "P-124"]
ALLE = [f"P-{n}" for n in range(101, 125)]

KJORING = {
    "rapport": {
        "status": "feilet",
        "feil": [
            {"kode": "kjoring", "melding": "Beregningen ga et ugyldig resultat.", "rader": []}
        ],
        "advarsler": [],
        "antall_produkter": 0,
        "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
        "antall_kort_historikk": 0,
    }
}


def _fila() -> dict[tuple[str, str], int]:
    tekst = SYNTETISK.read_text(encoding="utf-8-sig")
    return {
        (r["produkt_id"], r["maaned"]): int(r["antall"])
        for r in csv.DictReader(io.StringIO(tekst))
    }


async def _last_opp(klient: httpx.AsyncClient) -> httpx.Response:
    return await klient.post(
        "/api/datasets", files={"fil": ("syntetisk.csv", SYNTETISK.read_bytes(), "text/csv")}
    )


async def _last_opp_id(klient: httpx.AsyncClient) -> int:
    svar = await _last_opp(klient)
    assert svar.status_code == 201, svar.text
    datasett_id = svar.json()["datasett_id"]
    assert isinstance(datasett_id, int)
    return datasett_id


async def _hent(klient: httpx.AsyncClient, sti: str) -> Any:
    svar = await klient.get(sti)
    assert svar.status_code == 200, (sti, svar.text)
    return svar.json()


async def _detaljer(klient: httpx.AsyncClient, datasett_id: int) -> dict[str, dict[str, Any]]:
    return {p: await _hent(klient, f"/api/datasets/{datasett_id}/products/{p}") for p in ALLE}


def _antall_rader(db_sti: Path) -> dict[str, int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABELLER
        }


def _sjekk_modell(modell_backtest: dict[str, Any], produkt_id: str) -> None:
    """Formen, månedene, `faktisk` fra fila og punktreglene for én modell."""
    fila = _fila()
    assert list(modell_backtest) == ["metrikk", "punkter"]
    assert list(modell_backtest["metrikk"]) == METRIKKFELT
    punkter = modell_backtest["punkter"]
    assert [b["maaned"] for b in punkter] == BACKTEST_MAANEDER
    assert [b["opprinnelse"] for b in punkter] == OPPRINNELSER
    for b in punkter:
        assert list(b) == PUNKTFELT
        assert all(type(b[k]) is int for k in ("faktisk", "p10", "p50", "p90", "avvik"))
        assert type(b["i_spenn"]) is bool
        assert b["faktisk"] == fila[(produkt_id, b["maaned"])]
        assert 0 <= b["p10"] <= b["p50"] <= b["p90"]
        assert b["avvik"] == abs(b["faktisk"] - b["p50"])
        assert b["i_spenn"] == (b["p10"] <= b["faktisk"] <= b["p90"])


# --- Formen per backtest-nivå ------------------------------------------------------------


async def test_formen_for_ingen_sesongnaiv_og_begge(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    detaljer = await _detaljer(klient, datasett_id)
    liste_svar = await _hent(klient, f"/api/datasets/{datasett_id}/products")
    liste = {p["produkt_id"]: p for p in liste_svar}

    # Nivå `ingen`: P-121 (8 mnd) og P-122.
    for produkt_id in ("P-121", "P-122"):
        d = detaljer[produkt_id]
        assert d["backtest_nivaa"] == "ingen"
        assert d["backtest"] == {"sesongnaiv": None, "ets": None}
        assert d["dommer"] is None
        assert d["flagg_ets_taper"] is False
        assert liste[produkt_id]["liste_wape"] is None

    # Bare baseline: P-123 (kort historikk) og P-124 (24–29 mnd).
    for produkt_id in BARE_BASELINE:
        d = detaljer[produkt_id]
        assert d["backtest_nivaa"] == "sesongnaiv"
        assert list(d["backtest"]) == ["sesongnaiv", "ets"]
        assert d["backtest"]["ets"] is None
        _sjekk_modell(d["backtest"]["sesongnaiv"], produkt_id)
        assert (d["dommer"], d["flagg_ets_taper"]) == (None, False)
        assert liste[produkt_id]["liste_wape"] == d["backtest"]["sesongnaiv"]["metrikk"]["wape"]
        assert liste[produkt_id]["liste_wape"] is not None

    # Begge: P-101–P-120.
    for produkt_id in BEGGE:
        d = detaljer[produkt_id]
        assert d["backtest_nivaa"] == "begge"
        assert list(d["backtest"]) == ["sesongnaiv", "ets"]
        for modell in ("sesongnaiv", "ets"):
            _sjekk_modell(d["backtest"][modell], produkt_id)
        # Samme salg, så `faktisk` er lik for modellene.
        assert [b["faktisk"] for b in d["backtest"]["ets"]["punkter"]] == [
            b["faktisk"] for b in d["backtest"]["sesongnaiv"]["punkter"]
        ]
        assert d["dommer"] in ("ets_slaar", "ets_taper", "lik")
        assert d["flagg_ets_taper"] == (d["dommer"] == "ets_taper")
        ets = d["backtest"]["ets"]["metrikk"]["sum_avvik"]
        baseline = d["backtest"]["sesongnaiv"]["metrikk"]["sum_avvik"]
        forventet = "ets_slaar" if ets < baseline else "ets_taper" if ets > baseline else "lik"
        assert d["dommer"] == forventet
        assert liste[produkt_id]["liste_wape"] == d["backtest"]["ets"]["metrikk"]["wape"]
        assert liste[produkt_id]["flagg_ets_taper"] == d["flagg_ets_taper"]


async def test_nfr5_metrikkene_kan_regnes_etter_fra_punktene(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    detaljer = await _detaljer(klient, datasett_id)
    antall = 0
    for produkt_id, d in detaljer.items():
        for modell in ("sesongnaiv", "ets"):
            modell_backtest = d["backtest"][modell]
            if modell_backtest is None:
                continue
            antall += 1
            m = modell_backtest["metrikk"]
            punkter = modell_backtest["punkter"]
            sum_avvik = sum(b["avvik"] for b in punkter)
            sum_faktisk = sum(b["faktisk"] for b in punkter)
            treff = sum(b["i_spenn"] for b in punkter)
            assert m["sum_avvik"] == sum_avvik, (produkt_id, modell)
            assert m["sum_faktisk"] == sum_faktisk, (produkt_id, modell)
            assert m["wape"] == sum_avvik / sum_faktisk, (produkt_id, modell)
            assert m["antall_punkt"] == len(punkter) == 6
            assert m["antall_treff"] == treff
            assert m["dekning"] == treff / 6
    # 20 produkter med begge modellene og 2 med bare baseline.
    assert antall == 20 * 2 + 2


# --- F7 og F8 på det syntetiske datasettet (SM-C1, SM-C2) ----------------------------------


async def test_f7_total_wape_ets_er_lavere_enn_sesongnaiv(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    sammendrag = (await _hent(klient, f"/api/datasets/{datasett_id}"))["sammendrag"]
    assert sammendrag["m"] > 0
    total_wape = sammendrag["total_wape"]
    assert total_wape["ets"] < total_wape["sesongnaiv"]


async def test_f8_total_dekning_ets_er_mellom_065_og_095(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    sammendrag = (await _hent(klient, f"/api/datasets/{datasett_id}"))["sammendrag"]
    assert sammendrag["m"] > 0
    assert 0.65 <= sammendrag["total_dekning"]["ets"] <= 0.95


async def test_sammendraget_kan_regnes_etter_fra_detaljene(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    """AD-4: totalene over S (begge modellene og sum_faktisk > 0), ikke snittet av WAPE."""
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    sammendrag = (await _hent(klient, f"/api/datasets/{datasett_id}"))["sammendrag"]
    detaljer = await _detaljer(klient, datasett_id)
    s = [
        d
        for d in detaljer.values()
        if d["backtest_nivaa"] == "begge"
        and d["backtest"]["sesongnaiv"]["metrikk"]["sum_faktisk"] > 0
    ]
    assert len(s) == 20
    assert sammendrag["m"] == len(s)
    assert sammendrag["n"] == sum(d["dommer"] == "ets_slaar" for d in s)
    for modell in ("sesongnaiv", "ets"):
        metrikker = [d["backtest"][modell]["metrikk"] for d in s]
        assert sammendrag["total_wape"][modell] == sum(m["sum_avvik"] for m in metrikker) / sum(
            m["sum_faktisk"] for m in metrikker
        )
        assert sammendrag["total_dekning"][modell] == sum(
            m["antall_treff"] for m in metrikker
        ) / sum(m["antall_punkt"] for m in metrikker)


# --- Rangen ------------------------------------------------------------------------------


async def test_listen_er_sortert_paa_rang_etter_fr19(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    liste = await _hent(klient, f"/api/datasets/{datasett_id}/products")
    assert [p["rang"] for p in liste] == list(range(1, 25))

    flaggede = [p for p in liste if p["flagg_kort_historikk"] or p["flagg_ets_taper"]]
    # Flaggede først: P-121, P-122, P-123 har kort historikk.
    assert liste[: len(flaggede)] == flaggede
    assert {"P-121", "P-122", "P-123"} <= {p["produkt_id"] for p in flaggede}
    med_wape = [p["liste_wape"] for p in flaggede if p["liste_wape"] is not None]
    antall_uten = len(flaggede) - len(med_wape)
    assert [p["liste_wape"] for p in flaggede] == med_wape + [None] * antall_uten
    assert med_wape == sorted(med_wape, reverse=True)

    # Uflaggede: ingen uten WAPE i dette datasettet, resten etter WAPE synkende.
    resten = [p["liste_wape"] for p in liste[len(flaggede) :]]
    assert resten and all(w is not None for w in resten)
    assert resten == sorted(resten, reverse=True)


# --- Lest fra databasen, ikke regnet ved lesing --------------------------------------------


async def test_backtesten_leses_fra_databasen(klient: httpx.AsyncClient, db_sti: Path) -> None:
    datasett_id = await _last_opp_id(klient)
    # Verdier som ikke stemmer med hverandre: API-et skal ikke regne dem om.
    with closing(sqlite3.connect(db_sti)) as forbindelse, forbindelse:
        forbindelse.execute(
            "UPDATE backtest_punkt SET p50 = 99999, avvik = 7, i_spenn = 0"
            " WHERE datasett_id = ? AND produkt_id = 'P-101' AND modell = 'ets'"
            " AND maaned = '2026-10'",
            (datasett_id,),
        )
        forbindelse.execute(
            "UPDATE backtest_metrikk SET sum_avvik = 12345, wape = 0.5, dekning = 0.125"
            " WHERE datasett_id = ? AND produkt_id = 'P-101' AND modell = 'sesongnaiv'",
            (datasett_id,),
        )
        forbindelse.execute(
            "DELETE FROM backtest_metrikk"
            " WHERE datasett_id = ? AND produkt_id = 'P-102' AND modell = 'ets'",
            (datasett_id,),
        )

    p101 = await _hent(klient, f"/api/datasets/{datasett_id}/products/P-101")
    siste = p101["backtest"]["ets"]["punkter"][-1]
    assert (siste["maaned"], siste["p50"], siste["avvik"], siste["i_spenn"]) == (
        "2026-10",
        99999,
        7,
        False,
    )
    metrikk = p101["backtest"]["sesongnaiv"]["metrikk"]
    assert (metrikk["sum_avvik"], metrikk["wape"], metrikk["dekning"]) == (12345, 0.5, 0.125)

    # Uten metrikkrad er modellen ikke backtestet i svaret.
    p102 = await _hent(klient, f"/api/datasets/{datasett_id}/products/P-102")
    assert p102["backtest"]["ets"] is None
    assert p102["backtest"]["sesongnaiv"] is not None


# --- WAPE `null` når sum_faktisk = 0 --------------------------------------------------------


def _null_csv() -> bytes:
    """To produkter med 36 måneder (2023-11 til 2026-10). Z-0 har ekte salg, men 0 i de
    6 siste månedene. N-1 har vanlig salg hele perioden."""
    linjer = ["produkt_id,maaned,antall"]
    for produkt_id in ("N-1", "Z-0"):
        aar, mm = 2023, 11
        for i in range(36):
            antall = 40 + 2 * i + (15 if i % 12 in (5, 6) else 0)
            if produkt_id == "Z-0" and i >= 30:
                antall = 0
            linjer.append(f"{produkt_id},{aar:04d}-{mm:02d},{antall}")
            aar, mm = (aar + 1, 1) if mm == 12 else (aar, mm + 1)
    return ("\n".join(linjer) + "\n").encode("utf-8")


async def test_wape_null_naar_sum_faktisk_er_0(klient: httpx.AsyncClient, db_sti: Path) -> None:
    svar = await klient.post(
        "/api/datasets", files={"fil": ("null.csv", _null_csv(), "text/csv")}
    )
    assert svar.status_code == 201, svar.text
    datasett_id = svar.json()["datasett_id"]

    with closing(sqlite3.connect(db_sti)) as forbindelse:
        lagret = forbindelse.execute(
            "SELECT modell, sum_faktisk, wape FROM backtest_metrikk"
            " WHERE datasett_id = ? AND produkt_id = 'Z-0' ORDER BY modell",
            (datasett_id,),
        ).fetchall()
    assert lagret == [("ets", 0, None), ("sesongnaiv", 0, None)]

    z = await _hent(klient, f"/api/datasets/{datasett_id}/products/Z-0")
    assert z["backtest_nivaa"] == "begge"
    for modell in ("sesongnaiv", "ets"):
        assert z["backtest"][modell]["metrikk"]["sum_faktisk"] == 0
        assert z["backtest"][modell]["metrikk"]["wape"] is None
        assert [b["faktisk"] for b in z["backtest"][modell]["punkter"]] == [0] * 6
    assert z["dommer"] == "kan_ikke_sammenlignes"
    assert z["flagg_ets_taper"] is False

    liste_svar = await _hent(klient, f"/api/datasets/{datasett_id}/products")
    liste = {p["produkt_id"]: p for p in liste_svar}
    assert liste["Z-0"]["liste_wape"] is None
    assert liste["N-1"]["liste_wape"] is not None

    sammendrag = (await _hent(klient, f"/api/datasets/{datasett_id}"))["sammendrag"]
    assert sammendrag["m"] == 1


# --- Feil i backtesten ---------------------------------------------------------------------


class _Spionfeil(RuntimeError):
    pass


@pytest.mark.ekte_kjoering
async def test_unntak_fra_cross_validation_gir_500_kjoring_og_ingen_rader(
    klient: httpx.AsyncClient,
    db_sti: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    kall: list[int] = []

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        kall.append(1)
        raise _Spionfeil("spionen i StatsForecast.cross_validation kastet")

    monkeypatch.setattr(StatsForecast, "cross_validation", kaster)
    svar = await _last_opp(klient)
    assert kall
    assert svar.status_code == 500
    assert svar.json() == KJORING
    assert _antall_rader(db_sti) == {t: 0 for t in TABELLER}
    [post] = [r for r in caplog.records if r.name == "prognos.db.innlasting"]
    assert post.levelno == logging.ERROR
    assert "_Spionfeil: spionen i StatsForecast.cross_validation kastet" in caplog.text


async def test_godkjent_opplasting_skriver_backtest_radene(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    db_sti = syntetisk_opplastet.db_sti
    # 20 produkter × 2 modeller + 2 med bare baseline = 42 metrikker à 6 punkter.
    rader = _antall_rader(db_sti)
    assert (rader["backtest_metrikk"], rader["backtest_punkt"]) == (42, 42 * 6)
