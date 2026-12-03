"""Oppstart: versjonsvakt, tabelloppretting, seed og lifespan (AD-13, FR-25)."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from sqlalchemy import Connection, func, inspect, select
from sqlalchemy.ext.asyncio import AsyncEngine

from prognos.db import Base, Skjemaversjon, lag_motor
from prognos.db.innlasting import last_inn_datasett
from prognos.db.modeller import Datasett
from prognos.konstanter import (
    GAMMELT_SKJEMA_MELDING,
    SEED_FEILET_MELDING,
    SEED_MANGLER_MELDING,
    SERVERFRIST_S,
    SKJEMAVERSJON,
)

logger = logging.getLogger(__name__)


class GammeltSkjemaFeil(RuntimeError):
    """Databasefila har et skjema som ikke stemmer med `SKJEMAVERSJON`."""


class SeedFeil(RuntimeError):
    """Det syntetiske datasettet kunne ikke lastes inn ved første oppstart."""


def _tabellnavn(forbindelse: Connection) -> list[str]:
    return inspect(forbindelse).get_table_names()


async def klargjoer_database(motor: AsyncEngine) -> None:
    """Kjør versjonsvakten før `create_all`.

    Tom fil: tabeller og `SKJEMAVERSJON` opprettes i samme transaksjon.
    Tabeller uten `skjemaversjon` eller med annen verdi: `GammeltSkjemaFeil`.
    """
    async with motor.begin() as forbindelse:
        tabeller = await forbindelse.run_sync(_tabellnavn)

        if not tabeller:
            await forbindelse.run_sync(Base.metadata.create_all)
            await forbindelse.execute(
                Skjemaversjon.__table__.insert().values(versjon=SKJEMAVERSJON)
            )
            logger.info("Opprettet ny database med skjemaversjon %s.", SKJEMAVERSJON)
            return

        if Skjemaversjon.__tablename__ not in tabeller:
            raise GammeltSkjemaFeil(GAMMELT_SKJEMA_MELDING)

        versjoner = (await forbindelse.execute(select(Skjemaversjon.versjon))).scalars().all()
        if list(versjoner) != [SKJEMAVERSJON]:
            raise GammeltSkjemaFeil(GAMMELT_SKJEMA_MELDING)

        await forbindelse.run_sync(Base.metadata.create_all)


async def seed_if_empty(
    motor: AsyncEngine, laas: asyncio.Lock, seed_sti: Path, frist_s: float = SERVERFRIST_S
) -> None:
    """Last inn det syntetiske datasettet når `datasett` er tom (FR-25).

    Går gjennom den eneste innlastingsveien og venter på den samme låsen som
    opplastingen (AD-10). Alt annet enn `godkjent` gir `SeedFeil`.
    """
    async with motor.connect() as forbindelse:
        sporring = select(func.count()).select_from(Datasett)
        antall = (await forbindelse.execute(sporring)).scalar_one()
    if antall > 0:
        return

    try:
        innhold = seed_sti.read_bytes()
    except OSError:
        # Mangler, er en mappe eller kan ikke leses: samme norske melding.
        logger.error(SEED_MANGLER_MELDING)
        raise SeedFeil(SEED_MANGLER_MELDING) from None

    innlasting = await last_inn_datasett(
        motor, innhold, "syntetisk.csv", laas, frist_s, vent=True
    )
    rapport = innlasting.rapport
    if rapport.status != "godkjent":
        melding = SEED_FEILET_MELDING.format(feil=rapport.feil[0].melding)
        logger.error(melding)
        raise SeedFeil(melding)
    logger.info("Lastet inn det syntetiske datasettet (id %s).", innlasting.datasett_id)


def lag_lifespan(
    db_sti: Path,
    seed_sti: Path | None,
) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        db_sti.parent.mkdir(parents=True, exist_ok=True)
        motor = lag_motor(db_sti)
        try:
            try:
                await klargjoer_database(motor)
            except GammeltSkjemaFeil:
                logger.error(GAMMELT_SKJEMA_MELDING)
                raise
            if seed_sti is not None:
                await seed_if_empty(
                    motor, app.state.innlastingslaas, seed_sti, app.state.serverfrist_s
                )
            app.state.motor = motor
            logger.info("Database klar: %s", db_sti)
            yield
        finally:
            await motor.dispose()

    return lifespan
