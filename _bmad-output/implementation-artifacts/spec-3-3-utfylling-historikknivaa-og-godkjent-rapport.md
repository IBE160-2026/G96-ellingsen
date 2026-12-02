---
title: 'Story 3.3: Utfylling, historikknivå og godkjent rapport'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_commit: '0ae0de7d6f12be066d72d04935c3c27d2a19d130'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Valideringen fra 3.2 slipper gyldige filer gjennom, men ingen fyller hull i historikken, setter historikknivå eller bygger en `godkjent`-rapport. Kari vet ikke hvilke tall som er fylt inn, eller hvilke produkter som har for kort historikk.

**Approach:** Fire nye rene moduler i `domene/`. `utfylling.py` fyller manglende måneder med 0 og lager advarslene. `nivaa.py` eier grensene fra AD-6. `rangering.py` setter `rang` når ingen produkter har WAPE. `pipeline.py` kobler `valider` → utfylling → nivå → rang og returnerer en `avvist`-rapport eller et `Kjoreresultat` med status `godkjent`.

## Boundaries & Constraints

**Always:**
- `siste_maaned` er den største `maaned` i fila. Hvert produkt fylles fra sin første måned til og med `siste_maaned` med `antall = 0` og `utfylt = True`. Leste rader har `utfylt = False`.
- Advarselen står ordrett som i EXPERIENCE.md: «{produkt_id}: {n} måned fylt inn med 0 ({ÅÅÅÅ-MM})» når n = 1, og «… {n} måneder fylt inn med 0 (2025-03, 2025-07)» ellers. Månedene skilles med «, ». Én advarsel per produkt med utfylte måneder. Advarslene sorteres på `produkt_id` og månedene stigende.
- `historikklengde` telles med begge endepunktene, fra første måned til og med `siste_maaned`. `nivaa.py` er eneste kilde for 12, 18, 24 og 30 og gir (`historikknivaa`, `prognosemodell`, `backtest_nivaa`) etter tabellen i AD-6. `flagg_kort_historikk` = nivå ∈ {`ingen`, `sesongnaiv`}.
- Uten WAPE: `liste_wape = None`, `flagg_ets_taper = False`, `dommer = None`. `rang` = 1…N, flaggede først og deretter uflaggede, og innenfor gruppene etter `produkt_id` med `str`-sammenligning (`"P-10" < "P-9"`).
- `sammendrag` = `{total_wape: {sesongnaiv: None, ets: None}, total_dekning: {sesongnaiv: None, ets: None}, n: 0, m: 0}`. Formen er den samme som i Structural Seed, og bare verdiene per modell er `null`, slik review-adversarial sier for |S| = 0.
- Rapporten `godkjent` har `feil = []`, `antall_produkter`, `per_nivaa` og `antall_kort_historikk` = `ingen + sesongnaiv`.
- Produkter og salg sorteres på `produkt_id` (og `maaned`). Samme input gir et identisk `Kjoreresultat` (AD-1).
- Tegnsettregelen: meldinger med «måned» og «måneder» testes mot literaler i testen, og minst én advarselstest bruker `Kjøttboller`. Alt kjøres i samme prosess, og fil-I/O har `encoding=` eller bruker bytes.
- R2: hver AC-test skal ha vært sett rød.
- **Begge endepunktene, test gjennom pipelinen** (Mathias, ved godkjenning, PRD §11.2): en egen test viser at et produkt fra 2025-11 til 2026-10 får `historikklengde` 12 og nivå `sesongnaiv`, og at et produkt fra 2025-12 til 2026-10 får 11 og `ingen`. Verdiene står som literaler i testen.

**Never:** Prognose, backtest, WAPE eller sortering på WAPE (Epic 4 og 5). DB, API eller `innlasting.py` (3.4). Grensene i `konstanter.py` eller i flere moduler. Endring av `testdata/`. Ny avhengighet eller konfig (R1).

## I/O & Edge-Case Matrix

| Scenario | Input | Resultat |
|---|---|---|
| Ett hull | A: 2025-01, 2025-03 (siste) | 2025-02 utfylt, «A: 1 måned fylt inn med 0 (2025-02)» |
| Mangler slutten | A til 2025-03, B til 2025-06 | A får 04–06 utfylt, «A: 3 måneder …» |
| Ingen hull | `syntetisk.csv` | `advarsler = []`, `per_nivaa` {1, 2, 21}, 24 produkter, kort historikk 3 |
| Grenser | lengde 11/12, 17/18, 23/24, 29/30 | tabellen i AD-6 for alle tre feltene |
| Lengde | 2024-11 til 2026-10 | 24 |
| Én måned | første måned = `siste_maaned` | lengde 1, `ingen` |
| Avvist | fil med feil | `Valideringsrapport` lik `avvist_rapport(e.feil)` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/validering.py` -- `valider(innhold) -> LestFil` kaster `FilAvvist`, og `avvist_rapport(feil)`. Gjenbrukes uendret. Verdiene i `LestRad` er `str` som allerede er validert med regex, så `int()` er trygt her.
- `backend/src/prognos/domene/typer.py` -- `Valideringsrapport`, `Advarsel` og `PerNivaa` finnes. Her legges `Literal`-typene `Historikknivaa`, `Prognosemodell` og `BacktestNivaa`, de frosne dataklassene `Salg(produkt_id, maaned, antall, utfylt)`, `Produkt(produkt_id, historikklengde, historikknivaa, prognosemodell, backtest_nivaa, dommer, flagg_kort_historikk, flagg_ets_taper, liste_wape, rang)` og `Kjoreresultat(filnavn, skilletegn, siste_maaned, salg, produkter, rapport, sammendrag)`, samt Pydantic-modellene `ModellVerdier` og `Sammendrag`.
- `backend/src/prognos/domene/{utfylling,nivaa,rangering,pipeline}.py` -- nye. Pipelinen heter `kjoer(innhold: bytes, filnavn: str) -> Kjoreresultat | Valideringsrapport`.
- `testdata/syntetisk.csv` -- 24 produkter uten hull, `siste_maaned` 2026-10, med lengdene 8, 15, 20, 26 og 36×20. Testen leser den med `read_bytes()` fra `Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata"`, og fasiten skrives som literaler.
- `backend/tests/domene/test_importer.py` -- dekker de nye modulene automatisk.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/typer.py` -- legg til typene og modellene over -- AD-3, AD-4, AD-7.
- [x] `backend/src/prognos/domene/nivaa.py` -- `historikklengde(foerste, siste)` og `klassifiser(lengde)` -- AD-6.
- [x] `backend/src/prognos/domene/utfylling.py` -- `fyll_ut(rader, siste_maaned) -> (salg, advarsler)` -- F14.
- [x] `backend/src/prognos/domene/rangering.py` -- sett `rang` uten WAPE -- FR-19 (delvis).
- [x] `backend/src/prognos/domene/pipeline.py` -- `kjoer` -- AD-1, AD-8.
- [x] `backend/tests/domene/test_{nivaa,utfylling,rangering,pipeline}.py` -- dekker matrisen og testene i epics.md for 3.3.

**Acceptance Criteria:**
- Given 8 produkter med lengdene 11, 12, 17, 18, 23, 24, 29 og 30, når pipelinen kjører, så er (`historikknivaa`, `prognosemodell`, `backtest_nivaa`, `flagg_kort_historikk`) lik en tabell skrevet ordrett i testen.
- Given `syntetisk.csv`, når `kjoer` kjører, så er `rapport.model_dump()` lik en dict skrevet ordrett i testen (`godkjent`, 24, {1, 2, 21}, 3, `[]`, `[]`).
- Given produktene `P-9` (uflagget), `P-10` (uflagget), `P-2` (flagget) og `P-11` (flagget), når rang settes, så er rekkefølgen `P-11`, `P-2`, `P-10`, `P-9`.
- Given samme bytes to ganger, når `kjoer` kjører, så er resultatene like (`==`).

## Design Notes

Månedene regnes som et heltall `aar * 12 + (maaned - 1)`. Da blir lengden `siste - foerste + 1`, og utfyllingen er et `range` uten `datetime`.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne, også `test_importer.py`

## Implementation Notes

- Månedsregningen (`maanedsindeks`, `maaned_fra_indeks`) ligger i `utfylling.py`, og `nivaa.py` importerer den. Det gir ingen femte modul.
- `nivaa.py` har også `kort_historikk(nivaa)`, slik at regelen for `flagg_kort_historikk` står ett sted.
- `typer.py` har i tillegg `Dommer = Literal[...]` med verdiene fra AD-7, slik at `Produkt.dommer` er typet. Alle produktene får `None` i denne storyen.
- `rangering.sett_rang` kaster `ValueError` hvis et produkt har `liste_wape`. Da kan ikke rangen uten WAPE brukes ved et uhell i Epic 5.
- `sett_rang` returnerer produktene sortert på `produkt_id` (AD-1), og `rang` gir visningsrekkefølgen.
- R2: alle AC-testene er sett røde ved midlertidige mutasjoner (grensene 12 og 30, lengde uten +1, flagget mengde, rang med `int`-sammenligning og omvendte grupper, utfylling bare til produktets siste måned, entall/flertall, skilletegnet «, », `sammendrag`, `antall_kort_historikk`, `per_nivaa` og et ikke-deterministisk felt). Koden ble satt tilbake etterpå.

- **Rettet etter review:** docstring på `kjoer`, `Produkt` og `Sammendrag` (`m` = |S|, `n` = antall i S med `dommer = ets_slaar`). `test_wape_avvises_til_epic_5` har fått `match="Epic 5"`. Den nye testen `test_ets_taper_alene_gir_flagget` er sett rød når `or produkt.flagg_ets_taper` fjernes fra `_flagget` (R2). Hele suiten i PowerShell: 154 grønne.

## Spec Change Log

## Review Triage Log

Første runde (2026-12-02). Lagene er Blind Hunter (B), Edge Case Hunter (E) og Verification Gap (V).

| # | Funn | Verdict | Evidens | Rute |
|---|---|---|---|---|
| V1/B8 | `flagg_ets_taper` alene er ikke testet som flagget i `sett_rang` | low | Forhåndsverifisert. Uten `or produkt.flagg_ets_taper` i `_flagget` er alle testene fortsatt grønne. | patch |
| B3 | `kjoer` mangler docstring | low | Bekreftet. Den er det offentlige inngangspunktet, og de andre nye funksjonene har docstring. | patch |
| B11 | `Sammendrag` og `Produkt` mangler docstring, og hva `n` og `m` betyr, står ingen steder | low | Bekreftet. Dette er kontrakten som 3.4 og Epic 5 bygger på. Kommentaren om storyen i modul-docstringen er ufarlig. | patch |
| B7 | `test_wape_avvises_til_epic_5` godtar hvilken som helst `ValueError` | low | Bekreftet. Testen har ingen `match=`. | patch |
| E1/E7 | `antall` med over 4300 sifre gir `ValueError` i `int()` i stedet for en `avvist`-rapport | low | Reprodusert med 5000 sifre. Ingen møter det i vanlig bruk, og 3.4 gjør uventede unntak om til `feilet` uten lagring (AD-2). En retting krever en ny avvisningsmelding eller en endring i AD-15. Utsatt punkt i `deferred-work.md` (Story 3.2, «Regexene i AD-15 godtar `antall` med vilkårlig mange sifre») dekker det allerede og står åpent til 3.4. | avvist |
| E2 | `fyll_ut` med `siste_maaned` før et produkts måneder mister rader | false | `kjoer` sender alltid `max` av alle månedene, så tilfellet kan ikke nås. | avvist |
| E3/E4 | `historikklengde` med `foerste > siste`, og `klassifiser(≤ 0)` | false | Første måned er alltid ≤ `siste_maaned` (maks), så lengden er ≥ 1. | avvist |
| E5 | Doble `produkt_id` i `sett_rang` | false | `groupby` på salg sortert på `produkt_id` gir unike id-er. | avvist |
| E6/B5 | `assert` i `fyll_ut` forsvinner med `python -O` | low | Bare validerte rader når hit (`valider` kaster ellers), og backend kjøres aldri med `-O`. | avvist |
| B1 | `antall_kort_historikk = ingen + sesongnaiv` gjentar regelen | false | Speccen og AC-en i epics.md krever akkurat den likheten. | avvist |
| B2 | Lengden regnes på nytt fra første `Salg` | false | Resultatet er riktig, og grensetesten gjennom pipelinen fanger feil rad (V bekreftet). | avvist |
| B4 | `siste_maaned` med `max` på strenger | false | `ÅÅÅÅ-MM` er validert med regex og har faste nuller foran, så strengrekkefølgen er lik datorekkefølgen. Filteret trengs for typen (`str \| None`). | avvist |
| B6 | Testen for determinisme kjører i samme prosess | false | Speccen sier `==` på to kjøringer. Ingen sett eller hash-rekkefølge brukes (alt er `sorted`), og testen er sett rød med et felt som endres per kjøring. | avvist |
| B9 | `rang=0` som plassholder | false | `kjoer` kaller alltid `sett_rang`, og testen sjekker at rangene er 1…24. | avvist |
| B10 | `Kjoreresultat` er frossen, men inneholder Pydantic-modeller og lister som kan endres | low | Ingen hasher eller endrer resultatet. Ingen har bestilt innstillingen (R1, samme vurdering som B8 i 3.2). | avvist |
| B12 | Mangler en pipelinetest med hull i midten og på slutten | false | `test_utfylling.py` dekker begge, og at advarslene kommer gjennom pipelinen, er testet i `test_salg_er_sortert_og_utfylt`. | avvist |
