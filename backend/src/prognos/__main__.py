"""Kommandolinje: `python -m prognos --db STI --port N` (AD-14)."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn

from prognos.konstanter import STANDARD_DB_STI, STANDARD_PORT, STANDARD_VERT
from prognos.main import lag_app


def tolk_argumenter(argv: Sequence[str] | None = None) -> argparse.Namespace:
    tolker = argparse.ArgumentParser(prog="prognos", description="Start PROGNOS-backend.")
    tolker.add_argument(
        "--db", type=Path, default=STANDARD_DB_STI, help="Sti til SQLite-filen."
    )
    tolker.add_argument("--port", type=int, default=STANDARD_PORT, help="Port å lytte på.")
    return tolker.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    # Windows skriver ellers cp1252 når stderr eller stdout går til fil eller pipe
    # (beslutningsloggen 2026-12-02 for stderr, 2026-12-05 for stdout). `reconfigure` endrer
    # strømobjektet på stedet, så handleren fra `logging.basicConfig(stream=sys.stdout)` i
    # `main.py` skriver også UTF-8. Først, så også argparse-feil kommer i UTF-8.
    sys.stderr.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    argumenter = tolk_argumenter(argv)
    uvicorn.run(lag_app(argumenter.db), host=STANDARD_VERT, port=argumenter.port)


if __name__ == "__main__":
    main()
