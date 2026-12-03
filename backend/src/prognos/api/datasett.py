"""Opplasting av datasett (AD-9, AD-10)."""

from typing import Annotated, Any

from fastapi import APIRouter, File, Request, UploadFile, status
from fastapi.responses import JSONResponse

from prognos.api.feil import OPPLASTING_STI
from prognos.api.skjema import OpplastingSvar, RapportSvar
from prognos.db.innlasting import FIL_FOR_STOR_MELDING, avvist_rapport, last_inn_datasett
from prognos.domene.typer import Valideringsrapport
from prognos.konstanter import MAKS_FILSTOERRELSE

ruter = APIRouter()

_RAPPORTSVAR: dict[int | str, dict[str, Any]] = {
    kode: {"model": RapportSvar} for kode in (400, 409, 413, 422, 500)
}


def _statuskode(rapport: Valideringsrapport) -> int:
    """413 for stor fil og 409 opptatt (beslutningsloggen 2026-12-03), ellers AD-9."""
    koder = {f.kode for f in rapport.feil}
    if rapport.status == "avvist":
        return 413 if "fil_for_stor" in koder else 422
    return 409 if "opptatt" in koder else 500


@ruter.post(
    OPPLASTING_STI,
    status_code=status.HTTP_201_CREATED,
    response_model=OpplastingSvar,
    responses=_RAPPORTSVAR,
)
async def last_opp_datasett(
    request: Request, fil: Annotated[UploadFile, File()]
) -> OpplastingSvar | JSONResponse:
    # Høyst grensen + 1 byte, så en for stor fil holdes aldri i minnet.
    innhold = await fil.read(MAKS_FILSTOERRELSE + 1)
    if len(innhold) > MAKS_FILSTOERRELSE:
        # Før låsen og pipelinen.
        datasett_id, rapport = None, avvist_rapport("fil_for_stor", FIL_FOR_STOR_MELDING)
    else:
        datasett_id, rapport = await last_inn_datasett(
            request.app.state.motor,
            innhold,
            fil.filename or "",
            request.app.state.innlastingslaas,
            request.app.state.serverfrist_s,
        )
    if rapport.status == "godkjent" and datasett_id is not None:
        return OpplastingSvar(datasett_id=datasett_id, rapport=rapport)
    return JSONResponse(
        status_code=_statuskode(rapport),
        content=RapportSvar(rapport=rapport).model_dump(mode="json"),
    )
