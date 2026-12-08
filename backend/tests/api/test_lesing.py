"""Story 3.6: de fire lese-endepunktene (AD-3, AD-9, FR-6). Story 5.4: ekte verdier.

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen).
Databasen leses og endres med `sqlite3`, uavhengig av SQLAlchemy-modellene.
"""

import asyncio
import csv
import io
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

import httpx
import pytest
from fastapi import FastAPI

import prognos.konstanter
from prognos.main import lag_app
from tests.conftest import SyntetiskOpplastet

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"

UKJENT_DATASETT = {"detail": "Fant ikke datasettet."}
UKJENT_PRODUKT = {"detail": "Fant ikke produktet."}

GODKJENT_RAPPORT = {
    "status": "godkjent",
    "feil": [],
    "advarsler": [],
    "antall_produkter": 24,
    "per_nivaa": {"ingen": 1, "sesongnaiv": 2, "ets": 21},
    "antall_kort_historikk": 3,
}

SPESIELLE = ["P/1", "P 1", "50%", "A?B#C", "Kjøttboller"]


async def _last_opp(
    klient: httpx.AsyncClient, innhold: bytes, filnavn: str = "syntetisk.csv"
) -> httpx.Response:
    return await klient.post("/api/datasets", files={"fil": (filnavn, innhold, "text/csv")})


async def _last_opp_id(klient: httpx.AsyncClient, innhold: bytes, filnavn: str) -> int:
    svar = await _last_opp(klient, innhold, filnavn)
    assert svar.status_code == 201, svar.text
    datasett_id = svar.json()["datasett_id"]
    assert isinstance(datasett_id, int)
    return datasett_id


def _produktsti(datasett_id: int, produkt_id: str) -> str:
    return f"/api/datasets/{datasett_id}/products/{quote(produkt_id, safe='')}"


def _sett_opplastet(db_sti: Path, verdier: dict[int, str]) -> None:
    with closing(sqlite3.connect(db_sti)) as forbindelse, forbindelse:
        for datasett_id, opplastet in verdier.items():
            forbindelse.execute(
                "UPDATE datasett SET opplastet = ? WHERE id = ?", (opplastet, datasett_id)
            )


def _spesiell_csv() -> bytes:
    linjer = ["produkt_id,maaned,antall"] + [
        f"{p},2025-01,{10 + i}" for i, p in enumerate(SPESIELLE)
    ]
    return ("\n".join(linjer) + "\n").encode("utf-8")


# --- GET /api/datasets --------------------------------------------------------------


async def test_tom_database_gir_tom_liste(klient: httpx.AsyncClient) -> None:
    svar = await klient.get("/api/datasets")
    assert svar.status_code == 200
    assert svar.json() == []


async def test_nyeste_foerst(klient: httpx.AsyncClient) -> None:
    a = await _last_opp_id(klient, SYNTETISK.read_bytes(), "a.csv")
    b = await _last_opp_id(klient, SYNTETISK.read_bytes(), "b.csv")
    svar = await klient.get("/api/datasets")
    assert svar.status_code == 200
    assert [(d["id"], d["filnavn"]) for d in svar.json()] == [(b, "b.csv"), (a, "a.csv")]
    assert all(set(d) == {"id", "filnavn", "opplastet"} for d in svar.json())


async def test_sortert_paa_opplastet_foer_id(klient: httpx.AsyncClient, db_sti: Path) -> None:
    a = await _last_opp_id(klient, SYNTETISK.read_bytes(), "a.csv")
    b = await _last_opp_id(klient, SYNTETISK.read_bytes(), "b.csv")
    # Det eldste datasettet (lavest id) får den nyeste tiden.
    _sett_opplastet(db_sti, {a: "2026-12-03 10:00:00.000002", b: "2026-12-03 10:00:00.000001"})
    svar = await klient.get("/api/datasets")
    assert [d["id"] for d in svar.json()] == [a, b]


async def test_lik_opplastet_gir_hoeyest_id_foerst(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    a = await _last_opp_id(klient, SYNTETISK.read_bytes(), "a.csv")
    b = await _last_opp_id(klient, SYNTETISK.read_bytes(), "b.csv")
    c = await _last_opp_id(klient, SYNTETISK.read_bytes(), "c.csv")
    tid = "2026-12-03 10:18:45.123456"
    _sett_opplastet(db_sti, {a: tid, b: tid, c: "2026-12-01 08:00:00.000000"})
    svar = await klient.get("/api/datasets")
    assert [d["id"] for d in svar.json()] == [b, a, c]


async def test_opplastet_er_iso_med_z_og_mikrosekunder(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    a = await _last_opp_id(klient, SYNTETISK.read_bytes(), "a.csv")
    _sett_opplastet(db_sti, {a: "2026-12-03 10:18:45.123456"})
    liste = (await klient.get("/api/datasets")).json()
    assert liste == [{"id": a, "filnavn": "a.csv", "opplastet": "2026-12-03T10:18:45.123456Z"}]
    detalj = (await klient.get(f"/api/datasets/{a}")).json()
    assert detalj["opplastet"] == "2026-12-03T10:18:45.123456Z"


async def test_opplastet_med_null_mikrosekunder_har_seks_sifre(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    a = await _last_opp_id(klient, SYNTETISK.read_bytes(), "a.csv")
    _sett_opplastet(db_sti, {a: "2026-12-03 10:18:45.000000"})
    liste = (await klient.get("/api/datasets")).json()
    assert liste[0]["opplastet"] == "2026-12-03T10:18:45.000000Z"
    detalj = (await klient.get(f"/api/datasets/{a}")).json()
    assert detalj["opplastet"] == "2026-12-03T10:18:45.000000Z"


# --- GET /api/datasets/{id} ---------------------------------------------------------


async def test_datasett_gir_lagret_rapport_og_sammendrag(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    post = await _last_opp(klient, SYNTETISK.read_bytes())
    assert post.status_code == 201
    datasett_id = post.json()["datasett_id"]
    _sett_opplastet(db_sti, {datasett_id: "2026-11-30 23:59:59.000001"})

    svar = await klient.get(f"/api/datasets/{datasett_id}")
    assert svar.status_code == 200
    kropp = svar.json()
    sammendrag = kropp.pop("sammendrag")
    assert kropp == {
        "id": datasett_id,
        "filnavn": "syntetisk.csv",
        "opplastet": "2026-11-30T23:59:59.000001Z",
        "skilletegn": ",",
        "siste_maaned": "2026-10",
        "rapport": GODKJENT_RAPPORT,
    }
    assert svar.json()["rapport"] == post.json()["rapport"]
    # Story 5.4: sammendraget fra kjernen. P-101–P-120 har 36 måneder og salg.
    assert sammendrag["m"] == 20
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        [lagret] = forbindelse.execute(
            "SELECT sammendrag FROM datasett WHERE id = ?", (datasett_id,)
        ).fetchone()
    assert sammendrag == json.loads(lagret)


async def test_datasett_gir_sammendraget_som_er_lagret(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    endret = {
        "total_wape": {"sesongnaiv": 0.5, "ets": 0.25},
        "total_dekning": {"sesongnaiv": 0.125, "ets": 1.0},
        "n": 3,
        "m": 7,
    }
    with closing(sqlite3.connect(db_sti)) as forbindelse, forbindelse:
        forbindelse.execute(
            "UPDATE datasett SET sammendrag = ? WHERE id = ?", (json.dumps(endret), datasett_id)
        )
    svar = await klient.get(f"/api/datasets/{datasett_id}")
    assert svar.json()["sammendrag"] == endret


async def test_rapport_med_advarsler_er_lik_post_svaret(klient: httpx.AsyncClient) -> None:
    innhold = "produkt_id;maaned;antall\nÆble;2025-01;4\nÆble;2025-03;5\n".encode("utf-8")
    post = await _last_opp(klient, innhold, "hull.csv")
    assert post.status_code == 201
    assert post.json()["rapport"]["advarsler"] != []
    svar = await klient.get(f"/api/datasets/{post.json()['datasett_id']}")
    assert svar.json()["rapport"] == post.json()["rapport"]
    assert svar.json()["skilletegn"] == ";"


# --- GET /api/datasets/{id}/products ------------------------------------------------


async def test_produktliste_sortert_paa_rang(syntetisk_opplastet: SyntetiskOpplastet) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    svar = await klient.get(f"/api/datasets/{datasett_id}/products")
    assert svar.status_code == 200
    liste = svar.json()
    assert [p["rang"] for p in liste] == list(range(1, 25))
    assert sorted(p["produkt_id"] for p in liste) == [f"P-{n}" for n in range(101, 125)]
    assert all(
        list(p) == [
            "produkt_id",
            "historikknivaa",
            "backtest_nivaa",
            "liste_wape",
            "flagg_kort_historikk",
            "flagg_ets_taper",
            "rang",
        ]
        for p in liste
    )
    nivaa = {
        p["produkt_id"]: (p["historikknivaa"], p["backtest_nivaa"], p["flagg_kort_historikk"])
        for p in liste
    }
    assert nivaa == {
        "P-121": ("ingen", "ingen", True),
        "P-122": ("sesongnaiv", "ingen", True),
        "P-123": ("sesongnaiv", "sesongnaiv", True),
        "P-124": ("ets", "sesongnaiv", False),
    } | {f"P-{n}": ("ets", "begge", False) for n in range(101, 121)}
    # WAPE finnes for alle med backtest, ikke for de to uten.
    uten_wape = sorted(p["produkt_id"] for p in liste if p["liste_wape"] is None)
    assert uten_wape == ["P-121", "P-122"]


async def test_produktliste_foelger_lagret_rang(klient: httpx.AsyncClient, db_sti: Path) -> None:
    datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    sti = f"/api/datasets/{datasett_id}/products"
    foer = [p["produkt_id"] for p in (await klient.get(sti)).json()]
    # Snu rangen i databasen: lista skal følge det som er lagret, ikke regne selv.
    with closing(sqlite3.connect(db_sti)) as forbindelse, forbindelse:
        forbindelse.execute("UPDATE produkt SET rang = 100 - rang")
    svar = await klient.get(f"/api/datasets/{datasett_id}/products")
    ider = [p["produkt_id"] for p in svar.json()]
    assert ider == list(reversed(foer))
    assert [p["rang"] for p in svar.json()] == list(range(76, 100))


# --- GET /api/datasets/{id}/products/{produkt_id} -----------------------------------


async def test_produktdetalj_for_p121(syntetisk_opplastet: SyntetiskOpplastet) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    tekst = SYNTETISK.read_text(encoding="utf-8-sig")
    fila = sorted(
        (r["maaned"], int(r["antall"]))
        for r in csv.DictReader(io.StringIO(tekst))
        if r["produkt_id"] == "P-121"
    )
    assert len(fila) == 8

    svar = await klient.get(f"/api/datasets/{datasett_id}/products/P-121")
    assert svar.status_code == 200
    assert svar.json() == {
        "produkt_id": "P-121",
        "historikklengde": 8,
        "historikknivaa": "ingen",
        "prognosemodell": None,
        "backtest_nivaa": "ingen",
        "dommer": None,
        "flagg_kort_historikk": True,
        "flagg_ets_taper": False,
        "historikk": [{"maaned": m, "antall": a, "utfylt": False} for m, a in fila],
        "prognose": [],
        "scenariototal": None,
        "backtest": {"sesongnaiv": None, "ets": None},
    }


async def test_produktdetalj_for_p101(syntetisk_opplastet: SyntetiskOpplastet) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    tekst = SYNTETISK.read_text(encoding="utf-8-sig")
    fila = sorted(
        (r["maaned"], int(r["antall"]))
        for r in csv.DictReader(io.StringIO(tekst))
        if r["produkt_id"] == "P-101"
    )
    assert len(fila) == 36

    svar = await klient.get(f"/api/datasets/{datasett_id}/products/P-101")
    assert svar.status_code == 200
    kropp = svar.json()
    # Story 4.3: ETS-verdiene håndregnes ikke. Formen sjekkes her og i test_prognose_api.py.
    prognose = kropp.pop("prognose")
    scenariototal = kropp.pop("scenariototal")
    assert [m["maaned"] for m in prognose] == [
        "2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-04"
    ]
    assert all(0 <= m["p10"] <= m["p50"] <= m["p90"] for m in prognose)
    assert scenariototal == {p: sum(m[p] for m in prognose) for p in ("p10", "p50", "p90")}
    # Story 5.4: backtesten og dommeren sjekkes i test_backtest_api.py.
    backtest = kropp.pop("backtest")
    assert list(backtest) == ["sesongnaiv", "ets"]
    assert all(len(backtest[m]["punkter"]) == 6 for m in ("sesongnaiv", "ets"))
    dommer = kropp.pop("dommer")
    assert dommer in ("ets_slaar", "ets_taper", "lik")
    flagg_ets_taper = kropp.pop("flagg_ets_taper")
    assert flagg_ets_taper == (dommer == "ets_taper")
    assert kropp == {
        "produkt_id": "P-101",
        "historikklengde": 36,
        "historikknivaa": "ets",
        "prognosemodell": "ets",
        "backtest_nivaa": "begge",
        "flagg_kort_historikk": False,
        "historikk": [{"maaned": m, "antall": a, "utfylt": False} for m, a in fila],
    }


async def test_lagrede_dommer_flagg_og_wape_vises_uendret(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    liste_foer = (await klient.get(f"/api/datasets/{datasett_id}/products")).json()
    [p105_foer] = [p for p in liste_foer if p["produkt_id"] == "P-105"]
    # Verdier kjernen aldri ville gitt sammen: API-et skal vise dem uendret (Story 5.4,
    # valg A: `dommer` og flagget gjennom detaljen, `liste_wape` gjennom lista).
    assert p105_foer["liste_wape"] != 0.25
    with closing(sqlite3.connect(db_sti)) as forbindelse, forbindelse:
        forbindelse.execute(
            "UPDATE produkt SET dommer = 'lik', flagg_ets_taper = 1, liste_wape = 0.25"
            " WHERE datasett_id = ? AND produkt_id = 'P-105'",
            (datasett_id,),
        )

    detalj = (await klient.get(f"/api/datasets/{datasett_id}/products/P-105")).json()
    assert (detalj["dommer"], detalj["flagg_ets_taper"]) == ("lik", True)

    liste = (await klient.get(f"/api/datasets/{datasett_id}/products")).json()
    [p105] = [p for p in liste if p["produkt_id"] == "P-105"]
    assert (p105["liste_wape"], p105["flagg_ets_taper"]) == (0.25, True)
    andre = [p for p in liste if p["produkt_id"] != "P-105"]
    assert andre == [p for p in liste_foer if p["produkt_id"] != "P-105"]


async def test_historikk_stigende_med_utfylte_maaneder(klient: httpx.AsyncClient) -> None:
    # Radene står i synkende rekkefølge i fila.
    innhold = "produkt_id,maaned,antall\nP-1,2025-03,5\nP-1,2025-01,4\n".encode("utf-8")
    datasett_id = await _last_opp_id(klient, innhold, "hull.csv")
    svar = await klient.get(f"/api/datasets/{datasett_id}/products/P-1")
    assert svar.json()["historikk"] == [
        {"maaned": "2025-01", "antall": 4, "utfylt": False},
        {"maaned": "2025-02", "antall": 0, "utfylt": True},
        {"maaned": "2025-03", "antall": 5, "utfylt": False},
    ]


@pytest.mark.parametrize("produkt_id", SPESIELLE)
async def test_spesielle_tegn_i_produkt_id(klient: httpx.AsyncClient, produkt_id: str) -> None:
    datasett_id = await _last_opp_id(klient, _spesiell_csv(), "spesiell.csv")
    svar = await klient.get(_produktsti(datasett_id, produkt_id))
    assert svar.status_code == 200, svar.text
    assert svar.json()["produkt_id"] == produkt_id
    i = SPESIELLE.index(produkt_id)
    assert svar.json()["historikk"] == [
        {"maaned": "2025-01", "antall": 10 + i, "utfylt": False}
    ]


async def test_spesielle_tegn_er_url_kodet_i_testen() -> None:
    # Vakt for testen over: tegnene må faktisk være kodet i URL-en.
    assert _produktsti(1, "P/1") == "/api/datasets/1/products/P%2F1"
    assert _produktsti(1, "A?B#C") == "/api/datasets/1/products/A%3FB%23C"
    assert _produktsti(1, "50%") == "/api/datasets/1/products/50%25"
    assert _produktsti(1, "P 1") == "/api/datasets/1/products/P%201"


# --- 404 og 422 --------------------------------------------------------------------


@pytest.mark.parametrize(
    "sti",
    [
        f"/api/datasets/{i}{rest}"
        for i in ("999", "99999999999999999999", "0", "-1")
        for rest in ("", "/products", "/products/P-101")
    ],
)
async def test_ukjent_datasett_gir_404(
    syntetisk_opplastet: SyntetiskOpplastet, sti: str
) -> None:
    svar = await syntetisk_opplastet.klient.get(sti)
    assert svar.status_code == 404
    assert svar.json() == {"detail": "Fant ikke datasettet."}


async def test_ukjent_produkt_gir_404(syntetisk_opplastet: SyntetiskOpplastet) -> None:
    klient, datasett_id = syntetisk_opplastet.klient, syntetisk_opplastet.datasett_id
    svar = await klient.get(f"/api/datasets/{datasett_id}/products/P-999")
    assert svar.status_code == 404
    assert svar.json() == {"detail": "Fant ikke produktet."}


async def test_produkt_i_annet_datasett_gir_404(klient: httpx.AsyncClient) -> None:
    foerste = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
    andre = await _last_opp_id(klient, _spesiell_csv(), "spesiell.csv")
    assert (await klient.get(_produktsti(andre, "P/1"))).status_code == 200
    svar = await klient.get(_produktsti(foerste, "P/1"))
    assert svar.status_code == 404
    assert svar.json() == {"detail": "Fant ikke produktet."}


@pytest.mark.parametrize(
    "sti", ["/api/datasets/abc", "/api/datasets/abc/products", "/api/datasets/abc/products/P-1"]
)
async def test_id_som_ikke_er_heltall_gir_422(klient: httpx.AsyncClient, sti: str) -> None:
    svar = await klient.get(sti)
    assert svar.status_code == 422
    assert svar.json() == {"detail": "Forespørselen har ugyldige verdier."}


# --- Låsen -------------------------------------------------------------------------


async def test_lesing_tar_ikke_laasen(db_sti: Path) -> None:
    app: FastAPI = lag_app(db_sti, seed_sti=None)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as klient:
            datasett_id = await _last_opp_id(klient, SYNTETISK.read_bytes(), "syntetisk.csv")
            laas: asyncio.Lock = app.state.innlastingslaas
            async with laas:
                async with asyncio.timeout(2):
                    svar = [
                        await klient.get("/api/datasets"),
                        await klient.get(f"/api/datasets/{datasett_id}"),
                        await klient.get(f"/api/datasets/{datasett_id}/products"),
                        await klient.get(f"/api/datasets/{datasett_id}/products/P-101"),
                    ]
                assert laas.locked()
    assert [s.status_code for s in svar] == [200, 200, 200, 200]
