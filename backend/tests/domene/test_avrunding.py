"""Story 4.1: nullgrense og heltallsavrunding (AD-5). Fasiten står som literaler."""

import re
from pathlib import Path

import numpy as np
import pytest

import prognos.domene
from prognos.domene.avrunding import rund_ikke_negativ
from prognos.domene.feil import KjoringFeil

DOMENE_MAPPE = Path(prognos.domene.__file__).parent
AVRUNDING_MOENSTER = re.compile(r"(?<![A-Za-z0-9_])(round|around|rint|floor|ceil|trunc|fix)\(")


def test_rund_ikke_negativ() -> None:
    resultat = rund_ikke_negativ([-3, -0.4, 0.49, 2.5, 3.5, 1e12])
    assert resultat.dtype == np.int64
    assert resultat.tolist() == [0, 0, 0, 3, 4, 1000000000000]


@pytest.mark.parametrize("ugyldig", [np.nan, np.inf, -np.inf])
def test_rund_ikke_negativ_ikke_endelig_gir_kjoringfeil(ugyldig: float) -> None:
    # Presisering av AD-5 (beslutningsloggen 2026-12-05): ingen stille INT64_MIN.
    with pytest.raises(KjoringFeil, match="rund_ikke_negativ: NaN eller inf"):
        rund_ikke_negativ([1.0, ugyldig])


def avrundingskall(kilde: str) -> list[str]:
    return [m.group(0) for m in AVRUNDING_MOENSTER.finditer(kilde)]


def test_sjekken_fanger_avrundingskall() -> None:
    kilde = "a = round(x)\nb = s.round(2)\nc = np.rint(x)\nd = np.floor(x)\ne = math.ceil(x)\n"
    kilde += "f = rund_ikke_negativ(x)\ng = afloor(x)\n"
    assert avrundingskall(kilde) == ["round(", "round(", "rint(", "floor(", "ceil("]


def test_bare_avrunding_runder_i_domene() -> None:
    brudd = {
        str(fil.relative_to(DOMENE_MAPPE)): funn
        for fil in DOMENE_MAPPE.rglob("*.py")
        if fil.name != "avrunding.py"
        and (funn := avrundingskall(fil.read_text(encoding="utf-8")))
    }
    assert brudd == {}
