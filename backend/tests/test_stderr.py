"""Story 3.7: norske stoppmeldinger i stderr er UTF-8 også til en pipe.

Bevisst unntak fra tegnsettregelen (b): underprosessen kjører **uten** `-X utf8`,
og `PYTHONIOENCODING` og `PYTHONUTF8` fjernes fra miljøet, så Windows ellers ville
skrevet cp1252. Stderr leses som bytes og dekodes med streng `utf-8`.
"""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

ROT = Path(__file__).resolve().parents[2]
VENTETID_S = 60


def _miljoe() -> dict[str, str]:
    return {
        k: v for k, v in os.environ.items() if k.upper() not in {"PYTHONIOENCODING", "PYTHONUTF8"}
    }


def _kjoer(args: list[str]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, *args],
        capture_output=True,
        env=_miljoe(),
        cwd=ROT,
        timeout=VENTETID_S,
        check=False,
    )


def test_prognos_skriver_gammelt_skjema_som_utf8(tmp_path: Path) -> None:
    db_sti = tmp_path / "gammel.db"
    with closing(sqlite3.connect(db_sti)) as forbindelse:
        forbindelse.execute("CREATE TABLE skjemaversjon (versjon INTEGER PRIMARY KEY)")
        forbindelse.execute("INSERT INTO skjemaversjon (versjon) VALUES (1)")
        forbindelse.commit()

    ut = _kjoer(["-m", "prognos", "--db", str(db_sti), "--port", "0"])

    assert ut.returncode != 0
    stderr = ut.stderr.decode("utf-8", errors="strict")
    assert "Databasefila har gammelt skjema. Slett backend/data/prognos.db og start på nytt." in (
        stderr
    )


def test_generator_skriver_argumentfeil_som_utf8(tmp_path: Path) -> None:
    ut_sti = tmp_path / "stort.csv"

    ut = _kjoer(
        [str(ROT / "testdata" / "generator.py"), "--produkter", "0", "--ut", str(ut_sti)]
    )

    assert ut.returncode == 2
    stderr = ut.stderr.decode("utf-8", errors="strict")
    assert "--produkter og --maaneder må være minst 1" in stderr
    assert not ut_sti.exists()
