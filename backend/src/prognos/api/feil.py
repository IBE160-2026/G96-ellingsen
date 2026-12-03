"""Norske feilsvar (AD-9).

`POST /api/datasets` gir alltid `{rapport}`, også ved feil i forespørselen og
uventede unntak. Alle andre ruter gir `{detail}` med norsk tekst.
"""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from prognos.api.skjema import RapportSvar
from prognos.db.innlasting import UVENTET_MELDING, feilet_rapport
from prognos.domene.typer import Skallkode

logger = logging.getLogger(__name__)

NORSKE_MELDINGER: dict[int, str] = {
    400: "Ugyldig forespørsel.",
    404: "Fant ikke ressursen.",
    405: "Metoden er ikke tillatt for denne ressursen.",
    422: "Forespørselen har ugyldige verdier.",
    500: "Det oppstod en intern feil.",
}

GENERISK_MELDING = "Forespørselen kunne ikke behandles."

UGYLDIG_FORESPOERSEL_MELDING = "Forespørselen må inneholde en CSV-fil i feltet «fil»."

OPPLASTING_STI = "/api/datasets"


def norsk_melding(statuskode: int) -> str:
    return NORSKE_MELDINGER.get(statuskode, GENERISK_MELDING)


def _standardfrase(statuskode: int) -> str | None:
    try:
        return HTTPStatus(statuskode).phrase
    except ValueError:
        return None


def _er_opplasting(request: Request) -> bool:
    return request.method == "POST" and request.url.path == OPPLASTING_STI


def _rapportsvar(statuskode: int, kode: Skallkode, melding: str) -> JSONResponse:
    rapport = feilet_rapport(kode, melding)
    return JSONResponse(
        status_code=statuskode,
        content=RapportSvar(rapport=rapport).model_dump(mode="json"),
    )


async def http_feil(request: Request, feil: StarletteHTTPException) -> JSONResponse:
    if _er_opplasting(request) and feil.status_code < 500:
        # For eksempel en multipart-kropp som ikke kan tolkes.
        return _rapportsvar(feil.status_code, "ugyldig_forespoersel", UGYLDIG_FORESPOERSEL_MELDING)
    # Egen tekst fra en rute beholdes; Starlettes engelske standardfrase byttes ut.
    if feil.detail and feil.detail != _standardfrase(feil.status_code):
        detail = feil.detail
    else:
        detail = norsk_melding(feil.status_code)
    return JSONResponse(
        status_code=feil.status_code,
        content={"detail": detail},
        headers=getattr(feil, "headers", None),
    )


async def valideringsfeil(request: Request, feil: Exception) -> JSONResponse:
    # 400 og ikke 422 på opplastingen: manglende fil er en klientfeil
    # (beslutningsloggen 2026-12-02, avvik fra tabellen i AD-9).
    if _er_opplasting(request):
        return _rapportsvar(400, "ugyldig_forespoersel", UGYLDIG_FORESPOERSEL_MELDING)
    return JSONResponse(status_code=422, content={"detail": norsk_melding(422)})


async def uventet_feil(request: Request, feil: Exception) -> JSONResponse:
    logger.error("Uventet feil i %s %s.", request.method, request.url.path, exc_info=feil)
    if _er_opplasting(request):
        return _rapportsvar(500, "uventet", UVENTET_MELDING)
    return JSONResponse(status_code=500, content={"detail": norsk_melding(500)})


def registrer_feilhaandterere(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, http_feil)
    app.add_exception_handler(RequestValidationError, valideringsfeil)
    app.add_exception_handler(Exception, uventet_feil)
