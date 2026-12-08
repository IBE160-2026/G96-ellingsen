---
title: 'Story 5.4: Backtest i opplastingen og i API-et'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: '746951998cdb116800968105985939e3427032dd'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-5-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Backtest, metrikker, dommer og sammendrag (5.1–5.3) finnes bare i kjernen. Pipelinen sender `sett_rang(produkter, {})`, ingenting lagres, og API-et svarer `backtest: {sesongnaiv: null, ets: null}`, `liste_wape: null` og et tomt sammendrag. Kari kan derfor ikke se eller regne etter backtesten.

**Approach:** Pipelinen kjører hele løpet i AD-2-rekkefølgen og logger kjøretiden per steg. `Kjoreresultat` får backtest-punktene og metrikkene. To nye tabeller skrives i samme transaksjon (`SKJEMAVERSJON` 4). Produktdetaljen serverer de lagrede punktene og metrikkene uendret. `sett_rang` krever fullt samsvar med metrikkene (utsatt punkt fra 5.3). F7 og F8 testes på det syntetiske datasettet.

## Boundaries & Constraints

**Always:**
- Pipelinerekkefølgen: validering, utfylling, klassifisering, prognose, scenarioer, backtest, metrikker, dommer, rang, sammendrag. Hvert steg logges på INFO med navnet og kjøretiden fra loggeren `prognos.domene.pipeline`. En test viser rekkefølgen fra loggen.
- **Utsatt punkt fra 5.3:** `sett_rang(produkter, metrikker)` kjører `sjekk_samsvar`, og krever for hvert produkt at `dommer == regn_dommer(...)`, `flagg_ets_taper == (dommer == "ets_taper")` og `liste_wape` == `wape` for `LISTE_MODELL[backtest_nivaa]` (eller `None`). Avvik gir `KjoringFeil`. Den midlertidige `sett_rang(produkter, {})` fjernes. Testen for hvert av de fire avvikene (manglende metrikk, feil dommer, feil flagg, feil `liste_wape`) er sett rød.
- Tabellene `backtest_punkt` (nøkkel `datasett_id`, `produkt_id`, `modell`, `maaned`; `opprinnelse`, `faktisk`, `p10`, `p50`, `p90`, `avvik`, `i_spenn`) og `backtest_metrikk` (nøkkel `datasett_id`, `produkt_id`, `modell`; `antall_punkt`, `sum_faktisk`, `sum_avvik`, `wape` NULL-bar, `antall_treff`, `dekning`). Heltall er `INTEGER NOT NULL`. Fremmednøkkel til `datasett.id`. `SKJEMAVERSJON` = 4, og en fil med versjon 3 stopper backend.
- `last_inn_datasett` skriver alle seks tabellene i én transaksjon. En feil i backtesten (også et unntak fra `StatsForecast.cross_validation`) gir `500` med koden `kjoring` og null rader i alle seks tabellene. `_ikke_endelige_verdier` sjekker også `wape` og `dekning` i metrikkene.
- `GET …/products/{produkt_id}`: `backtest.sesongnaiv` og `backtest.ets` er `null` når modellen ikke er backtestet, ellers `{metrikk{…}, punkter[…]}` med feltene i AD-9-rekkefølge, punktene stigende på `maaned`, lest fra databasen uten utregning. `GET …/products` sorteres på lagret `rang`, `GET /api/datasets/{id}` gir lagret `sammendrag`. Ingen SQL-`SUM`/`AVG`.
- **F7 og F8 (krav fra Mathias 2026-12-08)** på `testdata/syntetisk.csv` generert med seed 42 (`STANDARD_SEED` i generatoren), lastet opp gjennom `POST /api/datasets` og lest fra `sammendrag`: F7 = `total_wape.ets < total_wape.sesongnaiv`, F8 = `0,65 ≤ total_dekning.ets ≤ 0,95`. To separate tester. Feiler en av dem: funn i `issues.md`, og testen merkes `pytest.mark.xfail(strict=True)` med `reason` som viser til funnet. Data, seed og intervallnivå (80 %) endres aldri (SM-C1, SM-C2).
- **Skjemaversjon (krav fra Mathias 2026-12-08):** `SKJEMAVERSJON` økes fra 3 til 4 for de to nye tabellene, og en databasefil med versjon 3 stopper backend med AD-13-meldingen (egen test).
- **F11 for backtesten (krav fra Mathias 2026-12-08):** etter at appen er laget på nytt mot samme fil, er svarene fra alle fire lese-endepunktene identiske, inkludert `backtest` (punkter og metrikker), `dommer`, `liste_wape`, `rang` og `sammendrag`. Testen skal ikke kunne bestå på tomme verdier: den krever minst ett produkt med begge modellene backtestet og `sammendrag.m > 0`.
- **`liste_wape` i produktdetaljen (beslutning fra Mathias 2026-12-08, valg A):** AD-9 følges, og detaljen får ikke `liste_wape`. Akseptkriteriet i `epics.md` («`dommer`, `flagg_ets_taper` og `liste_wape` er de lagrede verdiene» under produktdetaljen) tolkes slik: `dommer` og `flagg_ets_taper` testes som lagrede verdier gjennom detaljen, og `liste_wape` testes som lagret verdi gjennom `GET …/products`.
- NFR-5 gjennom API-et: for hvert backtestet produkt og modell er `metrikk.wape == sum(avvik)/sum(faktisk)` og `metrikk.sum_avvik == sum(avvik)` fra punktene i samme svar.
- F13 (komma og semikolon, hele svaret med backtest) gjelder fortsatt med de utvidede svarene.
- R2: hver AC-test er sett rød. Fasitverdier er uavhengige literaler eller egenskaper, ikke kodens egen output.

**Never:** Endring i reglene i `backtest.py`, `metrikker.py`, `dommer.py` eller `nivaa.py` utover det som står over. Ny innlastingsvei. Avrunding av WAPE eller dekning. Endring av `testdata/`. Ny avhengighet eller konfig (R1). Frontend-endringer (Epic 6).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Nivå `ingen` | P-121 (8 mnd) | `backtest` `{sesongnaiv: null, ets: null}`, `dommer` `null` | N/A |
| Bare baseline | P-123 / P-124 (`sesongnaiv`) | `sesongnaiv` med 6 punkter, `ets` `null`, `dommer` `null`, `liste_wape` = baseline-WAPE | N/A |
| Begge | P-101 | begge med 6 punkter, `dommer` ≠ `null` | N/A |
| Feil i backtesten | `cross_validation` kaster | — | `500 kjoring`, 0 rader i 6 tabeller |
| Gammel fil | `skjemaversjon` = 3 | — | backend stopper med AD-13-meldingen |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/pipeline.py` -- `kjoer`: flytt rang etter dommer; kall `lag_backtest(salg, produkter, siste_maaned)`, `lag_metrikker`, `sett_dommer`, `sett_rang(…, metrikker)`, `lag_sammendrag`. Fjern `_tomt_sammendrag`. Logg tid per steg (`time.perf_counter`, `logging`; begge er tillatt i kjernen etter `test_importer.py`).
- `backend/src/prognos/domene/typer.py` -- `Kjoreresultat` får `backtest: Mapping[str, Mapping[Prognosemodell, tuple[BacktestPunkt, ...]]]` og `metrikker: Mapping[str, Mapping[Prognosemodell, BacktestMetrikk]]`.
- `backend/src/prognos/domene/dommer.py` -- ny `sjekk_dommer_satt(produkter, metrikker) -> tuple[Produkt, ...]` (samsvar + de tre feltene). `lag_sammendrag` i `metrikker.py` er uendret.
- `backend/src/prognos/domene/rangering.py` -- `sett_rang` bruker `sjekk_dommer_satt`. `_broek` beholdes.
- `backend/src/prognos/db/modeller.py` -- `BacktestPunkt`, `BacktestMetrikk` (kolonnen `modell` i nøkkelen). Navnekollisjon med domenetypene: importer domenetypene med alias i `innlasting.py`.
- `backend/src/prognos/konstanter.py` -- `SKJEMAVERSJON = 4`.
- `backend/src/prognos/db/innlasting.py` -- `_barnerader` legger til radene; `_ikke_endelige_verdier` tar med metrikkene. Modul-docstringen nevner de nye tabellene.
- `backend/src/prognos/db/lesing.py` -- `ProduktMedHistorikk` får `backtest_punkter` og `backtest_metrikker` (sortert på `modell`, `maaned`), lest i samme økt.
- `backend/src/prognos/api/skjema.py` -- `BacktestMetrikkSvar`, `BacktestPunktSvar`, `ModellBacktest{metrikk, punkter}`, `Backtest{sesongnaiv, ets: ModellBacktest | None}`.
- `backend/src/prognos/api/datasett.py` -- `hent_ett_produkt` bygger `Backtest` fra radene. Fjern kommentaren «fylles i Epic 5».
- Tester som må oppdateres fordi verdiene nå er ekte: `tests/api/test_lesing.py` (rang-rekkefølge, `backtest: null`, `dommer: None` for P-101, `test_lagrede_dommer_flagg_og_wape_vises_uendret`), `tests/api/test_oppstart.py` (`test_skjemaversjon_er_3`, ny versjon-3-test, kolonnene i de nye tabellene), `tests/domene/test_pipeline.py::test_syntetisk_rang_wape_og_sammendrag`, `tests/domene/test_rangering.py` (fullt samsvar kreves nå), `tests/api/test_prognose_api.py` (`TABELLER`/`INGEN_RADER` får de to nye tabellene).
- `tests/api/test_gjenaapning.py` -- F11/F13 dekker de nye feltene via `_alle_svar`. Legg til sjekken av at minst ett produkt har begge modellene backtestet og `sammendrag.m > 0`, så testen ikke kan bestå på tomme verdier.
- `testdata/generator.py:35` -- `STANDARD_SEED = 42`; `syntetisk.csv` er generert med den. Ingen endring.

## Tasks & Acceptance

**Execution:**
- [x] `domene/typer.py`, `domene/dommer.py`, `domene/rangering.py` -- `Kjoreresultat`-feltene, `sjekk_dommer_satt`, `sett_rang` med fullt samsvar.
- [x] `domene/pipeline.py` -- hele løpet i rekkefølge med tidslogg.
- [x] `db/modeller.py`, `konstanter.py`, `db/innlasting.py` -- tabellene, versjon 4, skriving og endelighetssjekk.
- [x] `db/lesing.py`, `api/skjema.py`, `api/datasett.py` -- lesing og serialisering av backtesten.
- [x] `tests/domene/test_rangering.py`, `tests/domene/test_pipeline.py` -- de fire samsvarsfeilene i `sett_rang`; rekkefølgen og tidsloggen fra pipelinen; ekte rang og sammendrag på det syntetiske datasettet.
- [x] `tests/api/test_backtest_api.py` -- ny: formen for `ingen`/`sesongnaiv`/`begge`, NFR-5 gjennom API-et, F7, F8, liste sortert på `rang` med flaggede først og `liste_wape` synkende i hver gruppe, backtest leses fra databasen (endre en rad med `sqlite3`), `cross_validation`-spion gir `500 kjoring` og 0 rader i alle seks tabeller.
- [x] `tests/api/test_oppstart.py`, `test_lesing.py`, `test_prognose_api.py` -- tilpass til ekte verdier og nye tabeller; versjon 3 stopper backend.
- [x] `tests/api/test_gjenaapning.py` -- F11 med backtest og sammendrag, med vakten mot tomme verdier.

**Acceptance Criteria:**
- Given det syntetiske datasettet lastet opp, when `GET /api/datasets/{id}` kalles, then er `sammendrag.m > 0`, `total_wape.ets < total_wape.sesongnaiv` og `0,65 ≤ total_dekning.ets ≤ 0,95` (eller xfail-merket med funn i `issues.md`).
- Given hele testpakken, when `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` kjøres i PowerShell, then er alt grønt.

## Implementation Notes

## Spec Change Log

## Review Triage Log

| # | Kilde | Funn | Verdikt | Begrunnelse | Rute |
|---|---|---|---|---|---|
| 1 | verification-gap | `wape = null` (sum_faktisk = 0) testes aldri gjennom opplasting, database og API | medium | Forhåndsverifisert: alle API-tester bruker `syntetisk.csv` eller `_csv` med `antall ≥ 40`. Et produkt uten salg de siste 6 månedene er vanlig hos småbedrifter, og en innsnevring av `BacktestMetrikkSvar.wape` eller vakten i `_ikke_endelige_verdier` ville ikke bli fanget. | patch |
| 2 | verification-gap (annet) | `order_by` i `hent_produkt` kan fjernes uten at noen test feiler | low | Sant, men SQLite gir radene i nøkkelrekkefølge, og en test som fanger det krever kunstig innsettingsrekkefølge. Avvist (lite sannsynlig, fiksen er mer enn en direkte rettelse). | avvist |
| 3 | edge-case | Punkter uten metrikkrad skjules i `_modell_backtest` | low | Kan bare skje ved at noen endrer databasen for hånd. `_barnerader` skriver begge fra samme `Kjoreresultat`, og `lag_metrikker` lager én metrikk per punktserie. Fiksen er en ny vakt. Avvist. | avvist |
| 4 | edge-case | Metrikk med færre punkter enn `antall_punkt` | low | Samme som 3, og speccen krever at radene serveres uendret. Avvist. | avvist |
| 5 | edge-case | Ukjent `modell` i tabellene droppes stille | low | Kan bare oppstå ved håndendring. Kjernen gir bare `Prognosemodell`. Avvist. | avvist |
| 6 | edge-case + blind | Ingen sjekk av at nøklene i `backtest`/`metrikker` stemmer med produktene før skriving | false | `sett_rang` kjører `sjekk_samsvar` (nøklene i metrikkene mot produktene), og `lag_metrikker` bygger metrikkene fra `backtest`. Pipelinen kan ikke gi avvik uten at `KjoringFeil` kastes først. | avvist |
| 7 | edge-case + blind | NFR-5-testen deler på `sum_faktisk` uten å sjekke 0 | false | I `syntetisk.csv` har alle 42 metrikkene `sum_faktisk > 0`, og fila endres aldri (SM-C1). Null-tilfellet dekkes av ny test fra funn 1. | avvist |
| 8 | edge-case | Utledningen av dommer i formtesten mangler `kan_ikke_sammenlignes` | false | Ingen produkter i datasettet har sum 0, og `kan_ikke_sammenlignes` ville gi en tydelig rød test, ikke en falsk grønn. | avvist |
| 9 | blind | `_steg` logger ikke tiden for et steg som kaster | low | Feilen logges allerede med stakk i `innlasting`. Speccen krever logging per steg i et vellykket løp, og testen viser det. Avvist. | avvist |
| 10 | blind | Dommersjekken finnes både i `sjekk_dommer_satt` og `lag_sammendrag`/`_broek` | false | Design Notes sier at `sjekk_dommer_satt` ikke erstatter vakten i `lag_sammendrag`, og at `_broek` beholdes. Valgt med vilje. | avvist |
| 11 | blind | Alias for domenetypene i `innlasting.py` ble ikke brukt | false | Domenetypene importeres ikke i `innlasting.py`, så det finnes ingen navnekollisjon å løse. Ingen feil følger av det. | avvist |
| 12 | blind | Ingen CHECK eller sammensatt fremmednøkkel på de nye tabellene | low | Speccen bestiller bare fremmednøkkel til `datasett.id`, slik som i `prognose` (R1). Avvist. | avvist |
| 13 | blind | `_alle_rader` sorterer på `ORDER BY 1, 2, 3`, og `backtest_punkt` har fire nøkkelkolonner | low | Sant: rekkefølgen på `maaned` innen en modell er ikke garantert av spørringen. Fiksen er en direkte rettelse (`ORDER BY 1, 2, 3, 4`). | patch |
| 14 | blind | `_fila()` leses på nytt ved hver modellsjekk | low | Fila er liten, og lesingen tar ubetydelig tid sammenlignet med backtesten. Avvist. | avvist |
| 15 | blind | Ingen test av at ETS-metrikken serveres uendret når punktene er endret | low | Samme kodevei som sesongnaiv-metrikken, som er testet. Avvist. | avvist |
| 16 | blind | `Backtest`-feltene er nå påkrevde og nullbare i OpenAPI | false | Dette er AD-9-kontrakten (`null` når modellen ikke er backtestet). Ingen frontend leser feltet ennå. | avvist |
| 17 | blind | Mangler innførsel i ki-logg, og gammel `prognos.db` stopper | false | Innførselen i ki-logg skrives når storyen settes til `done` (AGENTS.md). At en gammel fil stopper, er AD-13 og bestilt i speccen. Det nevnes for brukeren. | avvist |
| 18 | blind | `_klassifiser` mangler docstring | low | Kosmetisk, men fiksen er en direkte tilføyelse, og de andre hjelperne i kjernen har docstring. | patch |

## Design Notes

**Ett samsvarspunkt for rangen.** `sjekk_dommer_satt` gjør at `sett_rang` ikke kan rangere et produkt som ikke har vært gjennom `sett_dommer`. Den erstatter ikke vakten i `lag_sammendrag` (5.3, reviewfunn 3: vakten der sjekker bare `dommer`).

**Lesing.** Punktene og metrikkene hentes med to `select` sortert på (`modell`, `maaned`) og grupperes i Python per modell. Dette er ikke utregning, bare oppslag.

**Testtid.** Hver opplasting av `syntetisk.csv` kjører nå to `cross_validation`-kall i tillegg. Den nye API-testfila bruker én opplasting per test som i dag. Blir pakken merkbart tregere (over 2× dagens tid), føres det som åpent punkt; ingen fixture med modulskop innføres uten at det trengs.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
