"""Felles fixtures. Testene bruker alltid en midlertidig databasefil (AD-14).

Story 5.5: flagget `--treg` og markørene `treg` og `ekte_kjoering`, og én felles
opplasting av `syntetisk.csv` per testøkt for testene som bare leser.
"""

import asyncio
import copy
import shutil
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import pytest

import prognos.konstanter
from prognos.main import lag_app

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--treg",
        action="store_true",
        default=False,
        help="Kjør også testene som er merket `treg` (NFR-7, svartid).",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "treg: treg test, kjøres bare med `--treg` (uv run pytest --treg -m treg)"
    )
    config.addinivalue_line(
        "markers",
        "ekte_kjoering: testen trenger den ekte `pipeline.kjoer`, uten gjenbruk av resultatet",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--treg"):
        return
    hopp_over = pytest.mark.skip(reason="treg test, kjøres med `uv run pytest --treg -m treg`")
    for item in items:
        if "treg" in item.keywords:
            item.add_marker(hopp_over)


@pytest.fixture
def db_sti(tmp_path: Path) -> Path:
    return tmp_path / "data" / "prognos.db"


@pytest.fixture
async def klient(db_sti: Path) -> AsyncIterator[httpx.AsyncClient]:
    app = lag_app(db_sti, seed_sti=None)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


# --- Felles opplasting av det syntetiske datasettet (Story 5.5) ------------------------


@dataclass(frozen=True)
class SyntetiskFil:
    """Databasefila etter én opplasting av `syntetisk.csv` og POST-svaret."""

    db_sti: Path
    datasett_id: int
    status_code: int
    svar: dict[str, Any]


@dataclass(frozen=True)
class SyntetiskOpplastet:
    """En klient mot en egen kopi av databasefila med det syntetiske datasettet."""

    klient: httpx.AsyncClient
    db_sti: Path
    datasett_id: int
    status_code: int
    svar: dict[str, Any]


@pytest.fixture(scope="session")
def syntetisk_fil(tmp_path_factory: pytest.TempPathFactory) -> SyntetiskFil:
    """Én opplasting av `syntetisk.csv` gjennom API-et per testøkt.

    Synkron med `asyncio.run`, så den kjøres utenfor pytest-asyncios løkke.
    """
    db_sti = tmp_path_factory.mktemp("syntetisk") / "prognos.db"

    async def last_opp() -> httpx.Response:
        app = lag_app(db_sti, seed_sti=None)
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
                return await k.post(
                    "/api/datasets",
                    files={"fil": ("syntetisk.csv", SYNTETISK.read_bytes(), "text/csv")},
                )

    svar = asyncio.run(last_opp())
    assert svar.status_code == 201, svar.text
    datasett_id = svar.json()["datasett_id"]
    assert isinstance(datasett_id, int)
    return SyntetiskFil(db_sti, datasett_id, svar.status_code, svar.json())


@pytest.fixture
async def syntetisk_opplastet(
    syntetisk_fil: SyntetiskFil, tmp_path: Path
) -> AsyncIterator[SyntetiskOpplastet]:
    """Egen kopi av databasefila per test og en ny app mot kopien."""
    kopi = tmp_path / "data" / "prognos.db"
    kopi.parent.mkdir(parents=True)
    shutil.copyfile(syntetisk_fil.db_sti, kopi)
    app = lag_app(kopi, seed_sti=None)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield SyntetiskOpplastet(
                klient=k,
                db_sti=kopi,
                datasett_id=syntetisk_fil.datasett_id,
                status_code=syntetisk_fil.status_code,
                svar=copy.deepcopy(syntetisk_fil.svar),
            )
