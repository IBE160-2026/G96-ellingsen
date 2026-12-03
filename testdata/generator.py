# SM-C1: Parameterne trekkes fra rng innenfor faste intervaller per kategori.
# Trend, sesong og støy settes aldri produkt for produkt for å få bedre WAPE,
# og de flate seriene med mye støy beholdes. Seed 42 er låst. Feiler F7 eller
# F8 senere på dette datasettet, føres det som funn i issues.md og testen merkes
# xfail(strict=True). Data, seed og intervaller endres ikke for å få en test grønn.
"""Generator for syntetisk salgshistorikk med fasit (FR-23, FR-24, F9).

Kjøres fra rotmappa med:

    uv run --project backend python testdata/generator.py [--seed 42] [--mappe STI]

Skriver `syntetisk.csv`, `uten_stoy.csv` og `fasit.json`. `uten_stoy.csv` har
kontrollproduktet P-125 uten støy. Fasiten har i tillegg de forventede verdiene
for de 6 månedene etter siste måned (`uten_stoy` → `P-125` → `forventet`).

Stort datasett for svartidsmåling (NFR-7). Skriver bare den ene CSV-fila:

    uv run --project backend python testdata/generator.py [--seed 42] --produkter 200 --maaneder 36 --ut STI

Modell per måned:

    y = (nivaa + trend·t) · sesongprofil[kalendermåned] + støy,  støy ~ N(0, stoeynivaa)
    antall = max(0, round(y))
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

SISTE_MAANED = "2026-10"
STANDARD_SEED = 42
CSV_NAVN = "syntetisk.csv"
UTEN_STOY_NAVN = "uten_stoy.csv"
FASIT_NAVN = "fasit.json"
OVERSKRIFT = "produkt_id,maaned,antall"
DESIMALER = 4
HORISONT = 6
STANDARD_PRODUKTER = 200
STANDARD_MAANEDER = 36

# Faste intervaller per kategori (SM-C1). Støynivået er en andel av nivået.
KATEGORIER: dict[str, dict[str, tuple[float, float]]] = {
    "trend": {
        "nivaa": (40.0, 120.0),
        "trend": (0.3, 2.0),
        "sesongamplitude": (0.1, 0.3),
        "stoeyandel": (0.05, 0.15),
    },
    "flat": {
        "nivaa": (20.0, 60.0),
        "trend": (0.0, 0.0),
        "sesongamplitude": (0.0, 0.0),
        "stoeyandel": (0.3, 0.5),
    },
    "sesong": {
        "nivaa": (40.0, 120.0),
        "trend": (0.0, 0.0),
        "sesongamplitude": (0.3, 0.5),
        "stoeyandel": (0.08, 0.15),
    },
}
# Kontrollproduktet har samme intervaller som trend, men ingen støy.
# Nivå ≥ 40 og amplitude ≤ 0,3 gir ≥ 28 i hver måned.
KATEGORIER["uten_stoy"] = {**KATEGORIER["trend"], "stoeyandel": (0.0, 0.0)}

# (produkt_id, kategori, antall måneder), i den rekkefølgen parameterne trekkes.
PRODUKTER: list[tuple[str, str, int]] = (
    [(f"P-{101 + i}", "trend", 36) for i in range(15)]
    + [(f"P-{116 + i}", "flat", 36) for i in range(2)]
    + [(f"P-{118 + i}", "sesong", 36) for i in range(3)]
    + [
        ("P-121", "trend", 8),
        ("P-122", "trend", 15),
        ("P-123", "trend", 20),
        ("P-124", "trend", 26),
    ]
)

# Trekkes etter de 24 produktene over, så syntetisk.csv ikke endrer seg.
KONTROLLPRODUKT: tuple[str, str, int] = ("P-125", "uten_stoy", 36)


def maaned_til_indeks(maaned: str) -> int:
    aar, mnd = maaned.split("-")
    return int(aar) * 12 + int(mnd) - 1


def indeks_til_maaned(indeks: int) -> str:
    return f"{indeks // 12:04d}-{indeks % 12 + 1:02d}"


def _trekk(rng: np.random.Generator, intervall: tuple[float, float]) -> float:
    lav, hoey = intervall
    return round(float(rng.uniform(lav, hoey)), DESIMALER)


def sesongprofil(rng: np.random.Generator, amplitude: float) -> list[float]:
    """12 faktorer (januar–desember) med snitt 1: sinus med tilfeldig fase."""
    fase = float(rng.uniform(0.0, 12.0))
    return [
        round(1.0 + amplitude * math.sin(2.0 * math.pi * (m - fase) / 12.0), DESIMALER)
        for m in range(12)
    ]


def _modell(nivaa: float, trend: float, profil: list[float], t: int, indeks: int) -> float:
    """(nivaa + trend·t) · sesongprofil[kalendermåned], uten støy."""
    return (nivaa + trend * t) * profil[indeks % 12]


def _produkt(
    rng: np.random.Generator, produkt_id: str, kategori: str, antall_maaneder: int
) -> tuple[list[tuple[str, str, int]], dict]:
    """Trekker parameterne for ett produkt og bygger radene. Trekkene skjer i fast
    rekkefølge: nivå, trend, amplitude, støyandel, fase og til slutt støyen."""
    intervaller = KATEGORIER[kategori]
    nivaa = _trekk(rng, intervaller["nivaa"])
    trend = _trekk(rng, intervaller["trend"])
    amplitude = _trekk(rng, intervaller["sesongamplitude"])
    stoeynivaa = round(nivaa * _trekk(rng, intervaller["stoeyandel"]), DESIMALER)
    profil = sesongprofil(rng, amplitude)
    stoey = rng.normal(0.0, stoeynivaa, antall_maaneder)

    foerste = maaned_til_indeks(SISTE_MAANED) - antall_maaneder + 1
    rader: list[tuple[str, str, int]] = []
    for t in range(antall_maaneder):
        indeks = foerste + t
        y = _modell(nivaa, trend, profil, t, indeks) + float(stoey[t])
        rader.append((produkt_id, indeks_til_maaned(indeks), max(0, int(round(y)))))

    fasitpost = {
        "foerste_maaned": indeks_til_maaned(foerste),
        "antall_maaneder": antall_maaneder,
        "nivaa": nivaa,
        "trend": trend,
        "sesongprofil": profil,
        "stoeynivaa": stoeynivaa,
    }
    return rader, fasitpost


def _forventet(fasitpost: dict) -> dict[str, float]:
    """Modellverdiene for de HORISONT månedene etter siste måned (t = n … n+5)."""
    foerste = maaned_til_indeks(fasitpost["foerste_maaned"])
    n = fasitpost["antall_maaneder"]
    forventet: dict[str, float] = {}
    for t in range(n, n + HORISONT):
        verdi = _modell(
            fasitpost["nivaa"], fasitpost["trend"], fasitpost["sesongprofil"], t, foerste + t
        )
        forventet[indeks_til_maaned(foerste + t)] = round(verdi, DESIMALER)
    return forventet


def generer(
    seed: int,
) -> tuple[list[tuple[str, str, int]], list[tuple[str, str, int]], dict]:
    """Gir radene til syntetisk.csv, radene til uten_stoy.csv og fasiten."""
    rng = np.random.default_rng(seed)
    rader: list[tuple[str, str, int]] = []
    produkter: dict[str, dict] = {}

    for produkt_id, kategori, antall_maaneder in PRODUKTER:
        produktrader, produkter[produkt_id] = _produkt(
            rng, produkt_id, kategori, antall_maaneder
        )
        rader.extend(produktrader)

    kontroll_id, kategori, antall_maaneder = KONTROLLPRODUKT
    kontrollrader, kontroll = _produkt(rng, kontroll_id, kategori, antall_maaneder)
    kontroll["forventet"] = _forventet(kontroll)

    rader.sort(key=lambda r: (r[0], r[1]))
    fasit = {
        "seed": seed,
        "siste_maaned": SISTE_MAANED,
        "produkter": produkter,
        "uten_stoy": {kontroll_id: kontroll},
    }
    return rader, kontrollrader, fasit


def generer_stort(
    seed: int, antall_produkter: int, antall_maaneder: int
) -> list[tuple[str, str, int]]:
    """Stort datasett (NFR-7): P-101 og oppover med kategoriene til de 20 lange
    produktene i samme rekkefølge, gjentatt. Alle har støy."""
    rng = np.random.default_rng(seed)
    kategorier = [kategori for _, kategori, n in PRODUKTER if n == 36]
    rader: list[tuple[str, str, int]] = []
    for i in range(antall_produkter):
        kategori = kategorier[i % len(kategorier)]
        produktrader, _ = _produkt(rng, f"P-{101 + i}", kategori, antall_maaneder)
        rader.extend(produktrader)
    rader.sort(key=lambda r: (r[0], r[1]))
    return rader


def skriv_csv(sti: Path, rader: list[tuple[str, str, int]]) -> None:
    linjer = [OVERSKRIFT] + [f"{p},{m},{a}" for p, m, a in rader]
    with open(sti, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(linjer) + "\n")


def skriv(mappe: Path, seed: int) -> None:
    rader, kontrollrader, fasit = generer(seed)
    mappe.mkdir(parents=True, exist_ok=True)
    skriv_csv(mappe / CSV_NAVN, rader)
    skriv_csv(mappe / UTEN_STOY_NAVN, kontrollrader)

    with open(mappe / FASIT_NAVN, "w", encoding="utf-8", newline="") as f:
        json.dump(fasit, f, sort_keys=True, indent=2, ensure_ascii=False)
        f.write("\n")


def skriv_stort(ut: Path, seed: int, antall_produkter: int, antall_maaneder: int) -> None:
    rader = generer_stort(seed, antall_produkter, antall_maaneder)
    ut.parent.mkdir(parents=True, exist_ok=True)
    skriv_csv(ut, rader)


def main(argv: list[str] | None = None) -> None:
    # Windows skriver ellers cp1252 når stderr går til fil eller pipe.
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=STANDARD_SEED)
    parser.add_argument("--mappe", type=Path, default=None)
    parser.add_argument("--produkter", type=int, default=None)
    parser.add_argument("--maaneder", type=int, default=None)
    parser.add_argument("--ut", type=Path, default=None)
    argumenter = parser.parse_args(argv)

    if argumenter.ut is None:
        if argumenter.produkter is not None or argumenter.maaneder is not None:
            parser.error("--produkter og --maaneder krever --ut")
        mappe = argumenter.mappe or Path(__file__).resolve().parent
        skriv(mappe, argumenter.seed)
        return

    if argumenter.mappe is not None:
        parser.error("--mappe kan ikke brukes sammen med --ut")
    produkter = STANDARD_PRODUKTER if argumenter.produkter is None else argumenter.produkter
    maaneder = STANDARD_MAANEDER if argumenter.maaneder is None else argumenter.maaneder
    if produkter < 1 or maaneder < 1:
        parser.error("--produkter og --maaneder må være minst 1")
    skriv_stort(argumenter.ut, argumenter.seed, produkter, maaneder)


if __name__ == "__main__":
    main()
