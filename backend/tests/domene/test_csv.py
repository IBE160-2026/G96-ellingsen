"""Story 3.1: CSV-leser med gjenkjenning av skilletegn (AD-15).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen, retro Epic 2).
"""

import csv as stdlib_csv
import inspect
from pathlib import Path

import pytest

import prognos.domene.csv as csv_modul
from prognos.domene.csv import les_csv
from prognos.domene.feil import DomeneFeil, FilAvvist
from prognos.domene.typer import LestFil, LestRad

BOM = b"\xef\xbb\xbf"

TOM_FIL = [
    ("mangler_kolonne", "Mangler påkrevd kolonne: produkt_id", ()),
    ("mangler_kolonne", "Mangler påkrevd kolonne: maaned", ()),
    ("mangler_kolonne", "Mangler påkrevd kolonne: antall", ()),
    ("ingen_datarader", "Filen har ingen datarader", ()),
]


def _kodet(tekst: str) -> bytes:
    return tekst.encode("utf-8")


def _feil(innhold: bytes) -> list[tuple[str, str, tuple[int, ...]]]:
    with pytest.raises(FilAvvist) as e:
        les_csv(innhold)
    assert isinstance(e.value, DomeneFeil)
    return [(f.kode, f.melding, f.rader) for f in e.value.feil]


# --- Matrisen -----------------------------------------------------------------


def test_semikolon_med_bom() -> None:
    lest = les_csv(BOM + _kodet("produkt_id;maaned;antall\nKjøttboller;2025-01;3"))
    assert lest == LestFil(
        skilletegn=";",
        antall_kolonner=3,
        rader=(LestRad(2, "Kjøttboller", "2025-01", "3", 3),),
    )


def test_komma_uten_bom_gir_samme_rader() -> None:
    lest = les_csv(_kodet("produkt_id,maaned,antall\nKjøttboller,2025-01,3"))
    assert lest.skilletegn == ","
    assert lest.rader == (LestRad(2, "Kjøttboller", "2025-01", "3", 3),)


def test_ekstra_kolonner_foer_og_etter() -> None:
    lest = les_csv(_kodet("notat,antall,produkt_id,x,maaned\nhei,7,A1,y,2025-02\n"))
    assert lest.antall_kolonner == 5
    assert lest.rader == (LestRad(2, "A1", "2025-02", "7", 5),)


def test_tom_linje_midt_i_fila_telles() -> None:
    lest = les_csv(_kodet("produkt_id;maaned;antall\nA1;2025-01;3\n\nA1;2025-02;4\n"))
    assert [r.radnummer for r in lest.rader] == [2, 4]


def test_tomme_celler_hoppes_over_men_annet_skilletegn_er_en_verdi() -> None:
    lest = les_csv(_kodet("\nprodukt_id,maaned,antall\n,,\nA1,2025-01,3\n ; \n"))
    assert lest.rader == (
        LestRad(4, "A1", "2025-01", "3", 3),
        LestRad(5, ";", None, None, 1),
    )


def test_semikolonlinje_foer_overskriften_i_kommafil_hoppes_over() -> None:
    lest = les_csv(_kodet(";;\nprodukt_id,maaned,antall\nA1,2025-01,3\n"))
    assert lest == LestFil(",", 3, (LestRad(3, "A1", "2025-01", "3", 3),))


def test_skilletegn_i_sitert_celle_semikolon() -> None:
    lest = les_csv(_kodet('produkt_id;maaned;antall\n"Kjøttboller; store";2025-01;3\n'))
    assert lest.rader == (LestRad(2, "Kjøttboller; store", "2025-01", "3", 3),)


def test_skilletegn_i_sitert_celle_komma() -> None:
    lest = les_csv(_kodet('produkt_id,maaned,antall\n"Kjøttboller, store",2025-01,3\n'))
    assert lest.rader == (LestRad(2, "Kjøttboller, store", "2025-01", "3", 3),)


def test_overskrift_med_mellomrom_rundt_alle_celler() -> None:
    lest = les_csv(_kodet(" produkt_id ; maaned ; antall \nA1;2025-01;3\n"))
    assert lest.skilletegn == ";"
    assert lest.rader == (LestRad(2, "A1", "2025-01", "3", 3),)


def test_overskrift_som_siste_linje_uten_linjeskift() -> None:
    assert _feil(_kodet("produkt_id;maaned;antall")) == [
        ("ingen_datarader", "Filen har ingen datarader", ()),
    ]


def test_data_uten_overskrift_gir_skilletegn() -> None:
    assert _feil(_kodet("A1;2025-01;3\nB1;2025-01;4")) == [
        (
            "skilletegn",
            "Fant ikke kolonnene produkt_id, maaned og antall med komma eller semikolon som skilletegn",
            (),
        )
    ]


def test_str_av_unntaket_er_meldingene_skilt_med_semikolon() -> None:
    with pytest.raises(FilAvvist) as e:
        les_csv(_kodet("produkt_id;Antall\n"))
    assert str(e.value) == (
        "Mangler påkrevd kolonne: maaned; Mangler påkrevd kolonne: antall; Filen har ingen datarader"
    )


def test_kort_rad() -> None:
    lest = les_csv(_kodet("produkt_id;maaned;antall\nA1;2025-01\n"))
    assert lest.rader == (LestRad(2, "A1", "2025-01", None, 2),)


def test_verdier_strippes_og_er_tekst() -> None:
    lest = les_csv(_kodet("produkt_id ; maaned ;antall\n 001 ; 2025-01 ; 3 \n"))
    assert lest.rader == (LestRad(2, "001", "2025-01", "3", 3),)


def test_foerste_like_kolonnenavn_gjelder() -> None:
    lest = les_csv(_kodet("produkt_id,maaned,antall,antall\nA1,2025-01,3,9\n"))
    assert lest.rader[0].antall == "3"


def test_cp1252_gir_tegnkoding() -> None:
    innhold = b"produkt_id;maaned;antall\n" + "Kjøttboller".encode("cp1252") + b";2025-01;3\n"
    assert _feil(innhold) == [
        (
            "tegnkoding",
            "Filen er ikke lagret som UTF-8. Lagre den som «CSV UTF-8» i Excel og prøv igjen.",
            (),
        )
    ]


@pytest.mark.parametrize("overskrift", ["produkt_id,maaned;antall", "a;b"])
def test_uavgjort_eller_ingen_treff_gir_skilletegn(overskrift: str) -> None:
    assert _feil(_kodet(overskrift + "\nA1,2025-01,3\n")) == [
        (
            "skilletegn",
            "Fant ikke kolonnene produkt_id, maaned og antall med komma eller semikolon som skilletegn",
            (),
        )
    ]


@pytest.mark.parametrize("innhold", [b"", BOM, b"\n\n;;\n", b"\r\n , \r\n"])
def test_tom_fil(innhold: bytes) -> None:
    assert _feil(innhold) == TOM_FIL


def test_manglende_kolonne() -> None:
    assert _feil(_kodet("produkt_id;antall\nA1;3\n")) == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: maaned", ()),
    ]


def test_bare_overskrift_og_tomme_linjer() -> None:
    assert _feil(_kodet("\nprodukt_id;maaned;antall\n\n;;\n\n")) == [
        ("ingen_datarader", "Filen har ingen datarader", ()),
    ]


def test_manglende_kolonne_og_ingen_data() -> None:
    assert _feil(_kodet("produkt_id;Antall\n")) == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: maaned", ()),
        ("mangler_kolonne", "Mangler påkrevd kolonne: antall", ()),
        ("ingen_datarader", "Filen har ingen datarader", ()),
    ]


# --- Akseptkriteriene ----------------------------------------------------------

INNHOLD = "produkt_id;maaned;antall;notat\nKjøttboller;2025-01;3;æøå\n\nRømme;2025-02;0;\r\n"


def test_ac_bom_gir_lik_lestfil() -> None:
    uten = les_csv(_kodet(INNHOLD))
    med = les_csv(BOM + _kodet(INNHOLD))
    assert med == uten
    assert med.rader[0].produkt_id == "Kjøttboller"


def test_ac_komma_og_semikolon_gir_like_rader() -> None:
    semikolon = les_csv(_kodet(INNHOLD))
    komma = les_csv(_kodet(INNHOLD.replace(";", ",")))
    assert (semikolon.skilletegn, komma.skilletegn) == (";", ",")
    assert komma.rader == semikolon.rader
    assert [r.radnummer for r in komma.rader] == [2, 4]


def test_ac_kildekoden_bruker_ikke_pandas_eller_sniffer() -> None:
    kilde = Path(inspect.getfile(csv_modul)).read_text(encoding="utf-8")
    assert "pandas" not in kilde
    assert "Sniffer" not in kilde


def test_ac_modulen_bruker_stdlibs_csv_reader(monkeypatch: pytest.MonkeyPatch) -> None:
    assert csv_modul.csv is stdlib_csv
    assert Path(stdlib_csv.__file__).parent != Path(inspect.getfile(csv_modul)).parent

    kall: list[str] = []
    ekte_reader = stdlib_csv.reader

    def spion(*args, **kwargs):  # type: ignore[no-untyped-def]
        kall.append(kwargs["delimiter"])
        return ekte_reader(*args, **kwargs)

    monkeypatch.setattr(stdlib_csv, "reader", spion)
    les_csv(_kodet("produkt_id;maaned;antall\nA1;2025-01;3\n"))
    assert set(kall) == {",", ";"}
    assert len(kall) == 3
    assert kall[-1] == ";"
