"""Story 3.4: norske feilsvar overalt (AD-9, NFR-4).

`POST /api/datasets` gir alltid `{rapport}`. Andre ruter gir `{detail}` på norsk.
Meldingene står ordrett her og importeres aldri fra koden.
"""

import logging
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

import prognos.api.datasett
from prognos.db.innlasting import Innlasting
from prognos.main import lag_app

UGYLDIG = {
    "rapport": {
        "status": "feilet",
        "feil": [
            {
                "kode": "ugyldig_forespoersel",
                "melding": "Forespørselen må inneholde en CSV-fil i feltet «fil».",
                "rader": [],
            }
        ],
        "advarsler": [],
        "antall_produkter": 0,
        "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
        "antall_kort_historikk": 0,
    }
}

UVENTET = {
    "rapport": {
        "status": "feilet",
        "feil": [
            {
                "kode": "uventet",
                "melding": "Det oppstod en uventet feil i PROGNOS. Feilen er logget.",
                "rader": [],
            }
        ],
        "advarsler": [],
        "antall_produkter": 0,
        "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
        "antall_kort_historikk": 0,
    }
}


def _app_med_testruter(db_sti: Path) -> FastAPI:
    app = lag_app(db_sti, seed_sti=None)

    @app.get("/api/test-tall/{tall}")
    async def test_tall(tall: int) -> dict[str, int]:
        return {"tall": tall}

    @app.get("/api/test-krasj")
    async def test_krasj() -> None:
        raise RuntimeError("krasj i GET")

    return app


@pytest.fixture
async def testklient(db_sti: Path) -> AsyncIterator[httpx.AsyncClient]:
    # Starlette sender uventede unntak videre etter håndtereren (til uvicorn, som
    # logger dem). Klienten skal se svaret, ikke unntaket.
    app = _app_med_testruter(db_sti)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


async def test_post_uten_fil_gir_rapport(testklient: httpx.AsyncClient) -> None:
    svar = await testklient.post("/api/datasets", data={"annet": "x"})
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG


async def test_post_som_ikke_er_multipart_gir_rapport(testklient: httpx.AsyncClient) -> None:
    svar = await testklient.post(
        "/api/datasets", content=b"produkt_id,maaned,antall\n", headers={"content-type": "text/csv"}
    )
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG


def _feilpost(caplog: pytest.LogCaptureFixture) -> logging.LogRecord:
    [post] = [r for r in caplog.records if r.name == "prognos.api.feil"]
    assert post.levelno == logging.ERROR
    assert post.exc_info is not None and isinstance(post.exc_info[1], RuntimeError)
    return post


async def test_uventet_unntak_i_post_ruten_gir_rapport(
    testklient: httpx.AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    async def kaster(*args: object) -> Innlasting:
        raise RuntimeError("krasj utenfor innlastingen")

    monkeypatch.setattr(prognos.api.datasett, "last_inn_datasett", kaster)
    svar = await testklient.post(
        "/api/datasets", files={"fil": ("a.csv", b"produkt_id,maaned,antall\n", "text/csv")}
    )
    assert svar.status_code == 500
    assert svar.json() == UVENTET
    assert str(_feilpost(caplog).exc_info[1]) == "krasj utenfor innlastingen"


async def test_valideringsfeil_paa_get_gir_norsk_detail(testklient: httpx.AsyncClient) -> None:
    svar = await testklient.get("/api/test-tall/abc")
    assert svar.status_code == 422
    assert svar.json() == {"detail": "Forespørselen har ugyldige verdier."}


async def test_uventet_unntak_paa_get_gir_norsk_detail(
    testklient: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    svar = await testklient.get("/api/test-krasj")
    assert svar.status_code == 500
    assert svar.json() == {"detail": "Det oppstod en intern feil."}
    assert str(_feilpost(caplog).exc_info[1]) == "krasj i GET"


async def test_delete_paa_opplastingsstien_gir_fortsatt_norsk_405(
    testklient: httpx.AsyncClient,
) -> None:
    # Story 3.6 la til GET på stien, så DELETE brukes for å få 405.
    svar = await testklient.delete("/api/datasets")
    assert svar.status_code == 405
    assert svar.json() == {"detail": "Metoden er ikke tillatt for denne ressursen."}
