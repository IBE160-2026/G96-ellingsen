"""Utfylling av manglende måneder med 0 (F14, FR-4).

Månedene regnes som heltallet `aar * 12 + (maaned - 1)`, så en periode er et
`range` uten `datetime`.
"""

from collections import defaultdict
from collections.abc import Iterable

from prognos.domene.typer import Advarsel, LestRad, Salg

ADVARSEL_EN_MELDING = "{produkt_id}: 1 måned fylt inn med 0 ({maaneder})"
ADVARSEL_FLERE_MELDING = "{produkt_id}: {n} måneder fylt inn med 0 ({maaneder})"


def maanedsindeks(maaned: str) -> int:
    """`ÅÅÅÅ-MM` som heltall. Formatet er allerede validert med regex."""
    aar, mm = maaned.split("-")
    return int(aar) * 12 + (int(mm) - 1)


def maaned_fra_indeks(indeks: int) -> str:
    aar, mm = divmod(indeks, 12)
    return f"{aar:04d}-{mm + 1:02d}"


def _advarsel(produkt_id: str, maaneder: list[str]) -> Advarsel:
    mal = ADVARSEL_EN_MELDING if len(maaneder) == 1 else ADVARSEL_FLERE_MELDING
    melding = mal.format(produkt_id=produkt_id, n=len(maaneder), maaneder=", ".join(maaneder))
    return Advarsel(produkt_id=produkt_id, maaneder=maaneder, melding=melding)


def fyll_ut(
    rader: Iterable[LestRad], siste_maaned: str
) -> tuple[tuple[Salg, ...], list[Advarsel]]:
    """Fyll hvert produkt fra sin første måned til og med `siste_maaned`.

    Radene må være validert (ingen tomme celler, ingen duplikater). Salget
    sorteres på `produkt_id` og `maaned`, og advarslene på `produkt_id` med
    månedene stigende.
    """
    lest: dict[str, dict[int, int]] = defaultdict(dict)
    for rad in rader:
        assert rad.produkt_id and rad.maaned and rad.antall is not None
        lest[rad.produkt_id][maanedsindeks(rad.maaned)] = int(rad.antall)

    siste = maanedsindeks(siste_maaned)
    salg: list[Salg] = []
    advarsler: list[Advarsel] = []
    for produkt_id in sorted(lest):
        maaneder = lest[produkt_id]
        utfylte: list[str] = []
        for indeks in range(min(maaneder), siste + 1):
            maaned = maaned_fra_indeks(indeks)
            if indeks in maaneder:
                salg.append(Salg(produkt_id, maaned, maaneder[indeks], utfylt=False))
            else:
                salg.append(Salg(produkt_id, maaned, 0, utfylt=True))
                utfylte.append(maaned)
        if utfylte:
            advarsler.append(_advarsel(produkt_id, utfylte))
    return tuple(salg), advarsler
