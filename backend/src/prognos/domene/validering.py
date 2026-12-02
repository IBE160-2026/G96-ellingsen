"""Validering av radene (AD-15): samler alle feilene i fila i fast rekkefølge.

Formatet sjekkes bare med regex, aldri med `int()` eller `strptime`.
"""

import re

from prognos.domene.csv import PAAKREVDE_KOLONNER, les_csv_med_filfeil
from prognos.domene.feil import FilAvvist
from prognos.domene.typer import (
    Feil,
    LestFil,
    LestRad,
    PerNivaa,
    RapportFeil,
    Valideringsrapport,
)

ANTALL_MOENSTER = re.compile(r"^[0-9]+$", re.ASCII)
MAANED_MOENSTER = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$", re.ASCII)

TOM_CELLE_MELDING = "Rad {r}: tom celle i {kolonne}"
ANTALL_FELT_MELDING = "Rad {r}: har {k} felt, men overskriften har {h}"
MAANED_FORMAT_MELDING = "Rad {r}: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12"
ANTALL_UGYLDIG_MELDING = "Rad {r}: antall må være et heltall ≥ 0"
DUPLIKAT_MELDING = "Duplikat: {produkt_id}, {maaned} (rad {foerste} og {r})"

def _gyldig_maaned(maaned: str | None) -> bool:
    return maaned is not None and MAANED_MOENSTER.fullmatch(maaned) is not None


def _radfeil(rad: LestRad, lest: LestFil) -> list[Feil]:
    """Feilene i én rad unntatt `duplikat`, i rekkefølgen fra AD-15."""
    r = rad.radnummer
    feil: list[Feil] = []
    verdier = {"produkt_id": rad.produkt_id, "maaned": rad.maaned, "antall": rad.antall}

    for kolonne in PAAKREVDE_KOLONNER:
        if kolonne not in lest.mangler and not verdier[kolonne]:
            feil.append(
                Feil("tom_celle", TOM_CELLE_MELDING.format(r=r, kolonne=kolonne), (r,))
            )

    if rad.antall_felt > lest.antall_kolonner:
        melding = ANTALL_FELT_MELDING.format(r=r, k=rad.antall_felt, h=lest.antall_kolonner)
        feil.append(Feil("antall_felt", melding, (r,)))

    if rad.maaned and not _gyldig_maaned(rad.maaned):
        feil.append(Feil("maaned_format", MAANED_FORMAT_MELDING.format(r=r), (r,)))

    if rad.antall and ANTALL_MOENSTER.fullmatch(rad.antall) is None:
        feil.append(Feil("antall_ugyldig", ANTALL_UGYLDIG_MELDING.format(r=r), (r,)))

    return feil


def valider(innhold: bytes) -> LestFil:
    """Les og valider en opplastet CSV-fil.

    Returnerer den leste fila når alt er gyldig. Ellers kastes `FilAvvist` med
    alle feilene: først feilene i fila som helhet, så radfeilene etter radnummer
    og innenfor en rad i rekkefølgen `tom_celle`, `antall_felt`, `maaned_format`,
    `antall_ugyldig`, `duplikat` (AD-15).
    """
    lest, filfeil = les_csv_med_filfeil(innhold)

    foerste_rad: dict[tuple[str, str], int] = {}
    radfeil: list[Feil] = []

    for rad in lest.rader:
        radfeil += _radfeil(rad, lest)
        produkt_id, maaned = rad.produkt_id, rad.maaned
        if produkt_id and _gyldig_maaned(maaned):
            # Nøkkelen er str, så "001" og "1" er ulike produkter.
            foerste = foerste_rad.setdefault((produkt_id, maaned), rad.radnummer)
            if foerste != rad.radnummer:
                melding = DUPLIKAT_MELDING.format(
                    produkt_id=produkt_id, maaned=maaned, foerste=foerste, r=rad.radnummer
                )
                radfeil.append(Feil("duplikat", melding, (foerste, rad.radnummer)))

    # Rekkefølgen følger av løkka over radene i rekkefølge, rekkefølgen på
    # sjekkene i `_radfeil` og at `duplikat` legges til sist i raden (AD-15).

    feil = filfeil + tuple(radfeil)
    if feil:
        raise FilAvvist(feil)
    return lest


def avvist_rapport(feil: tuple[Feil, ...]) -> Valideringsrapport:
    """Bygg en `avvist`-rapport av feilene fra `FilAvvist` (AD-8)."""
    return Valideringsrapport(
        status="avvist",
        feil=[RapportFeil(kode=f.kode, melding=f.melding, rader=list(f.rader)) for f in feil],
        advarsler=[],
        antall_produkter=0,
        per_nivaa=PerNivaa(ingen=0, sesongnaiv=0, ets=0),
        antall_kort_historikk=0,
    )
