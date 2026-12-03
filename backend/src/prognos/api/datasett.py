"""Opplasting av datasett (AD-9, AD-10)."""

from typing import Annotated, Any

from fastapi import APIRouter, File, Request, UploadFile, status
from fastapi.responses import JSONResponse

from prognos.api.feil import OPPLASTING_STI
from prognos.api.skjema import OpplastingSvar, RapportSvar
from prognos.db.innlasting import last_inn_datasett

ruter = APIRouter()

_RAPPORTSVAR: dict[int | str, dict[str, Any]] = {
    kode: {"model": RapportSvar} for kode in (400, 422, 500)
}


@ruter.post(
    OPPLASTING_STI,
    status_code=status.HTTP_201_CREATED,
    response_model=OpplastingSvar,
    responses=_RAPPORTSVAR,
)
async def last_opp_datasett(
    request: Request, fil: Annotated[UploadFile, File()]
) -> OpplastingSvar | JSONResponse:
    innhold = await fil.read()
    datasett_id, rapport = await last_inn_datasett(
        request.app.state.motor, innhold, fil.filename or ""
    )
    if rapport.status == "godkjent" and datasett_id is not None:
        return OpplastingSvar(datasett_id=datasett_id, rapport=rapport)
    statuskode = 422 if rapport.status == "avvist" else 500
    return JSONResponse(
        status_code=statuskode,
        content=RapportSvar(rapport=rapport).model_dump(mode="json"),
    )
