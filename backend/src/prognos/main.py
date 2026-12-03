"""App-fabrikk (AD-14)."""

import asyncio
import logging
import sys
from pathlib import Path

from fastapi import FastAPI

from prognos.api.datasett import ruter as datasett_ruter
from prognos.api.feil import registrer_feilhaandterere
from prognos.api.helse import ruter as helse_ruter
from prognos.konstanter import SEED_STI, SERVERFRIST_S, STANDARD_DB_STI
from prognos.oppstart import lag_lifespan


def sett_opp_logging() -> None:
    """Logg til stdout, også stakken ved uventede unntak (AD-2)."""
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)


sett_opp_logging()


def lag_app(
    db_sti: Path,
    serverfrist_s: float = SERVERFRIST_S,
    seed_sti: Path | None = SEED_STI,
) -> FastAPI:
    """`seed_sti=None` gir ingen seeding. Det brukes bare i tester som trenger tom database."""
    db_sti = Path(db_sti)
    seed_sti = None if seed_sti is None else Path(seed_sti)
    app = FastAPI(title="PROGNOS", lifespan=lag_lifespan(db_sti, seed_sti))
    app.state.db_sti = db_sti
    app.state.seed_sti = seed_sti
    # Én app per prosess, så låsen er prosessvid. Seedingen venter på den samme (AD-10).
    app.state.innlastingslaas = asyncio.Lock()
    app.state.serverfrist_s = serverfrist_s
    registrer_feilhaandterere(app)
    app.include_router(helse_ruter)
    app.include_router(datasett_ruter)
    return app


app = lag_app(STANDARD_DB_STI)
