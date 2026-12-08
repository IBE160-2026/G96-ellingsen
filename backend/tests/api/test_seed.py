"""Story 3.7: syntetisk datasett ved første oppstart (FR-25, AD-10, AD-13).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen).
Seedfeil testes i samme prosess. Tellingene leses med `sqlite3`.
"""

import asyncio
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

import prognos.oppstart
from prognos.domene import pipeline
from prognos.domene.typer import Kjoreresultat, Valideringsrapport
from prognos.main import lag_app
from prognos.oppstart import GammeltSkjemaFeil, SeedFeil

ENKEL = "produkt_id,maaned,antall\nA,2025-01,3\n".encode("utf-8")
VENTETID_S = 10


@asynccontextmanager
async def _klient(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


async def _start(app: FastAPI) -> None:
    async with app.router.lifespan_context(app):
        pass


def _datasett_ider(db_sti: Path) -> list[int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return [r[0] for r in forbindelse.execute("SELECT id FROM datasett ORDER BY id")]


def _antall_rader(db_sti: Path) -> dict[str, int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("datasett", "salg", "produkt", "prognose")
        }


# --- Første og andre oppstart -----------------------------------------------------


async def test_ac_foerste_oppstart_gir_ett_syntetisk_datasett(db_sti: Path) -> None:
    async with _klient(lag_app(db_sti)) as klient:
        liste = (await klient.get("/api/datasets")).json()
        assert len(liste) == 1
        assert liste[0]["filnavn"] == "syntetisk.csv"
        detalj = (await klient.get(f"/api/datasets/{liste[0]['id']}")).json()

    # Fasiten for syntetisk.csv fra test_opplasting.py.
    assert detalj["rapport"] == {
        "status": "godkjent",
        "feil": [],
        "advarsler": [],
        "antall_produkter": 24,
        "per_nivaa": {"ingen": 1, "sesongnaiv": 2, "ets": 21},
        "antall_kort_historikk": 3,
    }
    assert _antall_rader(db_sti) == {"datasett": 1, "salg": 789, "produkt": 24, "prognose": 23 * 6}


async def test_andre_oppstart_mot_samme_fil_gir_fortsatt_ett_datasett(db_sti: Path) -> None:
    await _start(lag_app(db_sti))
    assert _datasett_ider(db_sti) == [1]
    async with _klient(lag_app(db_sti)) as klient:
        liste = (await klient.get("/api/datasets")).json()
    assert [d["id"] for d in liste] == [1]
    assert _datasett_ider(db_sti) == [1]


async def test_ny_oppstart_med_data_fra_foer_seeder_ikke(db_sti: Path) -> None:
    async with _klient(lag_app(db_sti, seed_sti=None)) as klient:
        svar = await klient.post("/api/datasets", files={"fil": ("egen.csv", ENKEL, "text/csv")})
        assert svar.status_code == 201
    foer = (_antall_rader(db_sti), _datasett_ider(db_sti))
    assert foer == ({"datasett": 1, "salg": 1, "produkt": 1, "prognose": 0}, [1])

    await _start(lag_app(db_sti))

    assert (_antall_rader(db_sti), _datasett_ider(db_sti)) == foer


# --- Seedfeil ---------------------------------------------------------------------


async def test_ac_manglende_seedfil_stopper_oppstarten(db_sti: Path, tmp_path: Path) -> None:
    with pytest.raises(SeedFeil) as feil:
        await _start(lag_app(db_sti, seed_sti=tmp_path / "finnes_ikke.csv"))
    assert str(feil.value) == (
        "Fant ikke det syntetiske datasettet (testdata/syntetisk.csv). "
        "Hent fila fra Git på nytt, og start backend igjen."
    )
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


async def test_seedsti_som_er_en_mappe_stopper_oppstarten(
    db_sti: Path, tmp_path: Path
) -> None:
    with pytest.raises(SeedFeil) as feil:
        await _start(lag_app(db_sti, seed_sti=tmp_path))
    assert str(feil.value) == (
        "Fant ikke det syntetiske datasettet (testdata/syntetisk.csv). "
        "Hent fila fra Git på nytt, og start backend igjen."
    )
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


async def test_avvist_seedfil_stopper_oppstarten(db_sti: Path, tmp_path: Path) -> None:
    seed = tmp_path / "feil.csv"
    seed.write_bytes("produkt_id,maaned,antall\nP-1,2025-13,3\nP-2,2025-01,x\n".encode("utf-8"))
    with pytest.raises(SeedFeil) as feil:
        await _start(lag_app(db_sti, seed_sti=seed))
    assert str(feil.value) == (
        "Det syntetiske datasettet kunne ikke lastes inn: "
        "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12"
    )
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


@pytest.mark.ekte_kjoering
async def test_feilet_seeding_stopper_oppstarten(
    db_sti: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def kaster(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        raise RuntimeError("test")

    monkeypatch.setattr(pipeline, "kjoer", kaster)
    with pytest.raises(SeedFeil) as feil:
        await _start(lag_app(db_sti))
    assert str(feil.value) == (
        "Det syntetiske datasettet kunne ikke lastes inn: "
        "Det oppstod en uventet feil i PROGNOS. Feilen er logget."
    )
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


# --- Rekkefølgen: versjonsvakten før seedingen ----------------------------------------


async def test_gammelt_skjema_kjoerer_ikke_seedingen(
    db_sti: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    kall: list[object] = []

    async def spion(*args: object) -> None:
        kall.append(args)

    monkeypatch.setattr(prognos.oppstart, "seed_if_empty", spion)
    db_sti.parent.mkdir(parents=True)
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        forbindelse.execute("CREATE TABLE skjemaversjon (versjon INTEGER PRIMARY KEY)")
        forbindelse.execute("INSERT INTO skjemaversjon (versjon) VALUES (1)")
        forbindelse.commit()

    with pytest.raises(GammeltSkjemaFeil):
        await _start(lag_app(db_sti))
    assert kall == []

    # Kontroll: spionen kalles ved en vanlig oppstart, så testen kan slå ut.
    await _start(lag_app(db_sti.with_name("ny.db")))
    assert len(kall) == 1


# --- Låsen (AD-10) ----------------------------------------------------------------


class MerketLaas(asyncio.Lock):
    """Lås som merker når noen venter på den."""

    def __init__(self) -> None:
        super().__init__()
        self.noen_venter = asyncio.Event()

    async def acquire(self) -> bool:
        if self.locked():
            self.noen_venter.set()
        return await super().acquire()


@pytest.mark.ekte_kjoering
async def test_seedingen_venter_paa_laasen(db_sti: Path) -> None:
    app = lag_app(db_sti)
    laas = MerketLaas()
    app.state.innlastingslaas = laas
    await laas.acquire()

    klar = asyncio.Event()
    stopp = asyncio.Event()

    async def kjoer() -> None:
        async with app.router.lifespan_context(app):
            klar.set()
            await stopp.wait()

    oppgave = asyncio.create_task(kjoer())
    try:
        async with asyncio.timeout(VENTETID_S):
            await laas.noen_venter.wait()
        await asyncio.sleep(0.1)
        assert not oppgave.done()
        assert not klar.is_set()
        assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}

        laas.release()
        async with asyncio.timeout(VENTETID_S):
            await klar.wait()
        assert _datasett_ider(db_sti) == [1]
        assert not laas.locked()
    finally:
        stopp.set()
        await oppgave
