"""AD-2: bare `db/innlasting.py` lager objekter av DB-modellene (`Datasett`, `Salg`,
`Produkt`, `Prognose`, og fra Story 5.4 `BacktestPunkt` og `BacktestMetrikk`).

Domenet har egne klasser med navnene `Salg` og `Produkt`, så sjekken ser bare på
navn som er importert fra `prognos.db`.
"""

import ast
from pathlib import Path

import prognos

SRC_MAPPE = Path(prognos.__file__).parent
TILLATT = {Path("db") / "innlasting.py"}
MODELLER = {"Datasett", "Salg", "Produkt", "Prognose", "BacktestPunkt", "BacktestMetrikk"}
DB_MODULER = {"prognos.db", "prognos.db.modeller"}


def _er_db_modul(modul: str) -> bool:
    return modul in DB_MODULER


def modellkall(kilde: str, pakke: str = "prognos") -> list[str]:
    """Kall som lager et objekt av en DB-modell i kildekoden."""
    navn: set[str] = set()  # lokale navn for modellklassene
    moduler: set[str] = set()  # lokale navn for `prognos.db` og `prognos.db.modeller`
    tre = ast.parse(kilde)
    for node in ast.walk(tre):
        if isinstance(node, ast.ImportFrom):
            modul = node.module or ""
            if node.level:
                deler = pakke.split(".")
                basis = ".".join(deler[: len(deler) - (node.level - 1)])
                modul = f"{basis}.{modul}" if node.module else basis
            for a in node.names:
                lokalt = a.asname or a.name
                if _er_db_modul(modul) and a.name in MODELLER:
                    navn.add(lokalt)
                elif _er_db_modul(f"{modul}.{a.name}"):
                    moduler.add(lokalt)
        elif isinstance(node, ast.Import):
            for a in node.names:
                if _er_db_modul(a.name):
                    moduler.add(a.asname or a.name)

    funn: list[str] = []
    for node in ast.walk(tre):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if isinstance(f, ast.Name) and f.id in navn:
            funn.append(f.id)
        elif (
            isinstance(f, ast.Attribute)
            and f.attr in MODELLER
            and ast.unparse(f.value) in moduler
        ):
            funn.append(ast.unparse(f))
    return funn


def _pakke_for(fil: Path) -> str:
    return ".".join(("prognos", *fil.parent.relative_to(SRC_MAPPE).parts))


def test_bare_innlasting_lager_modellobjekter() -> None:
    brudd = {
        str(fil.relative_to(SRC_MAPPE)): funn
        for fil in SRC_MAPPE.rglob("*.py")
        if fil.relative_to(SRC_MAPPE) not in TILLATT
        and (funn := modellkall(fil.read_text(encoding="utf-8"), _pakke_for(fil)))
    }
    assert brudd == {}


def test_innlasting_lager_alle_seks() -> None:
    kilde = (SRC_MAPPE / "db" / "innlasting.py").read_text(encoding="utf-8")
    assert sorted(set(modellkall(kilde, "prognos.db"))) == [
        "BacktestMetrikk",
        "BacktestPunkt",
        "Datasett",
        "Produkt",
        "Prognose",
        "Salg",
    ]


def test_sjekken_fanger_kall_og_hopper_over_domenet() -> None:
    kilde = "\n".join(
        [
            "from prognos.db import Datasett as D",
            "from prognos.db.modeller import Salg",
            "from prognos import db",
            "import prognos.db.modeller as m",
            "from .modeller import Produkt",
            "from prognos.domene.typer import Produkt as DomeneProdukt",
            "D(filnavn='x')",
            "Salg()",
            "db.Datasett()",
            "m.Produkt()",
            "Produkt()",
            "DomeneProdukt()",
            "prognos.domene.typer.Salg()",
        ]
    )
    assert modellkall(kilde, "prognos.db") == [
        "D",
        "Salg",
        "db.Datasett",
        "m.Produkt",
        "Produkt",
    ]
