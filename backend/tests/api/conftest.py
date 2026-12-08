"""Story 5.5: gjenbruk av kjernekjøringen i API-testene (beslutning 2026-12-08, valg 1B).

`pipeline.kjoer` byttes med en versjon som husker resultatet per innholdsbytes for hele
testøkta og leverer en dypkopi ved hver retur. Gjenbruket ligger bare i testoppsettet.
Tester som er avhengige av den ekte kjøringen, merkes `ekte_kjoering` og slår det av:
spioner, feilinjeksjon, serverfrist og lås, og F13 (komma og semikolon).
"""

import copy
import dataclasses

import pytest

from prognos.domene import pipeline
from prognos.domene.typer import Kjoreresultat, Valideringsrapport

_HUSKET: dict[bytes, Kjoreresultat | Valideringsrapport] = {}


@pytest.fixture(autouse=True)
def gjenbrukt_kjoering(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.node.get_closest_marker("ekte_kjoering") is not None:
        return
    ekte = pipeline.kjoer

    def husket(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport:
        if innhold not in _HUSKET:
            _HUSKET[innhold] = ekte(innhold, filnavn)
        resultat = copy.deepcopy(_HUSKET[innhold])
        # Filnavnet er det eneste i resultatet som ikke kommer fra innholdet.
        if isinstance(resultat, Kjoreresultat):
            resultat = dataclasses.replace(resultat, filnavn=filnavn)
        return resultat

    monkeypatch.setattr(pipeline, "kjoer", husket)
