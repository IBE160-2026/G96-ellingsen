"""Story 5.5: gjenbruket av kjernekjøringen er av for testene som trenger den ekte
kjøringen, og på for vanlige tester (beslutning 2026-12-08, valg 1B).

`EKTE` hentes ved import, før noen fikstur har byttet ut `pipeline.kjoer`.
"""

from pathlib import Path

import pytest

import prognos.konstanter
from prognos.domene import pipeline
from prognos.domene.pipeline import kjoer as EKTE
from prognos.domene.typer import Kjoreresultat

SYNTETISK = Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / "syntetisk.csv"

# Testene som er avhengige av den ekte kjøringen: spioner, feilinjeksjon,
# serverfrist og lås, og F13. Navnet uten parametre.
AVHENGIGE: dict[str, list[str]] = {
    "test_opplasting.py": [
        "test_kjoringfeil_gir_500_kjoring_og_ingen_rader",
        "test_ikke_endelig_wape_gir_500_kjoring_og_ingen_rader",
        "test_ikke_endelig_metrikk_gir_500_kjoring_og_ingen_rader",
        "test_ikke_endelig_total_gir_500_kjoring",
        "test_uventet_unntak_gir_500_uventet_logget_og_ingen_rader",
        "test_skriving_som_feiler_midt_i_ruller_tilbake_alt",
        "test_stakken_logges_til_stdout",
    ],
    "test_prognose_api.py": [
        "test_kjoringfeil_i_prognosen_gir_500_og_ingen_rader",
        "test_unntak_fra_statsforecast_gir_kjoring_med_stakk",
        "test_f13_komma_og_semikolon_gir_samme_prognose",
        "test_feil_ved_skriving_av_prognosen_ruller_tilbake_alt",
    ],
    "test_backtest_api.py": [
        "test_unntak_fra_cross_validation_gir_500_kjoring_og_ingen_rader",
    ],
    "test_gjenaapning.py": [
        "test_ac_lesing_kjoerer_ikke_pipelinen",
        "test_ac_komma_og_semikolon_gir_samme_svar",
    ],
    "test_seed.py": [
        "test_feilet_seeding_stopper_oppstarten",
        "test_seedingen_venter_paa_laasen",
    ],
    "test_filstoerrelse.py": [
        "test_noeyaktig_grensen_godtas",
        "test_ac_grensen_pluss_1_gir_413_uten_pipelinen",
        "test_ac_ruten_leser_hoeyst_grensen_pluss_1",
        "test_for_stor_fil_mens_laasen_er_tatt_gir_413",
    ],
}
# Hele modulen er merket (`pytestmark`): låsen og serverfristen, og svartiden (NFR-7).
HELE_MODULER = ["test_samtidighet.py", "test_svartid.py"]


@pytest.mark.ekte_kjoering
def test_gjenbruket_er_av_med_markoeren() -> None:
    assert pipeline.kjoer is EKTE


def test_gjenbruket_er_paa_uten_markoeren() -> None:
    assert pipeline.kjoer is not EKTE
    innhold = SYNTETISK.read_bytes()
    a = pipeline.kjoer(innhold, "a.csv")
    b = pipeline.kjoer(innhold, "b.csv")
    assert isinstance(a, Kjoreresultat) and isinstance(b, Kjoreresultat)
    # Ny dypkopi ved hver retur, med filnavnet fra kallet.
    assert a is not b
    assert a.produkter is not b.produkter
    assert (a.filnavn, b.filnavn) == ("a.csv", "b.csv")
    assert a.produkter == b.produkter
    assert a.sammendrag == b.sammendrag


def test_de_avhengige_testene_har_markoeren(request: pytest.FixtureRequest) -> None:
    per_fil: dict[str, list[pytest.Item]] = {}
    for item in request.session.items:
        per_fil.setdefault(item.path.name, []).append(item)

    sjekket = 0
    for fil, navn in AVHENGIGE.items():
        if fil not in per_fil:
            continue  # Modulen er ikke samlet inn i denne kjøringen.
        for n in navn:
            treff = [i for i in per_fil[fil] if i.name.split("[")[0] == n]
            assert treff, f"{fil}::{n} finnes ikke lenger"
            for i in treff:
                assert i.get_closest_marker("ekte_kjoering") is not None, i.nodeid
                sjekket += 1
    for fil in HELE_MODULER:
        for i in per_fil.get(fil, []):
            assert i.get_closest_marker("ekte_kjoering") is not None, i.nodeid
            sjekket += 1
    if sjekket == 0:
        pytest.skip("Ingen av de avhengige modulene er samlet inn i denne kjøringen.")
