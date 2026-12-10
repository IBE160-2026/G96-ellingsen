"""CSV-leser (AD-15): dekoder bytes, gjenkjenner skilletegnet og gir rader med radnummer.

Leseren validerer ikke verdiene i radene. Det gjør valideringen (Story 3.2).
`import csv` under gir standardbibliotekets modul, fordi importen er absolutt.
"""

import csv
import io
from collections.abc import Iterator

from prognos.domene.feil import FilAvvist
from prognos.domene.typer import Feil, LestFil, LestRad, Skilletegn

PAAKREVDE_KOLONNER: tuple[str, str, str] = ("produkt_id", "maaned", "antall")

TEGNKODING_MELDING = "Filen er ikke lagret som UTF-8. Lagre den som «CSV UTF-8» i Excel og prøv igjen."
SKILLETEGN_MELDING = (
    "Fant ikke kolonnene produkt_id, maaned og antall med komma eller semikolon som skilletegn"
)
MANGLER_KOLONNE_MELDING = "Mangler påkrevd kolonne: {kolonne}"
INGEN_DATARADER_MELDING = "Filen har ingen datarader"


def _er_tom(rad: list[str]) -> bool:
    """Alle cellene er tomme etter `strip()`. Gjelder datarader etter overskriften."""
    return all(not celle.strip() for celle in rad)


def _er_tom_linje(rad: list[str]) -> bool:
    """Tom uansett skilletegn: bare blanke tegn, komma og semikolon (`,,` og `;;`).

    Brukes bare mens overskriften letes etter, før skilletegnet er kjent.
    """
    return all(not celle.strip().strip(",;").strip() for celle in rad)


def _rader(tekst: str, skilletegn: str) -> Iterator[tuple[int, list[str]]]:
    leser = csv.reader(io.StringIO(tekst, newline=""), delimiter=skilletegn)
    for rad in leser:
        yield leser.line_num, rad


def _finn_overskrift(tekst: str, skilletegn: str) -> tuple[int, list[str]] | None:
    for linjenummer, rad in _rader(tekst, skilletegn):
        if not _er_tom_linje(rad):
            return linjenummer, rad
    return None


def _antall_treff(overskrift: list[str]) -> int:
    celler = {celle.strip() for celle in overskrift}
    return sum(kolonne in celler for kolonne in PAAKREVDE_KOLONNER)


def les_csv(innhold: bytes) -> LestFil:
    """Les en opplastet CSV-fil. Kaster `FilAvvist` ved feil i fila som helhet."""
    lest, filfeil = les_csv_med_filfeil(innhold)
    if filfeil:
        raise FilAvvist(filfeil)
    return lest


def les_csv_med_filfeil(innhold: bytes) -> tuple[LestFil, tuple[Feil, ...]]:
    """Som `les_csv`, men `mangler_kolonne` og `ingen_datarader` returneres i stedet
    for å kastes, slik at valideringen kan sjekke radene likevel (beslutning B,
    2026-12-02). Kaster `FilAvvist` bare ved `tegnkoding` og `skilletegn`.
    """
    try:
        tekst = innhold.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FilAvvist((Feil("tegnkoding", TEGNKODING_MELDING),)) from None

    komma = _finn_overskrift(tekst, ",")
    semikolon = _finn_overskrift(tekst, ";")
    valgt: Skilletegn = ","
    overskrift: list[str] = []
    overskrift_linje = 0
    if komma is not None and semikolon is not None:
        treff_komma = _antall_treff(komma[1])
        treff_semikolon = _antall_treff(semikolon[1])
        if treff_komma == treff_semikolon:
            raise FilAvvist((Feil("skilletegn", SKILLETEGN_MELDING),))
        valgt, (overskrift_linje, overskrift) = (
            (",", komma) if treff_komma > treff_semikolon else (";", semikolon)
        )
    # Ellers finnes ingen ikke-tom linje og dermed ingen overskrift
    # (tom fil, beslutning 2026-12-02): alle kolonnene mangler.

    navn = [celle.strip() for celle in overskrift]
    indeks: dict[str, int] = {}
    for i, kolonne in enumerate(navn):
        if kolonne in PAAKREVDE_KOLONNER:
            indeks.setdefault(kolonne, i)

    def verdi(rad: list[str], kolonne: str) -> str | None:
        i = indeks.get(kolonne)
        if i is None or i >= len(rad):
            return None
        return rad[i].strip()

    rader: list[LestRad] = []
    if overskrift:
        for linjenummer, rad in _rader(tekst, valgt):
            if linjenummer <= overskrift_linje or _er_tom(rad):
                continue
            rader.append(
                LestRad(
                    radnummer=linjenummer,
                    produkt_id=verdi(rad, "produkt_id"),
                    maaned=verdi(rad, "maaned"),
                    antall=verdi(rad, "antall"),
                    antall_felt=len(rad),
                )
            )

    mangler = tuple(kolonne for kolonne in PAAKREVDE_KOLONNER if kolonne not in indeks)
    feil = [
        Feil("mangler_kolonne", MANGLER_KOLONNE_MELDING.format(kolonne=kolonne))
        for kolonne in mangler
    ]
    if not rader:
        feil.append(Feil("ingen_datarader", INGEN_DATARADER_MELDING))

    lest = LestFil(
        skilletegn=valgt,
        antall_kolonner=len(overskrift),
        rader=tuple(rader),
        mangler=mangler,
    )
    return lest, tuple(feil)
