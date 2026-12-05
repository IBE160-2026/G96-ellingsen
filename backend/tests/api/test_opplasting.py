"""Story 3.4: `POST /api/datasets` med lagring i én transaksjon (AD-2, AD-8, AD-9, AD-10).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen, retro Epic 2).
Databasen leses med `sqlite3`, uavhengig av SQLAlchemy-modellene.
"""

import csv
import dataclasses
import io
import json
import logging
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

import prognos.konstanter
from prognos.db import innlasting
from prognos.domene import pipeline
from prognos.domene.feil import KjoringFeil
from prognos.domene.typer import Kjoreresultat, Valideringsrapport
from prognos.main import sett_opp_logging

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"
TABELLER = ("datasett", "salg", "produkt", "prognose")

TOMT_SAMMENDRAG = {
    "total_wape": {"sesongnaiv": None, "ets": None},
    "total_dekning": {"sesongnaiv": None, "ets": None},
    "n": 0,
    "m": 0,
}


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


async def _last_opp(
    klient: httpx.AsyncClient, innhold: bytes, filnavn: str = "syntetisk.csv"
) -> httpx.Response:
    return await klient.post("/api/datasets", files={"fil": (filnavn, innhold, "text/csv")})


def _antall_rader(db_sti: Path) -> dict[str, int]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABELLER
        }


def _datasett(db_sti: Path) -> list[dict[str, object]]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        forbindelse.row_factory = sqlite3.Row
        return [dict(r) for r in forbindelse.execute("SELECT * FROM datasett ORDER BY id")]


def _alle_rader(db_sti: Path, datasett_id: int) -> dict[str, list[tuple[object, ...]]]:
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        return {
            t: forbindelse.execute(
                f"SELECT * FROM {t} WHERE {'id' if t == 'datasett' else 'datasett_id'} = ?"
                " ORDER BY 1, 2, 3",
                (datasett_id,),
            ).fetchall()
            for t in TABELLER
        }


# --- Godkjent -----------------------------------------------------------------


async def test_godkjent_gir_201_og_lagrer_alt(klient: httpx.AsyncClient, db_sti: Path) -> None:
    foer = datetime.now(UTC).replace(tzinfo=None)
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    etter = datetime.now(UTC).replace(tzinfo=None)

    assert svar.status_code == 201
    kropp = svar.json()
    assert set(kropp) == {"datasett_id", "rapport"}
    assert kropp["rapport"] == {
        "status": "godkjent",
        "feil": [],
        "advarsler": [],
        "antall_produkter": 24,
        "per_nivaa": {"ingen": 1, "sesongnaiv": 2, "ets": 21},
        "antall_kort_historikk": 3,
    }
    assert _antall_rader(db_sti) == {"datasett": 1, "salg": 789, "produkt": 24, "prognose": 23 * 6}

    [rad] = _datasett(db_sti)
    assert rad["id"] == kropp["datasett_id"]
    assert rad["filnavn"] == "syntetisk.csv"
    assert rad["skilletegn"] == ","
    assert rad["siste_maaned"] == "2026-10"
    opplastet = datetime.fromisoformat(str(rad["opplastet"]))
    assert opplastet.tzinfo is None
    assert foer - timedelta(seconds=1) <= opplastet <= etter + timedelta(seconds=1)
    assert json.loads(str(rad["rapport"])) == kropp["rapport"]
    assert json.loads(str(rad["sammendrag"])) == TOMT_SAMMENDRAG


async def test_godkjent_salg_er_lik_fila(klient: httpx.AsyncClient, db_sti: Path) -> None:
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    assert svar.status_code == 201

    tekst = SYNTETISK.read_text(encoding="utf-8-sig")
    fila = {
        (r["produkt_id"], r["maaned"], int(r["antall"]), 0)
        for r in csv.DictReader(io.StringIO(tekst))
    }
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        lagret = set(
            forbindelse.execute("SELECT produkt_id, maaned, antall, utfylt FROM salg").fetchall()
        )
        produkter = forbindelse.execute(
            "SELECT produkt_id, historikklengde, historikknivaa, prognosemodell, backtest_nivaa,"
            " dommer, flagg_kort_historikk, flagg_ets_taper, liste_wape, rang"
            " FROM produkt ORDER BY rang"
        ).fetchall()
    assert lagret == fila
    # Lengdene fra `antall_maaneder` i testdata/fasit.json, nivåene fra AD-15/F5.
    assert produkter == [
        ("P-121", 8, "ingen", None, "ingen", None, 1, 0, None, 1),
        ("P-122", 15, "sesongnaiv", "sesongnaiv", "ingen", None, 1, 0, None, 2),
        ("P-123", 20, "sesongnaiv", "sesongnaiv", "sesongnaiv", None, 1, 0, None, 3),
    ] + [
        (f"P-{101 + i}", 36, "ets", "ets", "begge", None, 0, 0, None, 4 + i) for i in range(20)
    ] + [
        ("P-124", 26, "ets", "ets", "sesongnaiv", None, 0, 0, None, 24),
    ]


async def test_utfylt_maaned_lagres_med_0_og_utfylt(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    innhold = "produkt_id,maaned,antall\nP-1,2025-01,4\nP-1,2025-03,5\n".encode("utf-8")
    svar = await _last_opp(klient, innhold, "hull.csv")
    assert svar.status_code == 201
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        assert forbindelse.execute(
            "SELECT produkt_id, maaned, antall, utfylt FROM salg ORDER BY maaned"
        ).fetchall() == [
            ("P-1", "2025-01", 4, 0),
            ("P-1", "2025-02", 0, 1),
            ("P-1", "2025-03", 5, 0),
        ]


async def test_9_sifre_lagres_uendret(klient: httpx.AsyncClient, db_sti: Path) -> None:
    innhold = "produkt_id,maaned,antall\nP-1,1900-01,999999999\n".encode("utf-8")
    svar = await _last_opp(klient, innhold, "stor.csv")
    assert svar.status_code == 201
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        assert forbindelse.execute("SELECT maaned, antall FROM salg").fetchall() == [
            ("1900-01", 999999999)
        ]


async def test_samme_fil_to_ganger_gir_to_datasett(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    foerste = await _last_opp(klient, SYNTETISK.read_bytes())
    foerste_id = foerste.json()["datasett_id"]
    foerste_rader = _alle_rader(db_sti, foerste_id)

    andre = await _last_opp(klient, SYNTETISK.read_bytes())
    assert andre.status_code == 201
    assert andre.json()["datasett_id"] != foerste_id
    assert _antall_rader(db_sti) == {
        "datasett": 2,
        "salg": 2 * 789,
        "produkt": 2 * 24,
        "prognose": 2 * 23 * 6,
    }
    assert _alle_rader(db_sti, foerste_id) == foerste_rader


# --- Avvist ---------------------------------------------------------------------


async def test_avvist_tegnkoding_gir_422_og_ingen_rader(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    innhold = "produkt_id;maaned;antall\nKjøttboller;2025-01;3\n".encode("cp1252")
    assert b"\xf8" in innhold
    svar = await _last_opp(klient, innhold, "kjoettboller.csv")
    assert svar.status_code == 422
    assert svar.json() == {
        "rapport": {
            "status": "avvist",
            "feil": [
                {
                    "kode": "tegnkoding",
                    "melding": "Fila er ikke lagret som UTF-8. Lagre den som «CSV UTF-8»"
                    " i Excel og prøv igjen.",
                    "rader": [],
                }
            ],
            "advarsler": [],
            "antall_produkter": 0,
            "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
            "antall_kort_historikk": 0,
        }
    }
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


async def test_avvist_10_sifre_og_aar_1899(klient: httpx.AsyncClient, db_sti: Path) -> None:
    innhold = "produkt_id,maaned,antall\nP-1,1899-12,3\nP-1,2025-01,0000000001\n".encode("utf-8")
    svar = await _last_opp(klient, innhold, "grenser.csv")
    assert svar.status_code == 422
    assert svar.json()["rapport"]["feil"] == [
        {
            "kode": "maaned_format",
            "melding": "Rad 2: året i maaned må være 1900 eller senere",
            "rader": [2],
        },
        {"kode": "antall_ugyldig", "melding": "Rad 3: antall kan ha høyst 9 sifre", "rader": [3]},
    ]
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


# --- Feilet ---------------------------------------------------------------------


async def test_kjoringfeil_gir_500_kjoring_og_ingen_rader(
    klient: httpx.AsyncClient,
    db_sti: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def kaster(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        raise KjoringFeil("test")

    monkeypatch.setattr(pipeline, "kjoer", kaster)
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    assert svar.status_code == 500
    assert svar.json() == KJORING
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}

    [post] = [r for r in caplog.records if r.name == "prognos.db.innlasting"]
    assert post.levelno == logging.ERROR
    assert post.exc_info is not None and isinstance(post.exc_info[1], KjoringFeil)


@pytest.mark.parametrize("verdi", [float("nan"), float("inf")])
async def test_ikke_endelig_wape_gir_500_kjoring_og_ingen_rader(
    klient: httpx.AsyncClient, db_sti: Path, monkeypatch: pytest.MonkeyPatch, verdi: float
) -> None:
    ekte = pipeline.kjoer

    def med_ugyldig_verdi(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        resultat = ekte(innhold, filnavn)
        assert isinstance(resultat, Kjoreresultat)
        produkter = (dataclasses.replace(resultat.produkter[0], liste_wape=verdi),)
        return dataclasses.replace(resultat, produkter=produkter + resultat.produkter[1:])

    monkeypatch.setattr(pipeline, "kjoer", med_ugyldig_verdi)
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    assert svar.status_code == 500
    assert svar.json() == KJORING
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


@pytest.mark.parametrize(
    ("total", "modell"),
    [
        ("total_wape", "sesongnaiv"),
        ("total_wape", "ets"),
        ("total_dekning", "sesongnaiv"),
        ("total_dekning", "ets"),
    ],
)
async def test_ikke_endelig_total_gir_500_kjoring(
    klient: httpx.AsyncClient,
    db_sti: Path,
    monkeypatch: pytest.MonkeyPatch,
    total: str,
    modell: str,
) -> None:
    ekte = pipeline.kjoer

    def med_nan_total(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        resultat = ekte(innhold, filnavn)
        assert isinstance(resultat, Kjoreresultat)
        sammendrag = resultat.sammendrag.model_copy(deep=True)
        setattr(getattr(sammendrag, total), modell, float("nan"))
        return dataclasses.replace(resultat, sammendrag=sammendrag)

    monkeypatch.setattr(pipeline, "kjoer", med_nan_total)
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    assert svar.status_code == 500
    assert svar.json() == KJORING
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


async def test_uventet_unntak_gir_500_uventet_logget_og_ingen_rader(
    klient: httpx.AsyncClient,
    db_sti: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def kaster(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        raise RuntimeError("test")

    monkeypatch.setattr(pipeline, "kjoer", kaster)
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    assert svar.status_code == 500
    assert svar.json() == UVENTET
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}

    [post] = [r for r in caplog.records if r.name == "prognos.db.innlasting"]
    assert post.levelno == logging.ERROR
    assert post.exc_info is not None and isinstance(post.exc_info[1], RuntimeError)


async def test_skriving_som_feiler_midt_i_ruller_tilbake_alt(
    klient: httpx.AsyncClient, db_sti: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ekte = innlasting._barnerader
    kalt: list[int] = []

    def kaster(datasett_id: int, resultat: Kjoreresultat) -> list[object]:
        # `datasett` er allerede skrevet (flush) og har fått id.
        kalt.append(datasett_id)
        ekte(datasett_id, resultat)
        raise RuntimeError("skriving feilet")

    monkeypatch.setattr(innlasting, "_barnerader", kaster)
    svar = await _last_opp(klient, SYNTETISK.read_bytes())
    assert kalt == [1]
    assert svar.status_code == 500
    assert svar.json() == UVENTET
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


async def test_stakken_logges_til_stdout(
    klient: httpx.AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    rot = logging.getLogger()
    gammelt_nivaa = rot.level
    monkeypatch.setattr(rot, "handlers", [])
    try:
        sett_opp_logging()

        def kaster(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
            raise RuntimeError("stakk til stdout")

        monkeypatch.setattr(pipeline, "kjoer", kaster)
        svar = await _last_opp(klient, SYNTETISK.read_bytes())
    finally:
        rot.setLevel(gammelt_nivaa)

    assert svar.status_code == 500
    utskrift = capsys.readouterr()
    assert "ERROR:prognos.db.innlasting:Uventet feil ved innlasting av 'syntetisk.csv'." in (
        utskrift.out
    )
    assert "Traceback (most recent call last):" in utskrift.out
    assert "RuntimeError: stakk til stdout" in utskrift.out
    assert "stakk til stdout" not in utskrift.err


# --- Ugyldig forespørsel ----------------------------------------------------------


UGYLDIG = _feilet(
    "ugyldig_forespoersel", "Forespørselen må inneholde en CSV-fil i feltet «fil»."
)


async def test_uten_fil_gir_400_ugyldig_forespoersel(
    klient: httpx.AsyncClient, db_sti: Path
) -> None:
    svar = await klient.post("/api/datasets", files={"annet": ("a.csv", b"x", "text/csv")})
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG
    assert _antall_rader(db_sti) == {"datasett": 0, "salg": 0, "produkt": 0, "prognose": 0}


async def test_ikke_multipart_gir_400_ugyldig_forespoersel(klient: httpx.AsyncClient) -> None:
    svar = await klient.post("/api/datasets", json={"fil": "produkt_id,maaned,antall"})
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG


async def test_uten_kropp_gir_400_ugyldig_forespoersel(klient: httpx.AsyncClient) -> None:
    svar = await klient.post("/api/datasets")
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG


async def test_oedelagt_multipart_gir_400_ugyldig_forespoersel(
    klient: httpx.AsyncClient,
) -> None:
    svar = await klient.post(
        "/api/datasets",
        content=b"--grense\r\nContent-Disposition: form-data; name=\"fil\"\r\n\r\nx",
        headers={"content-type": "multipart/form-data; boundary=grense"},
    )
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG


async def test_multipart_uten_grense_gir_400_ugyldig_forespoersel(
    klient: httpx.AsyncClient,
) -> None:
    # Starlette kaster `HTTPException` med engelsk tekst («Missing boundary in multipart.»).
    svar = await klient.post(
        "/api/datasets", content=b"x", headers={"content-type": "multipart/form-data"}
    )
    assert svar.status_code == 400
    assert svar.json() == UGYLDIG
