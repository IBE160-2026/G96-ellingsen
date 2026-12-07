---
title: 'Story 5.2: WAPE, intervalldekning og totaler'
type: 'feature'
created: '2026-12-07'
status: 'done'
baseline_commit: '0548be8b31a9124572e8783050d1c4c37d2005c4'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-5-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Backtesten fra 5.1 gir punkter, men ingen tall Kari kan bruke. Hun ser verken WAPE eller dekning per produkt, og ingen total som viser om ETS slår baseline.

**Approach:** En ny ren modul `domene/metrikker.py` regner `backtest_metrikk` per produkt og backtestet modell fra punktene, og `sammendrag` over mengden *S* (AD-4). En håndregnet fasit i `backend/tests/fasit/` sender punktene direkte til modulen. Dommer, rang og kobling inn i pipeline, DB og API kommer i 5.3 og 5.4.

## Boundaries & Constraints

**Always:**
- Ny frossen dataklasse `BacktestMetrikk(antall_punkt, sum_faktisk, sum_avvik, wape, antall_treff, dekning)` i `typer.py`, feltene i rekkefølgen fra AD-9. Heltall for antall og summer, `wape: float | None`, `dekning: float`.
- Per produkt og modell: `antall_punkt` = antall punkter og må være `ANTALL_VINDUER` (6), ellers `KjoringFeil`. `sum_faktisk` = Σ `faktisk`, `sum_avvik` = Σ `avvik`, `antall_treff` = antall med `i_spenn`. `wape` = sum_avvik / sum_faktisk, `None` når sum_faktisk = 0. `dekning` = antall_treff / antall_punkt. Brøkene er urundede. Metrikkene bruker de lagrede `avvik` og `i_spenn` fra punktene.
- Metrikker lages bare for modellene som finnes i backtesten (samme form som `lag_backtest`: nøkkel for alle produkter, `{}` for `ingen`).
- *S* = produktene med `backtest_nivaa = begge` og `sum_faktisk > 0` (sum_faktisk er lik for begge modellene, fordi `faktisk` kommer fra samme salg). Over *S*: `total_wape[modell]` = Σ sum_avvik / Σ sum_faktisk og `total_dekning[modell]` = Σ antall_treff / Σ antall_punkt, for både `sesongnaiv` og `ets`. `m` = |S|, `n` = antall i *S* med `Produkt.dommer == "ets_slaar"`. |S| = 0 gir `m = n = 0` og `None` i alle fire totalene.
- Uoverensstemmelse mellom produktene og metrikkene (manglende eller ekstra produkt, eller modellene stemmer ikke med `BACKTEST_MODELLER[backtest_nivaa]`) gir `KjoringFeil`.
- Produktene behandles sortert på `produkt_id`. Samme input gir identisk output. Modulen importerer ikke `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`.
- R2: hver AC-test skal ha vært sett rød. Fasitverdiene er regnet for hånd fra punktene og står som literaler, med utregningen i docstringen, slik som i `test_scenario_fasit.py`.
- **Krav fra Mathias ved godkjenning (2026-12-08):** Når sum_faktisk = 0, er `wape` `None`. Det er ikke en feil og ikke en divisjon med null. Produktet er heller ikke med i *S*. Fasittesten sjekker begge deler for produktet med `begge` og sum_faktisk = 0: `wape is None` for begge modellene uten unntak, og at `m` og totalene er de samme som når produktet er fjernet. R2: testen skal ha vært sett rød både med produktet tatt med i *S* og med `wape` = 0 i stedet for `None`.

**Never:** Setting av `dommer`, `flagg_ets_taper`, `liste_wape` eller `rang` (5.3). Endringer i `pipeline.py`, `Kjoreresultat`, DB, API eller `SKJEMAVERSJON` (5.4). Endring i `backtest.py` utover import derfra. Avrunding av WAPE eller dekning. Endring av `testdata/`. Ny avhengighet eller konfig (R1).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Vanlig produkt | 6 punkter, sum_faktisk > 0 | `wape` = sum_avvik / sum_faktisk, `dekning` = treff / 6 | N/A |
| Ingen salg | 6 punkter med `faktisk` 0 | `wape` = `None`, `dekning` regnes som vanlig | N/A |
| Bare baseline | `backtest_nivaa = sesongnaiv` | metrikk bare for `sesongnaiv`, utenfor *S* | N/A |
| Ingen backtest | `backtest_nivaa = ingen` | `{}`, utenfor *S* | N/A |
| Tom *S* | ingen produkter med `begge` og salg | `m = n = 0`, alle totaler `None` | N/A |
| Snitt ≠ total | to produkter i *S* med ulik sum_faktisk | total WAPE ≠ snittet av WAPE per produkt | N/A |
| `n` | produkt i *S* med `dommer = ets_slaar`, og et utenfor *S* med samme dommer | bare det i *S* telles | N/A |
| Feil form | ≠ 6 punkter, produkt mangler/ekstra, modell mangler/ekstra | — | `KjoringFeil` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/backtest.py` -- `ANTALL_VINDUER` og `BACKTEST_MODELLER` importeres herfra. Uendret.
- `backend/src/prognos/domene/typer.py` -- `BacktestPunkt`, `Produkt` (`dommer`, `backtest_nivaa`), `Sammendrag`, `ModellVerdier`. Legg til `BacktestMetrikk` etter `BacktestPunkt`.
- `backend/src/prognos/domene/pipeline.py` -- `_tomt_sammendrag` blir stående til 5.4. Uendret.
- `backend/src/prognos/domene/feil.py` -- `KjoringFeil`.
- `backend/tests/fasit/test_scenario_fasit.py` -- mønsteret for håndregnet fasit (docstring med utregning, literaler).
- `backend/tests/domene/test_backtest.py` -- hjelpere for `Produkt`; kopier mønsteret ved behov.
- `backend/tests/domene/test_importer.py` -- dekker `metrikker.py` automatisk.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/typer.py` -- `BacktestMetrikk`.
- [x] `backend/src/prognos/domene/metrikker.py` -- ny: `regn_metrikk(punkter) -> BacktestMetrikk`, `lag_metrikker(backtest) -> dict[str, dict[Prognosemodell, BacktestMetrikk]]` og `lag_sammendrag(produkter, metrikker) -> Sammendrag`.
- [x] `backend/tests/fasit/test_backtest_fasit.py` -- ny NFR-5-fasit: håndskrevne heltallspunkter for minst to produkter i *S* med ulik sum_faktisk, ett med `begge` og sum_faktisk = 0, ett med bare baseline og ett med `ingen`. Håndregnet WAPE og dekning per produkt og modell, totalene, `m` og `n`, og at total WAPE ≠ snittet.
- [x] `backend/tests/domene/test_metrikker.py` -- ny: resten av matrisen (tom *S*, `n` utenfor *S*, feil form, determinisme).

**Acceptance Criteria:**
- Given fasitpunktene, when `lag_metrikker` og `lag_sammendrag` kjøres, then er alle felt lik de håndregnede literalene, og produktet med sum_faktisk = 0 og produktet med bare baseline er utenfor *S*.
- Given hele testpakken, when `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` kjøres i PowerShell, then er alt grønt.

## Design Notes

`n` leses fra `Produkt.dommer`, slik AD-4 sier, i stedet for å sammenligne `sum_avvik` på nytt. Da finnes regelen for dommeren bare i 5.3, og pipelinen (metrikker → dommer → rang → sammendrag) kaller `lag_sammendrag` etter at dommeren er satt. Til 5.3 er alle dommere `None`, så `n` = 0. Fasittesten setter dommeren for hånd i `Produkt`.

## Implementation Notes

- `metrikker.py`: `regn_metrikk`, `lag_metrikker` og `lag_sammendrag`. `lag_sammendrag` gir også `KjoringFeil` ved duplikate produkter og ved ulik `sum_faktisk` for de to modellene på et `begge`-produkt. Det håndhever forutsetningen i speccen.
- Fasiten: A og B er i *S* (sum_faktisk 200 og 10), C har `begge` og sum_faktisk 0, D har bare baseline og E har `ingen`. Total ETS-WAPE er 21/210 = 0,1, mens snittet per produkt er 0,48. Utregningen står i docstringen.
- R2, kravet fra Mathias: `test_ingen_salg_gir_wape_none_og_er_utenfor_s` ble sett rød både med `sum_faktisk >= 0` (C tatt med i *S*) og med `wape = 0.0` i stedet for `None`. Hovedsesjonen kjørte begge mutasjonene selv og satte koden tilbake.
- Andre mutasjoner som ga rødt: bare baseline tatt med i *S*, `n` talt utenfor *S*, total WAPE som snitt, lengdesjekken fjernet, modellsjekken fjernet, tom *S* med 0 i stedet for `None`, en endret rad i fasiten (konsistenstesten), og avvik og treff regnet fra P-verdiene (`test_bruker_lagret_avvik_og_i_spenn`). Den siste ble først hevdet rød av implementeringen, men ingen test fanget den før reviewfunn 2 ble rettet.
- PowerShell (R3): 408 tester grønne.

## Spec Change Log

## Review Triage Log

| # | Kilde | Funn | Dom | Rute | Begrunnelse |
|---|---|---|---|---|---|
| 1 | blind | Ingen test sjekker at de håndskrevne fasitradene er konsistente | low | patch | En skrivefeil ville flyttet fasiten stille. Konsistenstest lagt til og sett rød. |
| 2 | blind | Ingen test viser at de lagrede `avvik` og `i_spenn` brukes | medium | patch | Bekreftet: omregning fra P-verdiene var grønn. Test med inkonsistente punkter lagt til og sett rød. |
| 3 | blind | Mangler bevis for at testene var røde | low | avvist | Rettingen er en endring i speccen. Bevisene er ført i Implementation Notes. |
| 4 | blind | Speccen og sprint-status er ikke med i diffen, og statusene er ulike | false | avvist | Diffen gjelder bare `backend/` med vilje. Sprint-status synkes til `done` i siste steg. |
| 5 | blind + edge | `lag_sammendrag` stoler på innholdet i `BacktestMetrikk` (`antall_punkt` 0 gir `ZeroDivisionError`) | false | avvist | Metrikkene kommer bare fra `regn_metrikk`, som krever 6 punkter. AD-3 og AD-4: metrikkene regnes i kjernen og leses aldri tilbake fra DB for å regnes på nytt. |
| 6 | blind + edge | `dommer` sjekkes ikke mot *S* | low | avvist | Dommeren settes i 5.3 fra de samme metrikkene. Før det er alle `None`, og da er `n` = 0 med vilje (Design Notes). Fiksen er en ny vakt. Bør vurderes i 5.3. |
| 7 | blind | `replace` lager et `Produkt` der feltene ikke henger sammen | low | patch | Direkte rettelse: bruker `_produkt("D", 36, None)`. |
| 8 | blind | Hjelperen `_punkter` dekker ikke «i spennet med avvik > 0» | low | avvist | Fasiten dekker tilfellet, og rad 2 er nå også rettet. |
| 9 | blind | `type: ignore` skjuler typer i testene | low | patch | Direkte rettelse med `Prognosemodell` som nøkkel. |
| 10 | edge | Negativ `faktisk` gir negativ WAPE | false | avvist | `ANTALL_MOENSTER = ^[0-9]+$` i `validering.py:21` avviser negativt salg. |
| 11 | edge | Seks punkter med duplikate måneder passerer | false | avvist | `etterbehandle_backtest` krever nøyaktig de 6 siste månedene per produkt og modell. |
| 12 | edge | `backtest_nivaa` utenfor nøklene gir `KeyError` | false | avvist | `BacktestNivaa` er en `Literal` som settes av `klassifiser`. Verdien kan ikke være noe annet. |
| 13 | verification-gap | Ingen hull funnet | — | — | — |

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
