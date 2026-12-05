"""FR-24: kontroll mot fasiten for det støyfrie produktet (Story 4.2).

Avrundet ETS-P50 for P-125 i `uten_stoy.csv` skal ligge innenfor 5 % av
`fasit.json` → `uten_stoy` → `P-125` → `forventet` i hver av de 6 månedene.
Data, seed, fasit og generator justeres aldri for å få testen grønn (SM-C1).
"""

import json
from pathlib import Path

import prognos.konstanter
from prognos.domene.modeller import lag_prognose
from prognos.domene.pipeline import kjoer
from prognos.domene.typer import Kjoreresultat

TESTDATA = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata"
UTEN_STOY = TESTDATA / "uten_stoy.csv"
FASIT = TESTDATA / "fasit.json"
MAANEDER = ("2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-04")
GRENSE = 0.05


def test_ets_p50_innenfor_5_prosent_av_fasiten() -> None:
    forventet = json.loads(FASIT.read_text(encoding="utf-8"))["uten_stoy"]["P-125"]["forventet"]
    assert tuple(forventet) == MAANEDER

    kjoring = kjoer(UTEN_STOY.read_bytes(), "uten_stoy.csv")
    assert isinstance(kjoring, Kjoreresultat)
    (produkt,) = kjoring.produkter
    assert produkt.produkt_id == "P-125"
    assert produkt.prognosemodell == "ets"

    prognose = lag_prognose(kjoring.salg, kjoring.produkter, kjoring.siste_maaned)["P-125"]
    assert tuple(m.maaned for m in prognose) == MAANEDER

    avvik = {m.maaned: abs(m.p50 - forventet[m.maaned]) / forventet[m.maaned] for m in prognose}
    assert all(a <= GRENSE for a in avvik.values()), avvik
