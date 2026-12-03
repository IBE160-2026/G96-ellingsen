"""Svarmodellene i API-et. Pydantic-skjemaene her er kontrakten (AD-9)."""

from pydantic import BaseModel

from prognos.domene.typer import Valideringsrapport


class OpplastingSvar(BaseModel):
    """`201` fra `POST /api/datasets`."""

    datasett_id: int
    rapport: Valideringsrapport


class RapportSvar(BaseModel):
    """`422`, `500` og `400` fra `POST /api/datasets`: rapporten alene."""

    rapport: Valideringsrapport
