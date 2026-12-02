"""Rang uten WAPE (FR-19, første del; AD-7).

Flaggede produkter først, deretter uflaggede. Innenfor hver gruppe sorteres de
på `produkt_id` med Pythons `str`-sammenligning. Epic 5 legger til WAPE.
"""

from collections.abc import Iterable
from dataclasses import replace

from prognos.domene.typer import Produkt


def _flagget(produkt: Produkt) -> bool:
    return produkt.flagg_kort_historikk or produkt.flagg_ets_taper


def sett_rang(produkter: Iterable[Produkt]) -> tuple[Produkt, ...]:
    """Sett `rang` = 1…N. Returnerer produktene sortert på `produkt_id`."""
    produkter = tuple(produkter)
    if any(p.liste_wape is not None for p in produkter):
        raise ValueError("Rang med WAPE er ikke implementert ennå (Epic 5).")
    rekkefoelge = sorted(produkter, key=lambda p: (not _flagget(p), p.produkt_id))
    rang = {p.produkt_id: nr for nr, p in enumerate(rekkefoelge, start=1)}
    return tuple(
        replace(p, rang=rang[p.produkt_id]) for p in sorted(produkter, key=lambda p: p.produkt_id)
    )
