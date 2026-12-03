"""Databaselaget: modeller og motor."""

from prognos.db.modeller import Base, Datasett, Produkt, Salg, Skjemaversjon
from prognos.db.okt import lag_motor

__all__ = ["Base", "Datasett", "Produkt", "Salg", "Skjemaversjon", "lag_motor"]
