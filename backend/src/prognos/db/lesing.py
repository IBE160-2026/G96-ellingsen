"""Lesing av lagrede verdier (AD-2, AD-3, AD-10).

Funksjonene leser bare med `select(...)`. De kjører aldri pipelinen, tar aldri
innlastingslåsen og regner ingenting ut. `None` betyr ukjent datasett eller produkt.
"""

from collections.abc import Sequence
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prognos.db.modeller import (
    BacktestMetrikk,
    BacktestPunkt,
    Datasett,
    Produkt,
    Prognose,
    Salg,
)

# SQLite INTEGER er 64-bit med fortegn, og `id` starter på 1. En id utenfor kan ikke
# finnes og gir `OverflowError` ved binding, så den svarer `None` uten å spørre databasen.
_STOERSTE_ID = 2**63 - 1


def _gyldig_id(datasett_id: int) -> bool:
    return 1 <= datasett_id <= _STOERSTE_ID


class ProduktMedHistorikk(NamedTuple):
    produkt: Produkt
    historikk: Sequence[Salg]
    prognose: Sequence[Prognose]
    # Sortert på `modell` og `maaned` (Story 5.4).
    backtest_punkter: Sequence[BacktestPunkt]
    backtest_metrikker: Sequence[BacktestMetrikk]


async def hent_datasettliste(motor: AsyncEngine) -> Sequence[Datasett]:
    """Alle datasett, nyeste først på `opplastet` og deretter `id`."""
    async with AsyncSession(motor) as okt:
        resultat = await okt.scalars(
            select(Datasett).order_by(Datasett.opplastet.desc(), Datasett.id.desc())
        )
        return resultat.all()


async def hent_datasett(motor: AsyncEngine, datasett_id: int) -> Datasett | None:
    if not _gyldig_id(datasett_id):
        return None
    async with AsyncSession(motor) as okt:
        return await okt.scalar(select(Datasett).where(Datasett.id == datasett_id))


async def _finnes(okt: AsyncSession, datasett_id: int) -> bool:
    return await okt.scalar(select(Datasett.id).where(Datasett.id == datasett_id)) is not None


async def hent_produktliste(motor: AsyncEngine, datasett_id: int) -> Sequence[Produkt] | None:
    """Produktene i datasettet sortert på lagret `rang`."""
    if not _gyldig_id(datasett_id):
        return None
    async with AsyncSession(motor) as okt:
        if not await _finnes(okt, datasett_id):
            return None
        resultat = await okt.scalars(
            select(Produkt).where(Produkt.datasett_id == datasett_id).order_by(Produkt.rang)
        )
        return resultat.all()


async def hent_produkt(
    motor: AsyncEngine, datasett_id: int, produkt_id: str
) -> ProduktMedHistorikk | None:
    """Produktet, salget og prognosen stigende på `maaned`, og backtest-punktene og
    metrikkene sortert på `modell` og `maaned`, lest i samme økt.

    `None` når produktet ikke finnes i datasettet. Ruten sjekker datasettet først.
    """
    if not _gyldig_id(datasett_id):
        return None
    async with AsyncSession(motor) as okt:
        produkt = await okt.scalar(
            select(Produkt).where(
                Produkt.datasett_id == datasett_id, Produkt.produkt_id == produkt_id
            )
        )
        if produkt is None:
            return None
        historikk = await okt.scalars(
            select(Salg)
            .where(Salg.datasett_id == datasett_id, Salg.produkt_id == produkt_id)
            .order_by(Salg.maaned)
        )
        prognose = await okt.scalars(
            select(Prognose)
            .where(Prognose.datasett_id == datasett_id, Prognose.produkt_id == produkt_id)
            .order_by(Prognose.maaned)
        )
        punkter = await okt.scalars(
            select(BacktestPunkt)
            .where(
                BacktestPunkt.datasett_id == datasett_id,
                BacktestPunkt.produkt_id == produkt_id,
            )
            .order_by(BacktestPunkt.modell, BacktestPunkt.maaned)
        )
        metrikker = await okt.scalars(
            select(BacktestMetrikk)
            .where(
                BacktestMetrikk.datasett_id == datasett_id,
                BacktestMetrikk.produkt_id == produkt_id,
            )
            .order_by(BacktestMetrikk.modell)
        )
        return ProduktMedHistorikk(
            produkt, historikk.all(), prognose.all(), punkter.all(), metrikker.all()
        )
