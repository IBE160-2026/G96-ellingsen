"""SQLAlchemy-modeller (AD-3, AD-13).

Bare `db/innlasting.py` lager objekter av `Datasett`, `Salg`, `Produkt`, `Prognose`,
`BacktestPunkt` og `BacktestMetrikk` (AD-2).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Skjemaversjon(Base):
    """Én rad med skjemaversjonen databasefila ble laget med (AD-13)."""

    __tablename__ = "skjemaversjon"

    versjon: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)


class Datasett(Base):
    """Ett godkjent datasett. `opplastet` er naiv UTC (AD-9)."""

    __tablename__ = "datasett"

    id: Mapped[int] = mapped_column(primary_key=True)
    filnavn: Mapped[str]
    opplastet: Mapped[datetime]
    skilletegn: Mapped[str]
    siste_maaned: Mapped[str]
    rapport: Mapped[dict[str, Any]] = mapped_column(JSON)
    sammendrag: Mapped[dict[str, Any]] = mapped_column(JSON)


class Salg(Base):
    """Én måned for ett produkt etter utfylling (AD-3)."""

    __tablename__ = "salg"

    datasett_id: Mapped[int] = mapped_column(ForeignKey("datasett.id"), primary_key=True)
    produkt_id: Mapped[str] = mapped_column(primary_key=True)
    maaned: Mapped[str] = mapped_column(primary_key=True)
    antall: Mapped[int]
    utfylt: Mapped[bool]


class Produkt(Base):
    """Lagrede verdier per produkt (AD-3, AD-7)."""

    __tablename__ = "produkt"

    datasett_id: Mapped[int] = mapped_column(ForeignKey("datasett.id"), primary_key=True)
    produkt_id: Mapped[str] = mapped_column(primary_key=True)
    historikklengde: Mapped[int]
    historikknivaa: Mapped[str]
    prognosemodell: Mapped[str | None]
    backtest_nivaa: Mapped[str]
    dommer: Mapped[str | None]
    flagg_kort_historikk: Mapped[bool]
    flagg_ets_taper: Mapped[bool]
    liste_wape: Mapped[float | None]
    rang: Mapped[int]
    # Summen av de 6 avrundede månedsverdiene. `NULL` uten prognose (AD-3).
    scenario_p10: Mapped[int | None]
    scenario_p50: Mapped[int | None]
    scenario_p90: Mapped[int | None]


class Prognose(Base):
    """Én horisontmåned for ett produkt med avrundede P-verdier (AD-3, AD-5)."""

    __tablename__ = "prognose"

    datasett_id: Mapped[int] = mapped_column(ForeignKey("datasett.id"), primary_key=True)
    produkt_id: Mapped[str] = mapped_column(primary_key=True)
    maaned: Mapped[str] = mapped_column(primary_key=True)
    p10: Mapped[int]
    p50: Mapped[int]
    p90: Mapped[int]


class BacktestPunkt(Base):
    """Ett backtest-punkt for ett produkt og én modell (AD-3, AD-6). Story 5.4."""

    __tablename__ = "backtest_punkt"

    datasett_id: Mapped[int] = mapped_column(ForeignKey("datasett.id"), primary_key=True)
    produkt_id: Mapped[str] = mapped_column(primary_key=True)
    modell: Mapped[str] = mapped_column(primary_key=True)
    maaned: Mapped[str] = mapped_column(primary_key=True)
    opprinnelse: Mapped[str]
    faktisk: Mapped[int]
    p10: Mapped[int]
    p50: Mapped[int]
    p90: Mapped[int]
    avvik: Mapped[int]
    i_spenn: Mapped[bool]


class BacktestMetrikk(Base):
    """Metrikkene for ett produkt og én modell (AD-3, AD-4). `wape` er `NULL` når
    `sum_faktisk` = 0. Story 5.4."""

    __tablename__ = "backtest_metrikk"

    datasett_id: Mapped[int] = mapped_column(ForeignKey("datasett.id"), primary_key=True)
    produkt_id: Mapped[str] = mapped_column(primary_key=True)
    modell: Mapped[str] = mapped_column(primary_key=True)
    antall_punkt: Mapped[int]
    sum_faktisk: Mapped[int]
    sum_avvik: Mapped[int]
    wape: Mapped[float | None]
    antall_treff: Mapped[int]
    dekning: Mapped[float]
