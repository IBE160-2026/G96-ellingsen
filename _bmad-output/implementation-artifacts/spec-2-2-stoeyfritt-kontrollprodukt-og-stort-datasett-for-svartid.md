---
title: 'Story 2.2: Støyfritt kontrollprodukt og stort datasett for svartid'
type: 'feature'
created: '2026-11-18'
status: 'done'
baseline_commit: '19e209d7cc96b4cac1f4bd31e9964f0ad60dfb2c'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-2-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** 5 %-testen mot fasiten (Story 4.2) mangler en serie uten støy med kjente horisontverdier, og svartidstesten (Story 5.5) mangler et datasett på Karis størrelse (FR-24, NFR-7). Git kan dessuten endre bytes i `testdata/` på Windows, og da brekker byte-testen fra 2.1 (NFR-9).

**Approach:** Utvid `testdata/generator.py`. Standardkjøringen skriver også `uten_stoy.csv` og legger kontrollproduktet med 6 forventede horisontverdier i `fasit.json`. De nye valgene `--produkter`, `--maaneder` og `--ut` skriver én stor CSV i samme format. `.gitattributes` får `-text`-reglene for `testdata/`. Testene utvides i `backend/tests/testdata/test_generator.py`.

## Boundaries & Constraints

**Always:**
- Kontrollproduktet heter `P-125` og har 36 måneder som slutter i `SISTE_MAANED`. Parameterne trekkes fra rng etter de 24 produktene, i en egen kategori `uten_stoy` (samme intervaller som *trend*, støyandel 0). `syntetisk.csv` blir dermed byte-identisk med i dag. `antall = round((nivaa + trend·t)·sesongprofil[kalendermåned])`. Nivå ≥ 40 og amplitude ≤ 0,3 gir ≥ 28 i hver måned.
- `fasit.json` får toppnøkkelen `uten_stoy`: `{"P-125": {...samme felt som i produkter..., "stoeynivaa": 0.0, "forventet": {"2026-11": x, …, "2027-04": x}}}`. Forventet = modellverdien for t = 36–41, avrundet til 4 desimaler (ikke heltall).
- `uten_stoy.csv` har samme format som `syntetisk.csv`.
- Stort datasett: `--ut STI` skriver bare den ene CSV-fila (lager mappa ved behov), med `--produkter` (standard 200) og `--maaneder` (standard 36). Produktene heter `P-101` og oppover og bruker kategoriene til de 20 lange produktene i samme rekkefølge, gjentatt. Alle har støy og slutter i `SISTE_MAANED`. Seed fra `--seed`. `--produkter`/`--maaneder` uten `--ut`, `--mappe` sammen med `--ut` og verdier < 1 gir `parser.error`.
- `.gitattributes`: `testdata/*.csv -text` og `testdata/*.json -text`, med en kort kommentar. Den globale regelen beholdes.
- R2: hver ny akseptkriterietest sees rød én gang. Testene bruker egne konstanter (`P-125`, de 6 månedene, 200, 36, 20).

**Never:**
- Ingen egen generator, ingen nye avhengigheter, ingen miljøvariabler, ingen import fra `backend/`.
- Den store fila sjekkes ikke inn og skrives bare til midlertidige mapper i testene. Ingen `.gitignore`-linje (R1).
- Ikke endre seed, intervaller eller rekkefølgen trekkene skjer i for de 24 eksisterende produktene. Ikke rediger genererte filer for hånd. Ingen README-endring.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Standard | ingen argumenter | `syntetisk.csv`, `fasit.json`, `uten_stoy.csv` i `testdata/` | N/A |
| Stort | `--produkter 200 --maaneder 36 --ut STI` | bare `STI`, 7200 rader | N/A |
| Annen størrelse | `--produkter 3 --maaneder 5 --ut STI` | 15 rader | N/A |
| Ugyldig kombinasjon | `--produkter 5` uten `--ut`, eller `--ut` med `--mappe` | ingen filer | `parser.error`, exit 2 |
| Ugyldig størrelse | `--produkter 0 --ut STI` | ingen filer | `parser.error`, exit 2 |

</frozen-after-approval>

## Code Map

- `testdata/generator.py` -- `KATEGORIER`, `PRODUKTER`, `generer(seed)`, `skriv(mappe, seed)`, `main`. Trekk ut parametertrekk og radbygging per produkt slik at standard, kontroll og stort bruker samme kode. Docstringen får de nye kommandoene.
- `testdata/fasit.json` -- genereres på nytt (ny toppnøkkel). `testdata/syntetisk.csv` skal ikke endre seg (sjekk SHA-256 før og etter).
- `testdata/uten_stoy.csv` -- ny, generert.
- `.gitattributes` -- legg til reglene etter `* text=auto eol=lf`.
- `backend/tests/testdata/test_generator.py` -- `FASIT_TOPPNIVAA` får `uten_stoy`. Byte-testene og testen for mappe som lages løkker også over `uten_stoy.csv`. Gjenbruk `kjoer_generator`, `maaned_indeks` og `serier`. `les_rader` tar filnavn som parameter.

## Tasks & Acceptance

**Execution:**
- [x] `testdata/generator.py` -- kontrollprodukt, `forventet` og stort datasett etter Boundaries -- FR-24, NFR-7
- [x] `.gitattributes` -- to `-text`-regler -- NFR-9
- [x] `testdata/*` -- kjør standardkommandoen, sjekk at `syntetisk.csv` er uendret -- innsjekkede filer
- [x] `backend/tests/testdata/test_generator.py` -- tester: `uten_stoy.csv` har format, ett produkt `P-125` × 36, siste måned og ≥ 20 per måned; verdiene = heltallsavrundet modell regnet fra fasiten; `stoeynivaa` 0, trend ≠ 0 og profil med spenn > 0; `forventet` har nøyaktig de 6 månedene, verdier = modellen avrundet til 4 desimaler og ≥ 20; stort datasett 200 × 36 og 3 × 5 med fullt formatsjekk, felles siste måned og bare én fil i mappa; ugyldige valg gir exit 2 uten filer; `.gitattributes` har reglene og `git check-attr text` gir `unset` for `testdata/syntetisk.csv` og `testdata/fasit.json` -- AK i storyen

**Acceptance Criteria:**
- Given generatoren, when standardkommandoen kjøres, then de tre filene skrives, `syntetisk.csv` er byte-identisk med forrige versjon og alle testene i `backend/tests/testdata/` er grønne.
- Given hver ny akseptkriterietest, when betingelsen brytes midlertidig, then testen feiler (R2, notert i Implementation Notes).
- Given at storyen er ferdig, when brukeren ber om commit, then `.gitattributes`, `uten_stoy.csv` og ny `fasit.json` sjekkes inn. Commit skjer bare på bestilling.

## Implementation Notes

- `generator.py`: `_produkt(rng, produkt_id, kategori, antall_maaneder)` gjør trekkene i samme rekkefølge som før (nivå, trend, amplitude, støyandel, fase, støy) og brukes av standard, kontroll og stort. `KATEGORIER["uten_stoy"]` = trend-intervallene med `stoeyandel (0.0, 0.0)`. `--mappe` har nå standard `None` (løses til generatorens mappe), slik at `--mappe` sammen med `--ut` kan oppdages.
- SHA-256 for `syntetisk.csv` er `40d6edda…f345` før og etter. To kjøringer etter hverandre endrer ingenting. P-125: nivå 49,6524, trend 1,8234, minste månedsverdi 49 og forventet 114,15–135,90.
- R2, sett rødt én gang ved midlertidige mutasjoner (skript i scratchpad, filene gjenopprettet og hashene sjekket etterpå): kontrollprodukt med 35 måneder, feil id, med støy, nivå 5–10, uten trend og uten sesong. `HORISONT` 5, forventet uavrundet, heltall og forskjøvet én måned. Stort med ett produkt for lite, én måned for mye, feil nummerering, standard 199, en ekstra fil og standardfilene i tillegg. Hver av de tre `parser.error`-sjekkene fjernet. Standardkjøring uten `uten_stoy.csv`. `.gitattributes` uten csv-regelen og uten json-regelen. Innsjekket `uten_stoy.csv` med én verdi endret. Alle 23 ga røde tester.
- Etter review: stort datasett med seed 42 og 20 × 36 skal være lik P-101–P-120 i `syntetisk.csv`, og seed 7 skal gi andre bytes. Det ble sett rødt ved at `STANDARD_SEED` erstattet `--seed`, ved at trendproduktene fikk `uten_stoy` (ingen støy) og ved omvendt kategorirekkefølge. Ugyldige valg sjekker nå meldingen i stderr (sett rødt med endret tekst i hver av de tre feilmeldingene). Kontrollproduktets nivå (40–120) og trend (0,3–2,0) sjekkes (sett rødt med intervallene 121–130 og 2,1–2,5).

## Spec Change Log

## Review Triage Log

Iterasjon 1 (lag: blind-hunter, edge-case-hunter, verification-gap). Ingen lag hoppet over.

| # | Funn | Dom | Rute | Belegg |
|---|------|-----|------|--------|
| 1 | Stort datasett: ingen test av `--seed`, støy eller kategorirekkefølge (VG, BH) | medium | patch | Bekreftet: testene sjekker bare nøkler, format og `antall ≥ 0`. Ny test: 20 × 36 med seed 42 = P-101–P-120 i `syntetisk.csv`, og seed 7 gir andre bytes. |
| 2 | Testen for ugyldige valg sjekker bare exit 2 (EC, BH) | low | patch | Enhver argparse-feil gir 2. Påstand om meldingen i stderr legges til. |
| 3 | Kontrollproduktets parametere sjekkes ikke mot trendintervallene (BH, VG) | low | patch | Direkte påstander med testens egne konstanter. |
| 4 | Docstringen mangler `[--seed N]` for stort datasett (BH) | low | patch | Direkte retting. |
| 5 | Fasittestene regner fra fasitens parametere, ikke faste tall (VG) | low | avvist | Formelen i testen er uavhengig. Byte-testen mot innsjekket fil fanger endrede trekk, og #3 legger til intervallgrenser. Samme oppsett som i 2.1. |
| 6 | Over 899 produkter gir `P-1000` og feil sortering (EC, BH) | low | avvist | Storyen trenger 200. Grensen er en ny vakt uten bestilling (R1). |
| 7 | Svært stor `--maaneder` gir negative år (EC, BH) | low | avvist | Krever over 24 000 måneder. Ingen bruker det. |
| 8 | `--ut` peker på en mappe gir traceback og exit 1 (EC) | false | avvist | Feiler høyt og tydelig. Det er riktig oppførsel. |
| 9 | `--ut` mot en innsjekket fil overskriver den (EC) | low | avvist | Byte-testen fanger det. Usannsynlig. |
| 10 | Negativ `--seed` gir traceback (EC) | low | avvist | Avvist med samme begrunnelse i 2.1 (#10). |
| 11 | Ikke-atomisk skriving av tre filer (EC) | low | avvist | Avvist i 2.1 (#14). Ny kjøring retter det. |
| 12 | Git-testene krever `git` på PATH (EC, BH) | low | avvist | Repoet er et Git-repo. En manglende `git` gir en tydelig feil. |
| 13 | `git ls-files --eol` ville vært en sterkere sjekk (BH) | low | avvist | `check-attr` viser at regelen gjelder. De innsjekkede bytene dekkes av byte-testen. |
| 14 | Stort datasett gjentar P-101–P-120 fra `syntetisk.csv`, og ID-ene kolliderer (BH) | false | avvist | Den store fila lastes opp som eget datasett i 5.5 og deler ikke tabell med `syntetisk.csv`. At produktene gjentas, er bestemt av speccen og brukes som bevis i #1. |
| 15 | De nye valgene mangler `help=` (BH) | low | avvist | Docstringen dokumenterer valgene. Teksten er ikke bestilt (R1). |
| 16 | Tallet 36 er hardkodet i `generer_stort` (BH) | false | avvist | Ingen navngitt skade. Verdien er lengden på de lange produktene i `PRODUKTER`. |
| 17 | Speccen og sprintstatusen er ikke med i diffen, og ki-logg mangler (BH) | false | avvist | Workflowen holder dem utenfor diffen med vilje. Ki-logg skrives når storyen settes til `done`. |

## Verification

**Commands:**
- `uv run --project backend python testdata/generator.py` (PowerShell, rotmappa) -- `git status` viser bare `fasit.json` endret og `uten_stoy.csv` ny. En ny kjøring endrer ingenting.
- `uv run --project backend python testdata/generator.py --produkter 200 --maaneder 36 --ut $env:TEMP\stort.csv` (PowerShell) -- 7201 linjer
- `uv run pytest` (i `backend/`) -- alle grønne
