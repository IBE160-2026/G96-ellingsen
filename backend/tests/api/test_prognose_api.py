"""Story 4.3: prognose og scenarioer i opplastingen og i API-et (AD-2, AD-3, AD-9).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen).
Databasen leses og endres med `sqlite3`, uavhengig av SQLAlchemy-modellene.
ETS-verdiene håndregnes ikke, så API-svarene sjekkes mot uavhengige egenskaper:
måneder, rekkefølge, antall og summer.
"""

import dataclasses
import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.exc import IntegrityError
from statsforecast import StatsForecast

import prognos.konstanter
from prognos.domene import pipeline
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import Kjoreresultat
from prognos.main import lag_app
from tests.conftest import SyntetiskOpplastet

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
TABELLER = ("datasett", "salg", "produkt", "prognose", "backtest_punkt", "backtest_metrikk")
INGEN_RADER = {t: 0 for t in TABELLER}
HORISONT = ["2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-04"]
ALLE_SYNTETISKE = [f"P-{n}" for n in range(101, 125)]

def _feilet(kode: str, melding: str) -> dict[str, object]:
    return {
        "rapport": {
            "status": "feilet",
            "feil": [{"kode": kode, "melding": melding, "rader": []}],
            "advarsler": [],
            "antall_produkter": 0,
            "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
            "antall_kort_historikk": 0,
        }
    }


KJORING = _feilet("kjoring", "Beregningen ga et ugyldig resultat.")
UVENTET = _feilet("uventet", "Det oppstod en uventet feil i PROGNOS. Feilen er logget.")


def _maaneder(foerste: str, antall: int) -> list[str]:
    aar, mm = map(int, foerste.split("-"))
    ut = []
    for _ in range(antall):
        ut.append(f"{aar:04d}-{mm:02d}")
        aar, mm = (aar + 1, 1) if mm == 12 else (aar, mm + 1)
    return ut


def _csv(serier: dict[str, list[str]]) -> bytes:
    """Et sesongmønster med litt variasjon, så modellen har noe å tilpasse."""
    linjer = ["produkt_id,maaned,antall"]
    for produkt_id, maaneder in serier.items():
        for i, m in enumerate(maaneder):
            linjer.append(f"{produkt_id},{m},{40 + 2 * i + (15 if i % 12 in (5, 6) else 0)}")
    return ("\n".join(linjer) + "\n").encode("utf-8")


@asynccontextmanager
async def _klient(db_sti: Path) -> AsyncIterator[httpx.AsyncClient]:
    app = lag_app(db_sti, seed_sti=None)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


async def _last_opp(klient: httpx.AsyncClient, innhold: bytes, filnavn: str) -> httpx.Response:
    return await klient.post("/api/datasets", files={"fil": (filnavn, innhold, "text/csv")})


async def _last_opp_id(klient: httpx.AsyncClient, innhold: bytes, filnavn: str) -> int:
    svar = await _last_opp(klient, innhold, filnavn)
    assert svar.status_code == 201, svar.text
    assert svar.json()["rapport"]["status"] == "godkjent"
    assert svar.json()["rapport"]["feil"] == []
    datasett_id = svar.json()["datasett_id"]
    assert isinstance(datasett_id, int)
    return datasett_id


def _sjekk_godkjent(opplastet: SyntetiskOpplastet) -> None:
    """De samme påstandene som `_last_opp_id`, mot POST-svaret i den felles fiksturen."""
    assert opplastet.status_code == 201, opplastet.svar
    assert opplastet.svar["rapport"]["status"] == "godkjent"
    assert opplastet.svar["rapport"]["feil"] == []
    assert isinstance(opplastet.datasett_id, int)


async def _detalj(
    klient: httpx.AsyncClient, datasett_id: int, produkt_id: str
) -> dict[str, Any]:
    svar = await klient.get(f"/api/datasets/{datasett_id}/products/{produkt_id}")
    assert svar.status_code == 200, svar.text
    return svar.json()


def _antall_rader(db_sti: Path) -> dict[str, int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABELLER
        }


def _sjekk_prognose(detalj: dict[str, Any]) -> None:
    """F1, F2, F6: 6 måneder stigende, heltall, 0 ≤ P10 ≤ P50 ≤ P90, totalen er summen."""
    prognose = detalj["prognose"]
    assert [m["maaned"] for m in prognose] == HORISONT
    for m in prognose:
        assert set(m) == {"maaned", "p10", "p50", "p90"}
        assert all(type(m[p]) is int for p in ("p10", "p50", "p90"))
        assert 0 <= m["p10"] <= m["p50"] <= m["p90"]
    total = detalj["scenariototal"]
    assert set(total) == {"p10", "p50", "p90"}
    for p in ("p10", "p50", "p90"):
        assert type(total[p]) is int
        assert total[p] == sum(m[p] for m in prognose)


# --- Godkjent ----------------------------------------------------------------------


async def test_ett_produkt_24_maaneder(klient: httpx.AsyncClient) -> None:
    datasett_id = await _last_opp_id(
        klient, _csv({"A": _maaneder("2024-11", 24)}), "ett.csv"
    )
    detalj = await _detalj(klient, datasett_id, "A")
    assert detalj["historikklengde"] == 24
    assert detalj["prognosemodell"] == "ets"
    _sjekk_prognose(detalj)


async def test_syntetisk_alle_produkter_og_ingen(
    syntetisk_opplastet: SyntetiskOpplastet,
) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    _sjekk_godkjent(syntetisk_opplastet)
    liste = (await klient.get(f"/api/datasets/{datasett_id}/products")).json()
    assert sorted(p["produkt_id"] for p in liste) == ALLE_SYNTETISKE

    med_prognose = 0
    for produkt_id in ALLE_SYNTETISKE:
        detalj = await _detalj(klient, datasett_id, produkt_id)
        if produkt_id == "P-121":
            assert detalj["prognosemodell"] is None
            assert detalj["prognose"] == []
            assert detalj["scenariototal"] is None
        else:
            assert detalj["prognosemodell"] in ("ets", "sesongnaiv")
            _sjekk_prognose(detalj)
            med_prognose += 1
    assert med_prognose == 23


async def test_scenariototal_leses_fra_databasen(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    # AD-9: API-et serialiserer lagrede verdier. Det regner ikke summen selv.
    datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    foer = await _detalj(klient, datasett_id, "P-101")
    # Ulike tillegg per kolonne, så P10 ≤ P50 ≤ P90 holder og ingen sum kan treffe.
    endret = {
        "p10": foer["scenariototal"]["p10"] + 1_000_001,
        "p50": foer["scenariototal"]["p50"] + 1_000_003,
        "p90": foer["scenariototal"]["p90"] + 1_000_007,
    }
    with closing(sqlite3.connect(db_sti)) as forbindelse, forbindelse:
        forbindelse.execute(
            "UPDATE produkt SET scenario_p10 = ?, scenario_p50 = ?, scenario_p90 = ?"
            " WHERE datasett_id = ? AND produkt_id = 'P-101'",
            (endret["p10"], endret["p50"], endret["p90"], datasett_id),
        )
    etter = await _detalj(klient, datasett_id, "P-101")
    assert etter["scenariototal"] == endret
    assert etter["prognose"] == foer["prognose"]


async def test_prognoseradene_i_databasen(syntetisk_opplastet: SyntetiskOpplastet) -> None:
    db_sti, datasett_id = syntetisk_opplastet.db_sti, syntetisk_opplastet.datasett_id
    _sjekk_godkjent(syntetisk_opplastet)
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        per_produkt = dict(
            forbindelse.execute(
                "SELECT produkt_id, COUNT(*) FROM prognose WHERE datasett_id = ?"
                " GROUP BY produkt_id",
                (datasett_id,),
            ).fetchall()
        )
        typer = set(
            forbindelse.execute(
                "SELECT typeof(p10), typeof(p50), typeof(p90) FROM prognose"
            ).fetchall()
        )
    assert per_produkt == {p: 6 for p in ALLE_SYNTETISKE if p != "P-121"}
    assert typer == {("integer", "integer", "integer")}


# --- Under 12 måneder (`ingen`) -------------------------------------------------------


async def test_ingen_har_tom_prognose_og_null_i_databasen(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    innhold = _csv({"KORT": _maaneder("2025-12", 11), "LANG": _maaneder("2024-11", 24)})
    datasett_id = await _last_opp_id(klient, innhold, "ingen.csv")

    kort = await _detalj(klient, datasett_id, "KORT")
    assert kort["historikklengde"] == 11
    assert kort["historikknivaa"] == "ingen"
    assert kort["prognosemodell"] is None
    assert kort["prognose"] == []
    assert kort["scenariototal"] is None

    lang = await _detalj(klient, datasett_id, "LANG")
    assert lang["prognosemodell"] == "ets"
    _sjekk_prognose(lang)

    with closing(sqlite3.connect(db_sti)) as forbindelse:
        scenario = forbindelse.execute(
            "SELECT scenario_p10, scenario_p50, scenario_p90 FROM produkt"
            " WHERE datasett_id = ? AND produkt_id = 'KORT'",
            (datasett_id,),
        ).fetchone()
        prognoserader = forbindelse.execute(
            "SELECT COUNT(*) FROM prognose WHERE datasett_id = ? AND produkt_id = 'KORT'",
            (datasett_id,),
        ).fetchone()[0]
    assert scenario == (None, None, None)
    assert prognoserader == 0


# --- Kjøringsfeil ---------------------------------------------------------------------


@pytest.mark.ekte_kjoering
async def test_kjoringfeil_i_prognosen_gir_500_og_ingen_rader(
    klient: httpx.AsyncClient, db_sti: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def kaster(*args: object, **kwargs: object) -> object:
        raise KjoringFeil("test")

    monkeypatch.setattr(pipeline, "lag_prognose", kaster)
    svar = await _last_opp(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    assert svar.status_code == 500
    assert svar.json() == KJORING
    assert _antall_rader(db_sti) == INGEN_RADER


class _Spionfeil(RuntimeError):
    pass


@pytest.mark.ekte_kjoering
async def test_unntak_fra_statsforecast_gir_kjoring_med_stakk(
    klient: httpx.AsyncClient,
    db_sti: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    unntak = _Spionfeil("spionen i StatsForecast.forecast kastet")

    def kaster(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise unntak

    monkeypatch.setattr(StatsForecast, "forecast", kaster)
    svar = await _last_opp(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    assert svar.status_code == 500
    assert svar.json() == KJORING
    assert _antall_rader(db_sti) == INGEN_RADER

    [post] = [r for r in caplog.records if r.name == "prognos.db.innlasting"]
    assert post.levelno == logging.ERROR
    assert post.exc_info is not None
    assert isinstance(post.exc_info[1], KjoringFeil)
    assert post.exc_info[1].__cause__ is unntak
    assert "_Spionfeil: spionen i StatsForecast.forecast kastet" in caplog.text
    assert "The above exception was the direct cause of the following exception" in caplog.text


# --- Omstart (F11) og skilletegn (F13) --------------------------------------------------


async def test_f11_prognose_og_scenariototal_er_like_etter_omstart(db_sti: Path) -> None:
    produkter = {"P-101": "ets", "P-122": "sesongnaiv", "P-121": None}
    async with _klient(db_sti) as klient:
        datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
        foer = {p: await _detalj(klient, datasett_id, p) for p in produkter}

    async with _klient(db_sti) as klient:
        etter = {p: await _detalj(klient, datasett_id, p) for p in produkter}

    for produkt_id, modell in produkter.items():
        assert etter[produkt_id]["prognosemodell"] == modell
        for felt in ("prognose", "scenariototal"):
            assert etter[produkt_id][felt] == foer[produkt_id][felt], (produkt_id, felt)
        if modell is None:
            assert etter[produkt_id]["prognose"] == []
            assert etter[produkt_id]["scenariototal"] is None
        else:
            _sjekk_prognose(etter[produkt_id])
    assert len(etter["P-101"]["prognose"]) == 6


@pytest.mark.ekte_kjoering
async def test_f13_komma_og_semikolon_gir_samme_prognose(klient: httpx.AsyncClient) -> None:
    komma = SYNTETISK.read_bytes()
    semikolon = komma.replace(b",", b";")
    assert semikolon != komma
    a = await _last_opp_id(klient, komma, "komma.csv")
    b = await _last_opp_id(klient, semikolon, "semikolon.csv")
    for produkt_id in ALLE_SYNTETISKE:
        detalj_a = await _detalj(klient, a, produkt_id)
        detalj_b = await _detalj(klient, b, produkt_id)
        assert detalj_a["prognose"] == detalj_b["prognose"], produkt_id
        assert detalj_a["scenariototal"] == detalj_b["scenariototal"], produkt_id
    assert len((await _detalj(klient, a, "P-101"))["prognose"]) == 6


@pytest.mark.ekte_kjoering
async def test_feil_ved_skriving_av_prognosen_ruller_tilbake_alt(
    klient: httpx.AsyncClient,
    db_sti: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # To like måneder bryter nøkkelen i `prognose`, så skrivingen feiler etter `datasett`,
    # `salg` og `produkt`. Ingenting skal bli igjen (AD-2, samme transaksjon).
    ekte = pipeline.kjoer

    def dobbel_maaned(innhold: bytes, filnavn: str) -> object:
        resultat = ekte(innhold, filnavn)
        assert isinstance(resultat, Kjoreresultat)
        prognoser = dict(resultat.prognoser)
        prognoser["P-101"] = prognoser["P-101"] + prognoser["P-101"][-1:]
        return dataclasses.replace(resultat, prognoser=prognoser)

    monkeypatch.setattr(pipeline, "kjoer", dobbel_maaned)
    svar = await _last_opp(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    assert svar.status_code == 500
    assert svar.json() == UVENTET
    assert _antall_rader(db_sti) == INGEN_RADER

    [post] = [r for r in caplog.records if r.name == "prognos.db.innlasting"]
    assert post.levelno == logging.ERROR
    assert post.exc_info is not None
    assert isinstance(post.exc_info[1], IntegrityError)
