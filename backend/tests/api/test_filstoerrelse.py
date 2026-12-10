"""Story 3.5: grensen for filstørrelse på `POST /api/datasets` (beslutningsloggen 2026-12-03).

Grensen og meldingen står ordrett her og importeres aldri fra koden (R2, tegnsettregelen).
"""

import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from starlette.datastructures import UploadFile

import prognos.konstanter
from prognos.domene import pipeline
from prognos.domene.typer import Kjoreresultat, Valideringsrapport
from prognos.main import lag_app

GRENSE = 10 * 1024 * 1024  # 10 485 760 byte, uavhengig av koden

FOR_STOR = {
    "rapport": {
        "status": "avvist",
        "feil": [
            {
                "kode": "fil_for_stor",
                "melding": "Filen er større enn 10 MB. Fjern kolonner eller rader du ikke"
                " trenger, og prøv igjen.",
                "rader": [],
            }
        ],
        "advarsler": [],
        "antall_produkter": 0,
        "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
        "antall_kort_historikk": 0,
    }
}


def _csv_paa(antall_byte: int) -> bytes:
    """Gyldig CSV på nøyaktig `antall_byte` byte. Kolonnen `fyll` ignoreres av leseren.

    Fyllet deles på 120 produkter, så hvert felt holder seg under grensen i `csv`-modulen.
    """
    overskrift = b"produkt_id,maaned,antall,fyll\n"
    produkter = 120
    rader = [f"P-{i:03d},2025-01,{i},".encode() for i in range(produkter)]
    fast = len(overskrift) + sum(len(r) + 1 for r in rader)  # +1 for linjeskift
    fyll, rest = divmod(antall_byte - fast, produkter)
    innhold = overskrift + b"".join(
        r + b"x" * (fyll + (1 if i < rest else 0)) + b"\n" for i, r in enumerate(rader)
    )
    assert len(innhold) == antall_byte
    return innhold


@asynccontextmanager
async def _klient(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


async def _last_opp(klient: httpx.AsyncClient, innhold: bytes) -> httpx.Response:
    return await klient.post("/api/datasets", files={"fil": ("stor.csv", innhold, "text/csv")})


def _antall_rader(db_sti: Path) -> dict[str, int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("datasett", "salg", "produkt", "prognose")
        }


@pytest.fixture
def pipelinekall(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    ekte = pipeline.kjoer
    kall: list[str] = []

    def tellende(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        kall.append(filnavn)
        return ekte(innhold, filnavn)

    monkeypatch.setattr(pipeline, "kjoer", tellende)
    return kall


@pytest.fixture
def lest(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Antall byte hvert kall til `UploadFile.read` ga tilbake."""
    ekte = UploadFile.read
    lengder: list[int] = []

    async def maalende(self: UploadFile, size: int = -1) -> bytes:
        data = await ekte(self, size)
        lengder.append(len(data))
        return data

    monkeypatch.setattr(UploadFile, "read", maalende)
    return lengder


def test_konstanten_er_10_mb() -> None:
    assert prognos.konstanter.MAKS_FILSTOERRELSE == GRENSE == 10485760


@pytest.mark.ekte_kjoering
async def test_noeyaktig_grensen_godtas(
    db_sti: Path, pipelinekall: list[str], lest: list[int]
) -> None:
    async with _klient(lag_app(db_sti, seed_sti=None)) as klient:
        svar = await _last_opp(klient, _csv_paa(GRENSE))
    assert svar.status_code == 201
    assert svar.json()["rapport"]["status"] == "godkjent"
    assert svar.json()["rapport"]["antall_produkter"] == 120
    assert pipelinekall == ["stor.csv"]
    assert lest == [GRENSE]
    assert _antall_rader(db_sti) == {"datasett": 1, "salg": 120, "produkt": 120, "prognose": 0}


@pytest.mark.ekte_kjoering
async def test_ac_grensen_pluss_1_gir_413_uten_pipelinen(
    db_sti: Path, pipelinekall: list[str], lest: list[int]
) -> None:
    async with _klient(lag_app(db_sti, seed_sti=None)) as klient:
        svar = await _last_opp(klient, _csv_paa(GRENSE + 1))
    assert svar.status_code == 413
    assert svar.json() == FOR_STOR
    assert pipelinekall == []
    assert lest == [GRENSE + 1]
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


@pytest.mark.ekte_kjoering
async def test_ac_ruten_leser_hoeyst_grensen_pluss_1(
    db_sti: Path, pipelinekall: list[str], lest: list[int]
) -> None:
    async with _klient(lag_app(db_sti, seed_sti=None)) as klient:
        svar = await _last_opp(klient, _csv_paa(2 * GRENSE))
    assert svar.status_code == 413
    assert svar.json() == FOR_STOR
    assert pipelinekall == []
    assert lest == [GRENSE + 1]


@pytest.mark.ekte_kjoering
async def test_for_stor_fil_mens_laasen_er_tatt_gir_413(
    db_sti: Path, pipelinekall: list[str]
) -> None:
    app = lag_app(db_sti, seed_sti=None)
    async with _klient(app) as klient:
        await app.state.innlastingslaas.acquire()
        try:
            svar = await _last_opp(klient, _csv_paa(GRENSE + 1))
        finally:
            app.state.innlastingslaas.release()
    assert svar.status_code == 413
    assert svar.json() == FOR_STOR
    assert pipelinekall == []
