---
title: 'Story 3.2: Validering av rader med fullstendig feilliste'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_commit: '191f90dd6f5d794da8fdd2f97fcac1512ac89e7b'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Kari skal se alle feilene i fila på én gang, med radnumre hun kan slå opp i Excel. Leseren fra 3.1 gir rader, men ingen sjekker verdiene, og `Valideringsrapport` finnes ikke.

**Approach:** `domene/validering.py` leser fila med `les_csv`, sjekker hver rad etter AD-15 og samler alle feilene i fast rekkefølge. Ved feil kastes `FilAvvist` med hele lista. Pydantic-modellen `Valideringsrapport` i `domene/typer.py` og en funksjon som bygger en `avvist`-rapport av feilene, gir rapporten som 3.3 og 3.4 bruker.

## Boundaries & Constraints

**Always:**
- Meldingene skal stå ordrett som i EXPERIENCE.md og AD-15:
  - `tom_celle`: «Rad {r}: tom celle i {kolonne}», én per påkrevd celle som er tom eller mangler, i rekkefølgen `produkt_id`, `maaned`, `antall`
  - `antall_felt`: «Rad {r}: har {k} felt, men overskriften har {h}», bare når k > h
  - `maaned_format`: «Rad {r}: maaned må ha formatet ÅÅÅÅ-MM med måned 01–12»
  - `antall_ugyldig`: «Rad {r}: antall må være et heltall ≥ 0»
  - `duplikat`: «Duplikat: {produkt_id}, {maaned} (rad {første} og {r})», `rader = (første, r)`. De andre feilene har `rader = (r,)`.
- Alle sjekkene kjøres på hver rad. Feilene i en rad kommer i rekkefølgen `tom_celle`, `antall_felt`, `maaned_format`, `antall_ugyldig`, `duplikat`. Radene kommer etter radnummer. Feilene i fila som helhet fra `les_csv` kommer først.
- **Manglende kolonne og radfeil** (beslutning 2026-12-02, Mathias, alternativ B): `tegnkoding` og `skilletegn` stopper fortsatt lesingen. Ved `mangler_kolonne` sjekkes radene likevel, og feilene i fila som helhet listes først. En kolonne som mangler, gir ingen `tom_celle` og ingen formatfeil. Mangler `produkt_id` eller `maaned`, hoppes duplikatsjekken over. Den offentlige oppførselen til `les_csv` er uendret.
- Regex med `re.fullmatch` og `re.ASCII`: `antall` `^[0-9]+$`, `maaned` `^\d{4}-(0[1-9]|1[0-2])$`. Formatsjekken hoppes over for en tom celle (den har allerede `tom_celle`).
- Duplikat: nøkkelen er (`produkt_id`, `maaned`) som `str`, så `"001"` og `"1"` er ulike. Bare rader med `produkt_id` og gyldig `maaned` sjekkes. Hver ekstra rad viser til den første.
- `Valideringsrapport` har feltene fra AD-8. I en `avvist`-rapport er `advarsler = []`, `antall_produkter = 0`, `per_nivaa` er 0 for alle tre og `antall_kort_historikk = 0`.
- **Tegnsettregelen** (retro Epic 2, tiltak 1):
  - (a) Meldinger med æ, ø og å (`må`, `≥`, `–`) testes mot tekst skrevet ordrett i testen, aldri mot en konstant importert fra koden.
  - (b) Alt testes i samme prosess, uten underprosess.
  - (c) Testdata med æ, ø og å i `produkt_id` (for eksempel `Kjøttboller`) brukes i minst duplikattesten, så meldingen viser verdien uendret.
  - (d) All fil-I/O har eksplisitt `encoding=` eller bruker bytes.
- **`12,5` med begge skilletegn** (Mathias, ved godkjenning): egne tester viser at `12,5` som `antall` avvises både i en semikolonfil (`antall_ugyldig`, ikke `skilletegn`) og i en kommafil (`antall_felt`). Hele feillista sammenlignes ordrett.
- Beslutning B er ført i beslutningsloggen i `docs/research/research-plan.md`.
- R2: hver AC-test skal ha vært sett rød. Implementasjonsnotatene sier hvordan.

**Never:** Utfylling, historikknivå, `godkjent`-rapport og `pipeline.py` (Story 3.3). Ny avhengighet eller konfig (R1). Import av `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db` i `domene/`. `int()` eller `strptime` til å sjekke formatet.

## I/O & Edge-Case Matrix

| Scenario | Input (overskrift `produkt_id;maaned;antall`) | Resultat |
|---|---|---|
| UJ-2 | linje 2 og 4 `P-104;2025-03;…`, linje 5 `P-1;2025-01;12,5` | `duplikat` (2, 4), så `antall_ugyldig` (5) |
| `12,5` med komma | `P-1,2025-01,12,5` | bare `antall_felt` med k=4, h=3 |
| Tre like | linje 2, 3 og 4 med samme nøkkel | to `duplikat`: (2, 3) og (2, 4) |
| Flere feil i en rad | `;2025-13;-1;x` | `tom_celle` produkt_id, `antall_felt`, `maaned_format`, `antall_ugyldig` |
| Kort rad | `P-1;2025-01` | `tom_celle` antall |
| `"001"` og `"1"` | samme måned | ingen feil |
| Grenser | `2025-00`, `2025-1`, `٢٠٢٥-01`, `+5`, ` 5` (strip), `5.0` | `maaned_format` ×3, `antall_ugyldig`, gyldig, `antall_ugyldig` |
| Manglende kolonne og radfeil | `produkt_id;antall`, linje 5 `P-1;-1` | `mangler_kolonne` maaned, så `antall_ugyldig` (5), ingen `tom_celle` maaned |
| Gyldig fil | | `valider` returnerer samme `LestFil` som `les_csv` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/typer.py` -- `Feilkode` (`Literal`, 4 koder i dag) utvides med de fem radkodene. Her kommer også Pydantic-modellene `RapportFeil`, `Advarsel`, `PerNivaa` og `Valideringsrapport`. `RapportFeil.kode` tillater også skallkodene fra AD-8 (`kjoring`, `tidsavbrudd`, `opptatt`, `ugyldig_forespoersel`, `uventet`). `Feil`, `LestRad` og `LestFil` er frosne dataklasser og beholdes.
- `backend/src/prognos/domene/csv.py` -- `les_csv(innhold) -> LestFil` kaster `FilAvvist`. `LestRad` har verdier som `str | None` (`None` betyr at cellen mangler), `antall_felt`, og `LestFil.antall_kolonner` (h). Meldingskonstantene ligger her. Kroppen i `les_csv` (linje 55–115) flyttes til `les_csv_med_filfeil(innhold) -> tuple[LestFil, tuple[Feil, ...]]`, som bare kaster ved `tegnkoding` og `skilletegn`. `les_csv` kaller den og kaster hvis filfeil-tuppelen ikke er tom. Uten overskrift er `skilletegn` `","`, som i dag.
- `LestFil` får feltet `mangler: tuple[str, ...] = ()` med kolonnene som mangler, slik at valideringen kan skille en manglende kolonne fra en kort rad. Med standardverdi blir sammenligningene i `test_csv.py` uendret.
- `backend/src/prognos/domene/feil.py` -- `FilAvvist(feil: tuple[Feil, ...])` gjenbrukes uendret.
- `backend/src/prognos/domene/validering.py` -- ny. `valider(innhold: bytes) -> LestFil` og `avvist_rapport(feil) -> Valideringsrapport`.
- `backend/tests/domene/test_csv.py` -- 3.1-testene skal fortsatt være grønne uten endring.
- `backend/tests/domene/test_validering.py` -- ny testfil, uten DB.
- `pydantic` står allerede i `pyproject.toml` og er ikke forbudt i `domene/` (`test_importer.py`).

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/typer.py` -- utvid `Feilkode`, legg `mangler` til i `LestFil` og lag Pydantic-modellene -- AD-8.
- [x] `backend/src/prognos/domene/csv.py` -- skill ut `les_csv_med_filfeil` -- beslutning B.
- [x] `backend/src/prognos/domene/validering.py` -- lag radsjekkene, duplikatsjekken, sorteringen og `avvist_rapport` -- AD-15.
- [x] `backend/tests/domene/test_validering.py` -- test hver rad i matrisen, én test per feilkode og hver AC. Meldingene står som literaler.

**Acceptance Criteria:**
- Given `Valideringsrapport`, når `model_json_schema()` leses, så har den nøyaktig feltene og `status`-verdiene fra AD-8.
- Given en fil med flere feil, når `valider` kjøres, så kastes `FilAvvist`, og `[(f.kode, f.melding, f.rader) for f in e.feil]` er lik en liste skrevet ordrett i testen.
- Given den feilen, når `avvist_rapport(e.feil).model_dump()` kjøres, så er status `avvist`, og resten er lik en dict skrevet ordrett i testen.

## Design Notes

Rekkefølgen er en stabil sortering på (radnummer, indeks for koden) etter at feilene i fila som helhet er lagt først. Den første raden for hver duplikatnøkkel lagres i en `dict` mens radene gås gjennom i rekkefølge.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne, også `test_csv.py` og `test_importer.py`

## Implementation Notes

- `RapportFeil.kode` har typen `Rapportkode = Literal[Feilkode, Skallkode]`. En union av to `Literal` ga `anyOf` i JSON-skjemaet; den flate `Literal` gir én `enum` med alle 14 kodene.
- `les_csv_med_filfeil` returnerer `mangler_kolonne` og `ingen_datarader` som filfeil og kaster bare ved `tegnkoding` og `skilletegn`. `les_csv` kaster som før, og `test_csv.py` er uendret og grønn.
- En rad der alle cellene er tomme, hoppes over av leseren. Testen for `tom_celle` i alle tre kolonnene bruker derfor en ekstra kolonne med tekst (`;;;hei`).
- Sorteringen fra Design Notes er med, men den endrer aldri rekkefølgen: radene gås gjennom i rekkefølge, og sjekkene i en rad legges til i AD-15-rekkefølgen. Derfor kan ingen test se den feile (mutasjonen under overlevde).
- **R2 (sett rød):** hver mutasjon under ble lagt inn i koden, `uv run pytest tests/domene/test_validering.py` ble kjørt, og fila ble satt tilbake.
  - `status` uten `feilet` og `antall_kort_historikk` fjernet: `test_ac_rapportskjemaet_har_feltene_fra_ad8` rød (den siste også `test_ac_avvist_rapport`).
  - `duplikat` før `antall_ugyldig` i koderekkefølgen: `test_ac_fil_med_flere_feil_gir_hele_feillista` og `test_ac_avvist_rapport` røde.
  - `≥` byttet til `>=`, og `måned 01–12` til `maaned 01-12`: alle tester med de meldingene røde, også begge AC-testene.
  - `antall_produkter=1` i `avvist_rapport`: `test_ac_avvist_rapport` rød.
  - `tom_celle` også for manglende kolonne: begge testene for manglende kolonne røde.
  - Uten `re.ASCII`: `test_grenser` rød (`٢٠٢٥-01`).
  - Nøkkelen `produkt_id.lstrip("0")`: `test_001_og_1_er_ulike_produkter` rød.
  - `rader=(r,)` for duplikat: alle duplikattestene røde.
  - `antall_felt` ved `!=` i stedet for `>`: `test_kort_rad_gir_tom_celle_og_ikke_antall_felt` rød.
  - Sorteringen fjernet: ingen test rød (se over).
- **Rettet etter review:**
  - Slettet: `radfeil.sort(...)` og `RADKODER` (død kode, og `RADKODER.index` kunne kaste `ValueError`). Rekkefølgen følger av løkka over radene og rekkefølgen på sjekkene i `_radfeil`, og en kommentar og docstringen til `valider` sier det. Punktet om sorteringen over gjelder ikke lenger.
  - Slettet: flagget `sjekk_duplikat`, fordi en manglende kolonne allerede gir `None` i hver rad. Slettet også den overflødige `maaned is not None` foran `_gyldig_maaned(maaned)`.
  - Nye tester: `test_duplikat_sjekkes_ikke_ved_tom_produkt_id`, `test_skilletegn_stopper_lesingen`, `test_manglende_produkt_id_gir_ingen_tom_celle_og_ingen_duplikat` og `test_les_csv_med_filfeil_gir_mangler_og_filfeil`. `test_gyldig_fil_gir_samme_lestfil_som_les_csv` sammenligner nå også med en `LestFil(...)` som er skrevet ordrett.
  - R2 for de nye testene (mutasjon, `test_validering.py` og `test_csv.py` kjørt, fila satt tilbake):
    - `produkt_id and` fjernet fra duplikatsjekken: `test_duplikat_sjekkes_ikke_ved_tom_produkt_id` og `test_manglende_produkt_id_gir_ingen_tom_celle_og_ingen_duplikat` røde.
    - `tom_celle` også for en manglende kolonne: begge testene for manglende kolonne og den nye testen for manglende `produkt_id` røde.
    - Duplikatsjekk uten gyldig `maaned`: `test_duplikat_sjekkes_ikke_ved_ugyldig_maaned` og `test_manglende_kolonne_og_radfeil_listes_sammen` røde.
    - `mangler=()` i `les_csv_med_filfeil`: `test_les_csv_med_filfeil_gir_mangler_og_filfeil` og tre andre tester røde.
    - Uavgjort skilletegn kastes ikke: `test_skilletegn_stopper_lesingen` og tre tester i `test_csv.py` røde.
    - `antall_felt=len(rad) + 1`: `test_gyldig_fil_gir_samme_lestfil_som_les_csv` og 29 andre tester røde.

## Spec Change Log

## Review Triage Log

Første runde (2026-12-02). Lagene er Blind Hunter (B), Edge Case Hunter (E) og Verification Gap (V).

| # | Funn | Verdict | Evidens | Rute |
|---|---|---|---|---|
| V1 | Ingen test for at en tom `produkt_id` holdes utenfor duplikatsjekken | low | Forhåndsverifisert. Når `produkt_id and` fjernes, kommer «Duplikat: , 2025-01 …», og alle testene er fortsatt grønne. | patch |
| V2/B1 | `sjekk_duplikat` endrer aldri resultatet | low | Bekreftet. En kolonne som mangler, gir `None` i alle radene, og betingelsen etter flagget hopper allerede over dem. Rettingen er å slette flagget. | patch |
| B2/B3 | Sorteringen og `RADKODER` endrer aldri rekkefølgen. `RADKODER.index` kan kaste `ValueError`, og tuppelen er typet `str` | low | Bekreftet. Rekkefølgen følger av at radene gås gjennom i rekkefølge og av rekkefølgen på sjekkene. Ingen test kunne bli rød (R2). Rettingen er å slette begge. | patch |
| B4 | `skilletegn` er ikke testet gjennom `valider` | low | Bekreftet. Beslutning B sier at `skilletegn` stopper lesingen, men bare `tegnkoding` hadde en test. | patch |
| B5 | Ingen test for at kolonnen `produkt_id` mangler | low | Bekreftet. Matrisen dekket bare `maaned` og `antall`. | patch |
| B6 | Testen for en gyldig fil sammenligner kodens output med kodens output | low | Bekreftet. Det bryter R2 (uavhengige konstanter). Testen sammenligner nå også med en `LestFil` skrevet ordrett i testen. | patch |
| B9 | `les_csv_med_filfeil` og `LestFil.mangler` testes ikke mot verdier skrevet i testen | low | Bekreftet. `test_csv.py` er uendret og sjekker ikke `mangler`. | patch |
| B11 | `maaned is not None` er dobbelt | low | Bekreftet. `_gyldig_maaned` sjekker allerede for `None`. | patch |
| B7/E5 | `avvist_rapport(())` gir en `avvist`-rapport uten feil | low | Funnet er reelt, men `FilAvvist` kastes bare med minst én feil (`valider`, `les_csv`). Rettingen legger til en vakt. | avvist |
| B8 | Pydantic-modellene er ikke `frozen` og har ikke `extra="forbid"` | low | Ingen har bestilt innstillingen (R1). Rapporten bygges bare av kjernen. | avvist |
| B10 | Diffen mangler beslutningsloggen og sprintstatusen | false | Diffen er bevisst avgrenset til `backend/`. Raden for beslutning B står i `docs/research/research-plan.md`. | avvist |
| B12/E2/E3 | `antall` med over 18 sifre og året `0000` slipper gjennom | low | Bekreftet. Regexene står ordrett i AD-15. En retting endrer arkitekturregelen og gjelder lagringen i 3.3 og 3.4. | utsatt |
| E1 | Et skilletegn til slutt bare i dataradene gir `antall_felt` | low | Excel skriver like mange skilletegn i alle radene, også i overskriften. AD-15 og speccen sier at k > h gir `antall_felt`. | avvist |
| E4 | Radnummeret blir siste linje når en celle går over flere linjer | low | Avvist allerede i 3.1 (B2/E3). AD-15 binder `reader.line_num`. | avvist |
| E6 | Standardverdien `mangler=()` kan skjule en kolonne som mangler | low | `LestFil` lages bare i `csv.py`, og der settes `mangler` alltid. | avvist |