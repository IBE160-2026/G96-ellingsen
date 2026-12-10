"""Story 3.2: Validering av rader med fullstendig feilliste (AD-8, AD-15).

Meldingene står ordrett her og importeres aldri fra koden (tegnsettregelen, retro Epic 2).
Alt kjøres i samme prosess, uten DB.
"""

import pytest

from prognos.domene.csv import les_csv, les_csv_med_filfeil
from prognos.domene.feil import FilAvvist
from prognos.domene.typer import LestFil, LestRad, Valideringsrapport
from prognos.domene.validering import avvist_rapport, valider

OVERSKRIFT = "produkt_id;maaned;antall\n"


def _kodet(tekst: str) -> bytes:
    return tekst.encode("utf-8")


def _feil(innhold: bytes) -> list[tuple[str, str, tuple[int, ...]]]:
    with pytest.raises(FilAvvist) as e:
        valider(innhold)
    return [(f.kode, f.melding, f.rader) for f in e.value.feil]


# --- Matrisen -----------------------------------------------------------------


def test_uj2_duplikat_og_desimal_i_semikolonfil() -> None:
    innhold = _kodet(
        OVERSKRIFT
        + "P-104;2025-03;4\n"
        + "P-104;2025-04;5\n"
        + "P-104;2025-03;6\n"
        + "P-1;2025-01;12,5\n"
    )
    assert _feil(innhold) == [
        ("duplikat", "Duplikat: P-104, 2025-03 (rad 2 og 4)", (2, 4)),
        ("antall_ugyldig", "Rad 5: antall må være et heltall ≥ 0", (5,)),
    ]


def test_desimal_med_komma_i_kommafil_gir_bare_antall_felt() -> None:
    innhold = _kodet("produkt_id,maaned,antall\nP-1,2025-01,12,5\n")
    assert _feil(innhold) == [
        ("antall_felt", "Rad 2: har 4 felt, men overskriften har 3", (2,)),
    ]


def test_tre_like_gir_to_duplikater_som_viser_til_den_foerste() -> None:
    innhold = _kodet(
        OVERSKRIFT + "Kjøttboller;2025-01;1\nKjøttboller;2025-01;2\nKjøttboller;2025-01;3\n"
    )
    assert _feil(innhold) == [
        ("duplikat", "Duplikat: Kjøttboller, 2025-01 (rad 2 og 3)", (2, 3)),
        ("duplikat", "Duplikat: Kjøttboller, 2025-01 (rad 2 og 4)", (2, 4)),
    ]


def test_flere_feil_i_en_rad_kommer_i_fast_rekkefoelge() -> None:
    innhold = _kodet(OVERSKRIFT + ";2025-13;-1;x\n")
    assert _feil(innhold) == [
        ("tom_celle", "Rad 2: tom celle i produkt_id", (2,)),
        ("antall_felt", "Rad 2: har 4 felt, men overskriften har 3", (2,)),
        ("maaned_format", "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (2,)),
        ("antall_ugyldig", "Rad 2: antall må være et heltall ≥ 0", (2,)),
    ]


def test_kort_rad_gir_tom_celle_og_ikke_antall_felt() -> None:
    innhold = _kodet(OVERSKRIFT + "P-1;2025-01\n")
    assert _feil(innhold) == [
        ("tom_celle", "Rad 2: tom celle i antall", (2,)),
    ]


def test_001_og_1_er_ulike_produkter() -> None:
    innhold = _kodet(OVERSKRIFT + "001;2025-01;3\n1;2025-01;4\n")
    lest = valider(innhold)
    assert [r.produkt_id for r in lest.rader] == ["001", "1"]


def test_grenser() -> None:
    innhold = _kodet(
        OVERSKRIFT
        + "A;2025-00;1\n"
        + "B;2025-1;1\n"
        + "C;٢٠٢٥-01;1\n"
        + "D;2025-01;+5\n"
        + "E;2025-01; 5\n"
        + "F;2025-01;5.0\n"
    )
    assert _feil(innhold) == [
        ("maaned_format", "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (2,)),
        ("maaned_format", "Rad 3: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (3,)),
        ("maaned_format", "Rad 4: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (4,)),
        ("antall_ugyldig", "Rad 5: antall må være et heltall ≥ 0", (5,)),
        ("antall_ugyldig", "Rad 7: antall må være et heltall ≥ 0", (7,)),
    ]


def test_mellomrom_rundt_antall_er_gyldig() -> None:
    lest = valider(_kodet(OVERSKRIFT + "E;2025-01; 5 \n"))
    assert lest.rader[0].antall == "5"


def test_manglende_kolonne_og_radfeil_listes_sammen() -> None:
    innhold = _kodet("produkt_id;antall\nP-1;3\nP-1;4\nP-2;5\nP-1;-1\n")
    assert _feil(innhold) == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: maaned", ()),
        ("antall_ugyldig", "Rad 5: antall må være et heltall ≥ 0", (5,)),
    ]


def test_manglende_antall_gir_ikke_tom_celle_men_duplikat_sjekkes() -> None:
    innhold = _kodet("produkt_id;maaned\nKjøttboller;2025-01\nKjøttboller;2025-01\n")
    assert _feil(innhold) == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: antall", ()),
        ("duplikat", "Duplikat: Kjøttboller, 2025-01 (rad 2 og 3)", (2, 3)),
    ]


def test_gyldig_fil_gir_samme_lestfil_som_les_csv() -> None:
    innhold = _kodet(OVERSKRIFT + "Kjøttboller;2025-01;3\n\nKjøttboller;2025-02;0\n")
    lest = valider(innhold)
    assert lest == les_csv(innhold)
    assert lest == LestFil(
        skilletegn=";",
        antall_kolonner=3,
        rader=(
            LestRad(2, "Kjøttboller", "2025-01", "3", 3),
            LestRad(4, "Kjøttboller", "2025-02", "0", 3),
        ),
        mangler=(),
    )


def test_manglende_produkt_id_gir_ingen_tom_celle_og_ingen_duplikat() -> None:
    innhold = _kodet("maaned;antall\n2025-01;1\n2025-01;2\n2025-13;3\n2025-02;x\n")
    assert _feil(innhold) == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: produkt_id", ()),
        ("maaned_format", "Rad 4: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (4,)),
        ("antall_ugyldig", "Rad 5: antall må være et heltall ≥ 0", (5,)),
    ]


def test_les_csv_med_filfeil_gir_mangler_og_filfeil() -> None:
    lest, filfeil = les_csv_med_filfeil(b"produkt_id;antall\nP-1;3\n")
    assert lest.mangler == ("maaned",)
    assert [(f.kode, f.melding, f.rader) for f in filfeil] == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: maaned", ()),
    ]


# --- Én test per feilkode -------------------------------------------------------


def test_tom_celle_for_hver_kolonne_i_rekkefoelge() -> None:
    # En rad der alle cellene er tomme, hoppes over, så en ekstra kolonne har tekst.
    assert _feil(_kodet("produkt_id;maaned;antall;notat\n ; ; ;hei\n")) == [
        ("tom_celle", "Rad 2: tom celle i produkt_id", (2,)),
        ("tom_celle", "Rad 2: tom celle i maaned", (2,)),
        ("tom_celle", "Rad 2: tom celle i antall", (2,)),
    ]


def test_antall_felt() -> None:
    assert _feil(_kodet(OVERSKRIFT + "P-1;2025-01;3;ekstra\n")) == [
        ("antall_felt", "Rad 2: har 4 felt, men overskriften har 3", (2,)),
    ]


def test_maaned_format() -> None:
    assert _feil(_kodet(OVERSKRIFT + "P-1;2025-13;3\n")) == [
        ("maaned_format", "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (2,)),
    ]


def test_antall_ugyldig() -> None:
    assert _feil(_kodet(OVERSKRIFT + "P-1;2025-01;tre\n")) == [
        ("antall_ugyldig", "Rad 2: antall må være et heltall ≥ 0", (2,)),
    ]


def test_duplikat_viser_produkt_id_med_aeoeaa_uendret() -> None:
    assert _feil(_kodet(OVERSKRIFT + "Kjøttboller;2025-03;1\n\nKjøttboller;2025-03;2\n")) == [
        ("duplikat", "Duplikat: Kjøttboller, 2025-03 (rad 2 og 4)", (2, 4)),
    ]


def test_duplikat_sjekkes_ikke_ved_ugyldig_maaned() -> None:
    assert _feil(_kodet(OVERSKRIFT + "P-1;2025-13;1\nP-1;2025-13;2\n")) == [
        ("maaned_format", "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (2,)),
        ("maaned_format", "Rad 3: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (3,)),
    ]


def test_duplikat_sjekkes_ikke_ved_tom_produkt_id() -> None:
    assert _feil(_kodet(OVERSKRIFT + ";2025-01;1\n;2025-01;2\n")) == [
        ("tom_celle", "Rad 2: tom celle i produkt_id", (2,)),
        ("tom_celle", "Rad 3: tom celle i produkt_id", (3,)),
    ]


def test_skilletegn_stopper_lesingen() -> None:
    assert _feil(_kodet("produkt_id,maaned;antall\nP-1;2025-13;-1\n")) == [
        (
            "skilletegn",
            (
                "Fant ikke kolonnene produkt_id, maaned og antall med komma eller semikolon"
                " som skilletegn"
            ),
            (),
        ),
    ]


def test_filfeil_uten_rader_er_uendret() -> None:
    assert _feil(b"") == [
        ("mangler_kolonne", "Mangler påkrevd kolonne: produkt_id", ()),
        ("mangler_kolonne", "Mangler påkrevd kolonne: maaned", ()),
        ("mangler_kolonne", "Mangler påkrevd kolonne: antall", ()),
        ("ingen_datarader", "Filen har ingen datarader", ()),
    ]


def test_tegnkoding_stopper_lesingen() -> None:
    assert _feil("produkt_id;maaned;antall\nKjøttboller;2025-01;-1\n".encode("cp1252")) == [
        (
            "tegnkoding",
            "Filen er ikke lagret som UTF-8. Lagre den som «CSV UTF-8» i Excel og prøv igjen.",
            (),
        ),
    ]


# --- Akseptkriteriene -----------------------------------------------------------


def test_ac_rapportskjemaet_har_feltene_fra_ad8() -> None:
    skjema = Valideringsrapport.model_json_schema()
    egenskaper = skjema["properties"]
    assert set(egenskaper) == {
        "status",
        "feil",
        "advarsler",
        "antall_produkter",
        "per_nivaa",
        "antall_kort_historikk",
    }
    assert set(skjema["required"]) == set(egenskaper)
    assert egenskaper["status"]["enum"] == ["godkjent", "avvist", "feilet"]
    defs = skjema["$defs"]
    assert set(defs["RapportFeil"]["properties"]) == {"kode", "melding", "rader"}
    assert set(defs["Advarsel"]["properties"]) == {"produkt_id", "maaneder", "melding"}
    assert set(defs["PerNivaa"]["properties"]) == {"ingen", "sesongnaiv", "ets"}
    assert set(defs["RapportFeil"]["properties"]["kode"]["enum"]) == {
        "tegnkoding",
        "skilletegn",
        "mangler_kolonne",
        "ingen_datarader",
        "tom_celle",
        "antall_felt",
        "maaned_format",
        "antall_ugyldig",
        "duplikat",
        "fil_for_stor",
        "kjoring",
        "tidsavbrudd",
        "opptatt",
        "ugyldig_forespoersel",
        "uventet",
    }


FIL_MED_FLERE_FEIL = (
    "produkt_id;maaned;antall\n"
    "Kjøttboller;2025-03;4\n"
    ";2025-1;5\n"
    "Kjøttboller;2025-03;12,5\n"
    "P-2;2025-04;1;x\n"
)


def test_ac_fil_med_flere_feil_gir_hele_feillista() -> None:
    with pytest.raises(FilAvvist) as e:
        valider(_kodet(FIL_MED_FLERE_FEIL))
    assert [(f.kode, f.melding, f.rader) for f in e.value.feil] == [
        ("tom_celle", "Rad 3: tom celle i produkt_id", (3,)),
        ("maaned_format", "Rad 3: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (3,)),
        ("antall_ugyldig", "Rad 4: antall må være et heltall ≥ 0", (4,)),
        ("duplikat", "Duplikat: Kjøttboller, 2025-03 (rad 2 og 4)", (2, 4)),
        ("antall_felt", "Rad 5: har 4 felt, men overskriften har 3", (5,)),
    ]


def test_ac_avvist_rapport() -> None:
    with pytest.raises(FilAvvist) as e:
        valider(_kodet(FIL_MED_FLERE_FEIL))
    assert avvist_rapport(e.value.feil).model_dump() == {
        "status": "avvist",
        "feil": [
            {"kode": "tom_celle", "melding": "Rad 3: tom celle i produkt_id", "rader": [3]},
            {
                "kode": "maaned_format",
                "melding": "Rad 3: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12",
                "rader": [3],
            },
            {
                "kode": "antall_ugyldig",
                "melding": "Rad 4: antall må være et heltall ≥ 0",
                "rader": [4],
            },
            {
                "kode": "duplikat",
                "melding": "Duplikat: Kjøttboller, 2025-03 (rad 2 og 4)",
                "rader": [2, 4],
            },
            {
                "kode": "antall_felt",
                "melding": "Rad 5: har 4 felt, men overskriften har 3",
                "rader": [5],
            },
        ],
        "advarsler": [],
        "antall_produkter": 0,
        "per_nivaa": {"ingen": 0, "sesongnaiv": 0, "ets": 0},
        "antall_kort_historikk": 0,
    }


# --- Story 3.4: høyst 9 sifre i antall og år fra 1900 (beslutningsloggen 2026-12-02) ---


def test_antall_med_9_sifre_er_gyldig() -> None:
    lest = valider(_kodet(OVERSKRIFT + "P-1;2025-01;999999999\nP-2;2025-01;000000001\n"))
    assert [r.antall for r in lest.rader] == ["999999999", "000000001"]


def test_antall_med_10_sifre_gir_radfeil_ogsaa_med_nuller_foran() -> None:
    innhold = _kodet(OVERSKRIFT + "P-1;2025-01;1000000000\nP-2;2025-01;0000000001\n")
    assert _feil(innhold) == [
        ("antall_ugyldig", "Rad 2: antall kan ha høyst 9 sifre", (2,)),
        ("antall_ugyldig", "Rad 3: antall kan ha høyst 9 sifre", (3,)),
    ]


def test_antall_med_over_4300_sifre_gir_radfeil_og_ikke_krasj() -> None:
    innhold = _kodet(OVERSKRIFT + "P-1;2025-01;" + "9" * 5000 + "\n")
    assert _feil(innhold) == [
        ("antall_ugyldig", "Rad 2: antall kan ha høyst 9 sifre", (2,)),
    ]


def test_aar_1900_er_gyldig() -> None:
    lest = valider(_kodet(OVERSKRIFT + "P-1;1900-01;3\n"))
    assert [r.maaned for r in lest.rader] == ["1900-01"]


def test_aar_foer_1900_gir_radfeil() -> None:
    innhold = _kodet(OVERSKRIFT + "P-1;1899-12;3\nP-2;0000-01;3\n")
    assert _feil(innhold) == [
        ("maaned_format", "Rad 2: året i maaned må være 1900 eller senere", (2,)),
        ("maaned_format", "Rad 3: året i maaned må være 1900 eller senere", (3,)),
    ]


def test_aar_og_sifre_i_samme_rad_kommer_i_rekkefoelgen_fra_ad15() -> None:
    innhold = _kodet(OVERSKRIFT + "P-1;1899-12;1000000000\n")
    assert _feil(innhold) == [
        ("maaned_format", "Rad 2: året i maaned må være 1900 eller senere", (2,)),
        ("antall_ugyldig", "Rad 2: antall kan ha høyst 9 sifre", (2,)),
    ]


def test_formatfeil_gir_bare_formatmeldingen() -> None:
    # De nye reglene sjekkes bare når regexen er oppfylt.
    innhold = _kodet(OVERSKRIFT + "P-1;1899-13;-1000000000\n")
    assert _feil(innhold) == [
        ("maaned_format", "Rad 2: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12", (2,)),
        ("antall_ugyldig", "Rad 2: antall må være et heltall ≥ 0", (2,)),
    ]
