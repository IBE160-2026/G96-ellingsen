---
title: 'Story 5.1: Rullerende backtest i kjernen'
type: 'feature'
created: '2026-12-05'
status: 'done'
baseline_commit: '06b955487ddd1a1e1ade471c2f31eaca02bb3797'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-5-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Kjernen lager prognoser, men etterprøver dem ikke. Kari kan ikke se hvor godt modellene ville ha truffet på de siste månedene hun allerede kjenner salget for.

**Approach:** En ny ren modul `domene/backtest.py` kjører ett `cross_validation`-kall per modell over produktene etter `backtest_nivaa`. Resultatet mappes til backtest-punkter med `opprinnelse`, `maaned`, `faktisk`, P10/P50/P90 som heltall, `avvik` og `i_spenn`. Metrikker, dommer, rang og kobling inn i pipeline, DB og API kommer i 5.2–5.4.

## Boundaries & Constraints

**Always:**
- Ett `cross_validation(h=1, n_windows=6, step_size=1, level=[80])`-kall per modell over alle produktene som skal backtestes med den: `sesongnaiv` for `backtest_nivaa` ∈ {`sesongnaiv`, `begge`}, `ets` for `begge`. Ingen kall for en modell uten produkter. `StatsForecast(models=[…], freq="MS", n_jobs=1)` uten `fallback_model`, samme modelloppsett, kolonnenavn og inputramme som i `modeller.py`. Serier med ulik lengde går i samme kall.
- Produkter med `backtest_nivaa = ingen` tas ikke med. Grensene leses bare fra `Produkt.backtest_nivaa` (`nivaa.py`).
- `cutoff` → `opprinnelse` og `ds` → `maaned`, begge `ÅÅÅÅ-MM`. Hvert backtestet produkt og hver modell har nøyaktig de 6 siste månedene i datasettet (stigende), og `maaned` = `opprinnelse` + 1. Avvik gir `KjoringFeil`.
- Etterbehandlingen er den samme som i prognosen og står ett sted: (1) endelighet, (2) `rund_ikke_negativ`, (3) P10 ≤ P50 ≤ P90. `faktisk` er `antall` fra salget (heltall). `avvik` = |faktisk − p50| og `i_spenn` = p10 ≤ faktisk ≤ p90, regnet fra heltallene.
- Et unntak fra modelloppsettet eller `cross_validation` gir `KjoringFeil` med årsaken i `__cause__`. En `KjoringFeil` pakkes ikke inn.
- Serien til hvert backtestet produkt er sammenhengende og slutter i `siste_maaned`, ellers `KjoringFeil` (samme sjekk som i prognosen).
- Produktene sorteres på `produkt_id`. Samme input gir identisk output (AD-1). Modulen importerer ikke `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`.
- R2: hver AC-test skal ha vært sett rød. Fasitverdiene står som literaler bestemt på forhånd ut fra inputdataene, aldri hentet fra koden eller statsforecast i testen.
- **Krav fra Mathias ved godkjenning (2026-12-05):**
  1. Testen for at en endret verdi etter opprinnelsen ikke påvirker punktet, skal ha vært sett rød med en bevisst lekkasje av fremtidige data (R2), for eksempel at modellen får hele serien i stedet for historikken til og med opprinnelsen.
  2. `avvik` og `i_spenn` regnes fra de avrundede heltallene, ikke fra de rå P-verdiene. Det testes med tall regnet for hånd, der minst ett tilfelle gir et annet svar om man regner fra de rå verdiene (for eksempel rå P50 = 11,6 → 12, faktisk 10 → avvik 2, ikke 1,6, og rå P90 = 9,6 → 10, faktisk 10 → `i_spenn` sann).

**Never:** WAPE, dekning, summer, totaler, dommer, `liste_wape` eller rang (5.2, 5.3). Endringer i `pipeline.py`, `Kjoreresultat`, DB, API eller `SKJEMAVERSJON` (5.4). Grensene 18/30 i `backtest.py`. Endring av `testdata/`. Ny avhengighet eller konfig (R1). Endret oppførsel i `lag_prognose`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| 36 måneder | ett produkt, `siste_maaned` 2026-10 | 6 punkter per modell: `maaned` 2026-05 … 2026-10, `opprinnelse` 2026-04 … 2026-09 | N/A |
| Sesongnaiv P50 | serie med ulike verdier per måned | P50 = verdien 12 måneder før `maaned` (literaler) | N/A |
| Grenser | lengde 17 / 18 / 29 / 30 | {} / bare sesongnaiv / bare sesongnaiv / begge | N/A |
| 24–29 måneder | lengde 26 | `lag_prognose` gir ETS-prognose, backtesten bare sesongnaiv | N/A |
| Ingen etter opprinnelsen | siste måned endres | P-verdiene i alle 6 punktene er uendret; bare `faktisk`, `avvik` og `i_spenn` i punktet for 2026-10 kan endres | N/A |
| Avvik og spenn | konstruert ramme, faktisk 10, P (8, 12, 15) / faktisk 20, P (8, 12, 15) | avvik 2, `i_spenn` sann / avvik 8, `i_spenn` usann; grensene p10 = faktisk og p90 = faktisk er sanne | N/A |
| Ugyldig ramme | NaN/inf, P10 > P50 etter avrunding, feil måneder, `maaned` ≠ `opprinnelse` + 1, feil produkter | — | `KjoringFeil` |
| Modellkallet feiler | `cross_validation` eller `StatsForecast.__init__` kaster | — | `KjoringFeil` med årsak |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/modeller.py` -- `_lag_modell`, `MODELLNAVN`, `FREKVENS`, `INTERVALLNIVAA`, `_sjekk_serier`, inputrammen i `_kjoer_modell` og trinn (1)–(3) i `etterbehandle`. Gjenbrukes: skill trinn (1)–(3) ut i en felles funksjon og gjør det backtesten trenger offentlig (uten understrek). `etterbehandle` og `lag_prognose` skal oppføre seg likt som før; `test_modeller.py` er vakten.
- `backend/src/prognos/domene/nivaa.py` -- `klassifiser` gir `backtest_nivaa`. Uendret.
- `backend/src/prognos/domene/utfylling.py` -- `maanedsindeks`/`maaned_fra_indeks` for månedene. Ikke `datetime`-aritmetikk.
- `backend/src/prognos/domene/typer.py` -- legg til den frosne dataklassen `BacktestPunkt(maaned, opprinnelse, faktisk, p10, p50, p90, avvik, i_spenn)`, feltene i rekkefølgen fra AD-9.
- `backend/tests/domene/test_modeller.py` -- hjelperne `_serie`, `_produkt`, `_sesongserie`, `_data` og spionmønsteret (`monkeypatch` på `StatsForecast.forecast`). Kopier mønsteret til `cross_validation`.
- `backend/tests/domene/test_importer.py` og `test_avrunding.py` -- dekker `backtest.py` automatisk (ren import, ingen avrunding utenom `avrunding.py`).
- statsforecast 2.1.1: `cross_validation` gir `unique_id`, `ds`, `cutoff`, `y` (float), `<Modell>`, `<Modell>-lo-80`, `<Modell>-hi-80`. Med 18 måneder trener første opprinnelse på 12 punkter, og sesongnaiv gir da P10 = P50 = P90 (akseptert).

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/typer.py` -- `BacktestPunkt`.
- [x] `backend/src/prognos/domene/modeller.py` -- skill ut felles etterbehandling og gjør modelloppsett, inputramme og seriesjekk gjenbrukbare, uten endret oppførsel.
- [x] `backend/src/prognos/domene/backtest.py` -- ny: `backtest_maaneder(siste_maaned) -> tuple[str, ...]` (de 6 siste) og `lag_backtest(salg, produkter, siste_maaned) -> dict[str, dict[Prognosemodell, tuple[BacktestPunkt, ...]]]`, med nøkkel for alle produktene og bare de backtestede modellene i det indre oppslaget (`{}` for `ingen`). Etterbehandlingen skilles ut i en funksjon som tar den rå rammen og faktiske verdier, slik at matrisens rammerader kan testes uten statsforecast.
- [x] `backend/tests/domene/test_backtest.py` -- ny: alle radene i matrisen, en spion på `StatsForecast.cross_validation` som sjekker parametrene, modellnavnet og `unique_id`-ene per kall (to kall ved blandede nivåer, null når alle er `ingen`), og determinisme.

**Acceptance Criteria:**
- Given `syntetisk.csv` gjennom `kjoer`, when `lag_backtest` kjøres, then har alle produkter med `backtest_nivaa = begge` 6 punkter for både `ets` og `sesongnaiv` med `maaned` 2026-05 … 2026-10 og 0 ≤ P10 ≤ P50 ≤ P90, og alle 24 `produkt_id` finnes som nøkler.
- Given hele testpakken, when `cd backend; uv run pytest` kjøres i PowerShell, then er alt grønt.

## Implementation Notes

- Felles etterbehandling: `rund_p_verdier` i `modeller.py` har trinn (1)–(3) for prognose og backtest. `lag_modell`, `inputramme`, `sjekk_serier`, `sjekk_kolonner`, `maaned_tekst` og `kjoer_modellkall` er gjort offentlige. `test_modeller.py` er uendret og grønn.
- `backtest.py`: `etterbehandle_backtest(raa, modellnavn, produkt_ider, maaneder, faktisk)` tar rammen og de faktiske verdiene, så matrisens rammerader testes uten statsforecast.
- R2, krav 1 (lekkasje): `test_endret_siste_maaned_endrer_ikke_p_verdiene` ble sett rød da treningsserien i `_cross_validation` fikk neste måneds salg (`y` forskjøvet én måned bakover per produkt), så modellen ved opprinnelse *c* så faktisk salg for *c*+1. Testen ble også rød da P-verdiene ble byttet med `y`. Fila ble lagt tilbake etterpå, og testen er grønn.
- R2, krav 2 (heltall): `test_avvik_og_spenn_fra_heltallene` bruker tall regnet for hånd, blant dem rå P50 11,6 → 12 med faktisk 10 → avvik 2, og rå P90 9,6 → 10 med faktisk 10 → `i_spenn` sann. Testen ble sett rød med `avvik` fra rå P50, `i_spenn` fra rå P90 og streng ulikhet.
- Andre mutasjoner som ga rødt: `n_windows=5`, `level=90`, endrede nivågrenser, P50 byttet med P90, hver rammesjekk fjernet, `KjoringFeil` pakket inn og sortering fjernet.

## Spec Change Log

## Review Triage Log

| # | Kilde | Funn | Dom | Rute | Begrunnelse |
|---|---|---|---|---|---|
| 1 | edge | NaT i `cutoff`/`ds` gir `ValueError` i `maaned_tekst` | false | avvist | Ikke vist nåbar: `cross_validation` gir alltid `cutoff`; samme form som `ds` i prognosen. Feiler høylytt. |
| 2 | edge + blind | Duplikat `produkt_id` i `produkter` | false | avvist | `produkter` kommer fra klassifiseringen med unike id-er. Kommer det likevel, gir produktsjekken `KjoringFeil` (ikke stille sammenslåing, som blind hevdet). |
| 3 | edge + blind | `backtest_nivaa` sjekkes ikke mot seriens lengde | false | avvist | `Produkt` lages fra samme serie i pipelinen; en for kort serie gir `KjoringFeil` med årsak, som kontrakten krever. |
| 4 | blind | Asserts i spionen pakkes inn som `KjoringFeil` | low | avvist | Testen blir fortsatt rød, og pytest viser `AssertionError` i `__cause__`-kjeden. Lite i hverdagen, og fiksen er en omskriving av spionen. |
| 5 | blind | `test_syntetisk` sjekker ikke `unique_id` per kall, ikke `sesongnaiv`-produktene og ikke at blandede nivåer finnes | low | patch | Svekker AC-testen; direkte å stramme inn. |
| 6 | blind | `y` sjekkes ikke mot `faktisk` | false | avvist | Begge bygges fra samme `salg`; avvik er ikke nåbart uten kodeendring. |
| 7 | blind | Utfylte måneder blir `faktisk` | false | avvist | Speccen sier `faktisk` = `antall` fra salget, og utfylling gir `antall` 0 (`utfylling.py:58`), altså ingen salg. |
| 8 | blind | `int(faktisk[...])` skjuler feil type | false | avvist | `Salg.antall` er `int` fra valideringen; kastet kan ikke avkorte noe. |
| 9 | blind | Rekkefølgen i `BACKTEST_MODELLER` brukes ikke | false | avvist | Ingen skade: rekkefølgen styres av `MODELLREKKEFOELGE`, og tuplene brukes bare til medlemskap. |
| 10 | blind | Duplikattesten matcher samme melding som hulltesten | false | avvist | `sjekk_serier` har én gren og én melding for hull og duplikater (`modeller.py:176`). |
| 11 | blind | Modul-docstringen i `modeller.py` er utdatert, og «Så må …» i `etterbehandle_backtest` er uklart | low | patch | Direkte rettelse av tekst. |
| 12 | blind | Determinisme bare testet i én prosess | low | avvist | Literalene for sesongnaiv forankrer allerede; en frossen ETS-verdi hentet fra koden ville brutt R2. |
| 13 | verification-gap | Ingen hull funnet | — | — | — |

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
