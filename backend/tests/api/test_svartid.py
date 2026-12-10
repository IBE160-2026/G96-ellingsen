"""Story 5.5: svartid for et datasett på Karis størrelse (NFR-7).

200 produkter × 36 måneder lages med generatoren i en midlertidig mappe og sjekkes
aldri inn. Fila lastes opp to ganger etter hverandre gjennom `POST /api/datasets`,
siden låsen ikke tillater samtidige opplastinger (AD-10). Første kjøring er
oppvarming og måles uten grense. Andre kjøring skal gi `201` innen 60 s.

Testen er merket `treg` og kjøres med `uv run pytest --treg -m treg -s`.
Den ekte kjøringen brukes, uten gjenbruk av resultatet.
"""

import asyncio
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROT = Path(__file__).resolve().parents[3]
GENERATOR = ROT / "testdata" / "generator.py"
ANTALL_PRODUKTER = 200
ANTALL_MAANEDER = 36
GRENSE_S = 60.0

pytestmark = [pytest.mark.treg, pytest.mark.ekte_kjoering]


async def _last_opp(klient: httpx.AsyncClient, innhold: bytes) -> tuple[httpx.Response, float]:
    start = time.perf_counter()
    svar = await klient.post(
        "/api/datasets", files={"fil": ("stort.csv", innhold, "text/csv")}, timeout=None
    )
    return svar, time.perf_counter() - start


async def test_nfr7_200_produkter_36_maaneder_innen_60_s(
    klient: httpx.AsyncClient, tmp_path: Path
) -> None:
    fil = tmp_path / "stort.csv"
    await asyncio.to_thread(
        subprocess.run,
        [
            sys.executable,
            str(GENERATOR),
            "--produkter",
            str(ANTALL_PRODUKTER),
            "--maaneder",
            str(ANTALL_MAANEDER),
            "--ut",
            str(fil),
        ],
        check=True,
        cwd=ROT,
    )
    innhold = fil.read_bytes()

    kald, kald_s = await _last_opp(klient, innhold)
    # Bare ASCII i utskriften, så den leses likt i konsollen, i en pipe og i en fil.
    print(f"\nNFR-7: oppvarming, kald opplasting: {kald_s:.1f} s, status {kald.status_code}")
    assert kald.status_code == 201, kald.text
    varm, varm_s = await _last_opp(klient, innhold)
    print(f"NFR-7: andre opplasting, varm: {varm_s:.1f} s, status {varm.status_code}")

    assert varm.status_code == 201, varm.text
    kropp = varm.json()
    assert kropp["rapport"]["status"] == "godkjent"
    assert kropp["rapport"]["antall_produkter"] == ANTALL_PRODUKTER
    detalj = await klient.get(f"/api/datasets/{kropp['datasett_id']}/products/P-101")
    assert detalj.status_code == 200, detalj.text
    assert detalj.json()["prognose"]
    assert detalj.json()["backtest"]["ets"] is not None
    assert varm_s < GRENSE_S, f"andre opplasting tok {varm_s:.1f} s (grense {GRENSE_S} s)"
