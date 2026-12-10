"""Faste verdier for backend. Ingen miljøvariabler eller konfigurasjonsfiler leses."""

from pathlib import Path

# backend/ regnet fra denne fila: backend/src/prognos/konstanter.py
BACKEND_MAPPE: Path = Path(__file__).resolve().parents[2]

STANDARD_DB_STI: Path = BACKEND_MAPPE / "data" / "prognos.db"

# Datasettet som lastes inn når databasen er tom ved oppstart (FR-25).
SEED_STI: Path = BACKEND_MAPPE.parent / "testdata" / "syntetisk.csv"

STANDARD_VERT: str = "127.0.0.1"
STANDARD_PORT: int = 8000

# Økes ved hver endring av databaseskjemaet (AD-13).
SKJEMAVERSJON: int = 4

GAMMELT_SKJEMA_MELDING: str = (
    "Databasefilen har gammelt skjema. Slett backend/data/prognos.db og start på nytt."
)

SEED_MANGLER_MELDING: str = (
    "Fant ikke det syntetiske datasettet (testdata/syntetisk.csv). "
    "Hent filen fra Git på nytt, og start backend igjen."
)
# `{feil}` er den første feilmeldingen i rapporten.
SEED_FEILET_MELDING: str = "Det syntetiske datasettet kunne ikke lastes inn: {feil}"

# Serverfristen for én innlasting i sekunder (AD-10). Klienten gir opp etter 120 s.
SERVERFRIST_S: float = 110

# Største fil som godtas i byte (beslutningsloggen 2026-12-03).
MAKS_FILSTOERRELSE: int = 10 * 1024 * 1024
