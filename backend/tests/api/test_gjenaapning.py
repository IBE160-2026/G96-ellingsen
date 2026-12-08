"""Story 3.6: gjenåpning etter omstart (F11, F13, FR-6, NFR-3).

Appen lages på nytt med `lag_app` mot samme databasefil. En spion i stedet for
`pipeline.kjoer` viser at lesingen aldri kjører pipelinen. Story 5.4: svarene
omfatter backtesten, dommeren, `liste_wape`, rangen og sammendraget.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

import httpx
import pytest

import prognos.konstanter
from prognos.domene import pipeline
from prognos.domene.typer import Kjoreresultat, Valideringsrapport
from prognos.main import lag_app

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
SPESIELL = "produkt_id,maaned,antall\nP/1,2025-01,3\nKjøttboller,2025-02,4\n".encode("utf-8")


@asynccontextmanager
async def _klient(db_sti: Path) -> AsyncIterator[httpx.AsyncClient]:
    app = lag_app(db_sti, seed_sti=None)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as k:
            yield k


async def _last_opp_id(klient: httpx.AsyncClient, innhold: bytes, filnavn: str) -> int:
    svar = await klient.post("/api/datasets", files={"fil": (filnavn, innhold, "text/csv")})
    assert svar.status_code == 201, svar.text
    datasett_id = svar.json()["datasett_id"]
    assert isinstance(datasett_id, int)
    return datasett_id


async def _hent_ok(klient: httpx.AsyncClient, sti: str) -> object:
    svar = await klient.get(sti)
    assert svar.status_code == 200, (sti, svar.text)
    return svar.json()


async def _alle_svar(klient: httpx.AsyncClient, ider: list[int]) -> dict[str, object]:
    """Svarene fra alle fire endepunktene for datasettene, også detaljen per produkt."""
    svar: dict[str, object] = {"/api/datasets": await _hent_ok(klient, "/api/datasets")}
    for datasett_id in ider:
        sti = f"/api/datasets/{datasett_id}"
        svar[sti] = await _hent_ok(klient, sti)
        produkter = await _hent_ok(klient, f"{sti}/products")
        svar[f"{sti}/products"] = produkter
        assert isinstance(produkter, list)
        for p in produkter:
            detalj = f"{sti}/products/{quote(p['produkt_id'], safe='')}"
            svar[detalj] = await _hent_ok(klient, detalj)
    return svar


def _sjekk_ikke_tomt(svar: dict[str, object], datasett_id: int) -> None:
    datasett = svar[f"/api/datasets/{datasett_id}"]
    assert isinstance(datasett, dict)
    assert datasett["sammendrag"]["m"] > 0
    detaljer = [v for k, v in svar.items() if f"/{datasett_id}/products/" in k]
    begge = [
        d
        for d in detaljer
        if isinstance(d, dict)
        and d["backtest"]["sesongnaiv"] is not None
        and d["backtest"]["ets"] is not None
        and len(d["backtest"]["ets"]["punkter"]) == 6
        and d["dommer"] is not None
    ]
    assert begge
    produkter = svar[f"/api/datasets/{datasett_id}/products"]
    assert isinstance(produkter, list)
    assert any(p["liste_wape"] is not None for p in produkter)


class Teller:
    def __init__(self) -> None:
        self.kall = 0

    def __call__(self, innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        self.kall += 1
        raise AssertionError("lesingen kjørte pipelinen")


async def test_ac_svarene_er_like_etter_omstart(db_sti: Path) -> None:
    async with _klient(db_sti) as klient:
        ider = [
            await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv"),
            await _last_opp_id(klient, SPESIELL, "spesiell.csv"),
        ]
        foer = await _alle_svar(klient, ider)

    # 1 liste + 2 datasett + 2 produktlister + 24 + 2 detaljer.
    assert len(foer) == 1 + 2 + 2 + 24 + 2
    assert foer[f"/api/datasets/{ider[1]}/products/P%2F1"] is not None
    # Story 5.4: testen skal ikke kunne bestå på tomme verdier. Minst ett produkt har
    # begge modellene backtestet, og sammendraget har m > 0.
    _sjekk_ikke_tomt(foer, ider[0])

    async with _klient(db_sti) as klient:
        etter = await _alle_svar(klient, ider)
    assert etter == foer


@pytest.mark.ekte_kjoering
async def test_ac_lesing_kjoerer_ikke_pipelinen(
    db_sti: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with _klient(db_sti) as klient:
        datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
        teller = Teller()
        monkeypatch.setattr(pipeline, "kjoer", teller)
        await _alle_svar(klient, [datasett_id])
    assert teller.kall == 0

    # Også etter omstart.
    async with _klient(db_sti) as klient:
        svar = await _alle_svar(klient, [datasett_id])
    assert len(svar) == 1 + 1 + 1 + 24
    assert teller.kall == 0


@pytest.mark.ekte_kjoering
async def test_ac_komma_og_semikolon_gir_samme_svar(db_sti: Path) -> None:
    komma = SYNTETISK.read_bytes()
    semikolon = komma.replace(b",", b";")
    assert semikolon != komma

    async with _klient(db_sti) as klient:
        a = await _last_opp_id(klient, komma, "komma.csv")
        b = await _last_opp_id(klient, semikolon, "semikolon.csv")
        svar = await _alle_svar(klient, [a, b])

    datasett_a = svar[f"/api/datasets/{a}"]
    datasett_b = svar[f"/api/datasets/{b}"]
    assert isinstance(datasett_a, dict) and isinstance(datasett_b, dict)
    ulike = {k for k in datasett_a if datasett_a[k] != datasett_b[k]}
    # `opplastet` kan bli lik når klokka har grov oppløsning, så den kan ikke kreves ulik.
    assert ulike - {"opplastet"} == {"id", "filnavn", "skilletegn"}
    assert (datasett_a["skilletegn"], datasett_b["skilletegn"]) == (",", ";")

    assert svar[f"/api/datasets/{a}/products"] == svar[f"/api/datasets/{b}/products"]
    detaljer_a = {k.split("/")[-1]: v for k, v in svar.items() if f"/{a}/products/" in k}
    detaljer_b = {k.split("/")[-1]: v for k, v in svar.items() if f"/{b}/products/" in k}
    assert len(detaljer_a) == 24
    assert detaljer_a == detaljer_b
    _sjekk_ikke_tomt(svar, a)
