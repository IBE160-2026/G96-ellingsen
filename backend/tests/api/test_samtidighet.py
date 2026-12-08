"""Story 3.5: én opplasting om gangen og serverfrist (AD-2, AD-10).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen).
Pipelinen byttes ut med en som venter på en `threading.Event`, så testen styrer
når tråden blir ferdig.
"""

import asyncio
import gc
import logging
import sqlite3
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager, closing
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

import prognos.konstanter
from prognos.domene import pipeline
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import Kjoreresultat, Valideringsrapport
from prognos.main import lag_app

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
VENTETID_S = 10
# Story 5.5: låsen og serverfristen testes mot den ekte kjøringen, uten gjenbruk.
pytestmark = pytest.mark.ekte_kjoering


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


OPPTATT = _feilet(
    "opptatt", "En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen."
)
TIDSAVBRUDD = _feilet(
    "tidsavbrudd", "Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret."
)


class Ventende:
    """Pipeline som venter på `slipp` og så kjører den ekte, eller kaster `unntak`."""

    def __init__(self, ekte: Callable[[bytes, str], Kjoreresultat | Valideringsrapport]) -> None:
        self.ekte = ekte
        self.startet = threading.Event()
        self.slipp = threading.Event()
        self.ferdig = threading.Event()
        self.unntak: BaseException | None = None
        self.kall = 0

    def __call__(self, innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        self.kall += 1
        self.startet.set()
        try:
            assert self.slipp.wait(VENTETID_S), "testen slapp aldri pipelinen"
            if self.unntak is not None:
                raise self.unntak
            return self.ekte(innhold, filnavn)
        finally:
            self.ferdig.set()


@pytest.fixture
def ventende(monkeypatch: pytest.MonkeyPatch) -> Iterator[Ventende]:
    v = Ventende(pipeline.kjoer)
    monkeypatch.setattr(pipeline, "kjoer", v)
    yield v
    v.slipp.set()  # Ingen tråd blir hengende etter testen.


@asynccontextmanager
async def _klient(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


async def _last_opp(klient: httpx.AsyncClient, innhold: bytes | None = None) -> httpx.Response:
    fil = SYNTETISK.read_bytes() if innhold is None else innhold
    return await klient.post("/api/datasets", files={"fil": ("syntetisk.csv", fil, "text/csv")})


async def _vent_paa(hendelse: threading.Event) -> None:
    assert await asyncio.to_thread(hendelse.wait, VENTETID_S)


async def _vent_til_ledig(app: FastAPI) -> None:
    async with asyncio.timeout(VENTETID_S):
        while app.state.innlastingslaas.locked():
            await asyncio.sleep(0.01)


def _antall_datasett(db_sti: Path) -> int:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return forbindelse.execute("SELECT COUNT(*) FROM datasett").fetchone()[0]


def _antall_rader(db_sti: Path) -> dict[str, int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("datasett", "salg", "produkt", "prognose")
        }


def test_konstantene() -> None:
    assert prognos.konstanter.SERVERFRIST_S == 110


# --- Samtidige opplastinger ---------------------------------------------------------


async def test_ac_opptatt_svarer_straks_uten_aa_kalle_pipelinen(
    db_sti: Path, ventende: Ventende
) -> None:
    app = lag_app(db_sti, seed_sti=None)
    async with _klient(app) as klient:
        a = asyncio.create_task(_last_opp(klient))
        await _vent_paa(ventende.startet)

        async with asyncio.timeout(2):
            b = await _last_opp(klient)
        assert b.status_code == 409
        assert b.json() == OPPTATT
        assert ventende.kall == 1
        assert not a.done()

        ventende.slipp.set()
        svar_a = await a
    assert svar_a.status_code == 201
    assert ventende.kall == 1
    assert _antall_datasett(db_sti) == 1


async def test_lesing_og_helse_venter_ikke_paa_laasen(db_sti: Path, ventende: Ventende) -> None:
    app = lag_app(db_sti, seed_sti=None)

    @app.get("/api/test-lesing")
    async def test_lesing() -> dict[str, str]:
        return {"lest": "ja"}

    async with _klient(app) as klient:
        a = asyncio.create_task(_last_opp(klient))
        await _vent_paa(ventende.startet)
        assert app.state.innlastingslaas.locked()

        async with asyncio.timeout(2):
            helse = await klient.get("/api/health")
            openapi = await klient.get("/openapi.json")
            lesing = await klient.get("/api/test-lesing")
        assert helse.status_code == 200
        assert openapi.status_code == 200
        assert lesing.status_code == 200
        assert lesing.json() == {"lest": "ja"}
        assert not a.done()

        ventende.slipp.set()
        assert (await a).status_code == 201


# --- Tidsavbrudd ------------------------------------------------------------------


async def test_tidsavbrudd_gir_500_og_holder_laasen_til_traaden_er_ferdig(
    db_sti: Path, ventende: Ventende
) -> None:
    app = lag_app(db_sti, serverfrist_s=0.2, seed_sti=None)
    async with _klient(app) as klient:
        svar = await _last_opp(klient)
        assert svar.status_code == 500
        assert svar.json() == TIDSAVBRUDD
        assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}

        # Tråden kjører fortsatt, så låsen er tatt.
        assert not ventende.ferdig.is_set()
        opptatt = await _last_opp(klient)
        assert opptatt.status_code == 409
        assert opptatt.json() == OPPTATT
        assert ventende.kall == 1

        ventende.slipp.set()
        await _vent_paa(ventende.ferdig)
        await _vent_til_ledig(app)
        # Det forkastede resultatet ble aldri skrevet.
        assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}

        # Story 4.3: den ekte pipelinen med prognose bruker mer enn 0,2 s.
        app.state.serverfrist_s = prognos.konstanter.SERVERFRIST_S
        neste = await _last_opp(klient)
    assert neste.status_code == 201
    assert _antall_datasett(db_sti) == 1


async def test_ac_unntak_etter_tidsavbrudd_logges_med_stakk(
    db_sti: Path, ventende: Ventende, caplog: pytest.LogCaptureFixture
) -> None:
    ventende.unntak = RuntimeError("sent unntak")
    app = lag_app(db_sti, serverfrist_s=0.2, seed_sti=None)
    async with _klient(app) as klient:
        svar = await _last_opp(klient)
        assert svar.status_code == 500
        assert svar.json() == TIDSAVBRUDD

        ventende.slipp.set()
        await _vent_paa(ventende.ferdig)
        await _vent_til_ledig(app)
        gc.collect()
        await asyncio.sleep(0)

    poster = [
        r
        for r in caplog.records
        if r.levelno == logging.ERROR
        and r.exc_info is not None
        and isinstance(r.exc_info[1], RuntimeError)
    ]
    assert len(poster) == 1
    assert poster[0].name == "prognos.db.innlasting"
    assert "sent unntak" in caplog.text
    assert "Traceback (most recent call last):" in caplog.text
    assert "never retrieved" not in caplog.text


# --- Låsen slippes etter alle utfall -------------------------------------------------


async def _neste_gir_201(app: FastAPI, klient: httpx.AsyncClient, db_sti: Path) -> None:
    assert not app.state.innlastingslaas.locked()
    foer = _antall_datasett(db_sti)
    neste = await _last_opp(klient)
    assert neste.status_code == 201
    assert _antall_datasett(db_sti) == foer + 1


async def test_laasen_slippes_etter_godkjent(db_sti: Path) -> None:
    app = lag_app(db_sti, seed_sti=None)
    async with _klient(app) as klient:
        assert (await _last_opp(klient)).status_code == 201
        await _neste_gir_201(app, klient, db_sti)


async def test_laasen_slippes_etter_avvist(db_sti: Path) -> None:
    app = lag_app(db_sti, seed_sti=None)
    async with _klient(app) as klient:
        svar = await _last_opp(klient, "produkt_id,maaned,antall\nP-1,2025-13,3\n".encode())
        assert svar.status_code == 422
        await _neste_gir_201(app, klient, db_sti)


@pytest.mark.parametrize(
    ("unntak", "kode"), [(KjoringFeil("test"), "kjoring"), (RuntimeError("test"), "uventet")]
)
async def test_laasen_slippes_etter_feilet(
    db_sti: Path, monkeypatch: pytest.MonkeyPatch, unntak: Exception, kode: str
) -> None:
    ekte = pipeline.kjoer

    def kaster(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        raise unntak

    app = lag_app(db_sti, seed_sti=None)
    async with _klient(app) as klient:
        monkeypatch.setattr(pipeline, "kjoer", kaster)
        svar = await _last_opp(klient)
        assert svar.status_code == 500
        assert svar.json()["rapport"]["feil"][0]["kode"] == kode
        monkeypatch.setattr(pipeline, "kjoer", ekte)
        await _neste_gir_201(app, klient, db_sti)


async def test_laasen_slippes_etter_tidsavbrudd(db_sti: Path, ventende: Ventende) -> None:
    app = lag_app(db_sti, serverfrist_s=0.2, seed_sti=None)
    async with _klient(app) as klient:
        svar = await _last_opp(klient)
        assert svar.status_code == 500
        assert svar.json() == TIDSAVBRUDD
        ventende.slipp.set()
        await _vent_paa(ventende.ferdig)
        await _vent_til_ledig(app)
        # Story 4.3: den ekte pipelinen med prognose bruker mer enn 0,2 s.
        app.state.serverfrist_s = prognos.konstanter.SERVERFRIST_S
        await _neste_gir_201(app, klient, db_sti)


async def test_laasen_holdes_og_slippes_etter_avbrutt_rute(
    db_sti: Path, ventende: Ventende
) -> None:
    app = lag_app(db_sti, seed_sti=None)
    async with _klient(app) as klient:
        a = asyncio.create_task(_last_opp(klient))
        await _vent_paa(ventende.startet)
        a.cancel()
        with pytest.raises(asyncio.CancelledError):
            await a

        # Tråden kjører fortsatt, så låsen er tatt.
        assert not ventende.ferdig.is_set()
        opptatt = await _last_opp(klient)
        assert opptatt.status_code == 409
        assert opptatt.json() == OPPTATT

        ventende.slipp.set()
        await _vent_paa(ventende.ferdig)
        await _vent_til_ledig(app)
        assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}
        await _neste_gir_201(app, klient, db_sti)
