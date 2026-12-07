---
title: 'Story 5.3: Dommer, flagget ETS taper og rangering med WAPE'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: '29714dd14db54ffe46cc8fe68b963e06837b42c3'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-5-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Metrikkene fra 5.2 sier ikke Kari om ETS slår baseline for et produkt. Ingenting flagger *ETS taper*, og rangen ser ikke på WAPE, så de svakeste prognosene står ikke øverst.

**Approach:** En ny ren modul `domene/dommer.py` setter `dommer`, `flagg_ets_taper` og `liste_wape` fra metrikkene (AD-7). `domene/rangering.py` setter full FR-19-rang med WAPE sammenlignet som brøk. `lag_sammendrag` får en vakt som krever at dommeren stemmer med metrikkene (punktet i `issues.md`). `backend/tests/data/ets_taper.csv` viser *ETS taper* gjennom de ekte modellene. Koblingen inn i pipeline, DB og API kommer i 5.4.

## Boundaries & Constraints

**Always:**
- `regn_dommer(backtest_nivaa, per_modell)`: `None` når `backtest_nivaa ≠ begge`, ellers `kan_ikke_sammenlignes` når sum_faktisk = 0, ellers heltallene `sum_avvik[ets]` mot `sum_avvik[sesongnaiv]`: mindre gir `ets_slaar`, større `ets_taper`, like `lik`.
- `flagg_ets_taper` = (`dommer == "ets_taper"`). `liste_wape` = `wape` for ETS ved `begge`, for `sesongnaiv` ved `sesongnaiv`, ellers `None`. `prognosemodell` endres aldri (FR-17).
- `sett_dommer` og `lag_sammendrag` deler samme samsvarssjekk mellom produktene og metrikkene (5.2). Avvik gir `KjoringFeil`.
- **Vakt (issues.md, reviewfunn 6 i 5.2):** `lag_sammendrag` gir `KjoringFeil` når `p.dommer ≠ regn_dommer(...)` for et produkt. Da kan `n` ikke bli 0 fordi dommeren ikke er satt, og `n` kan ikke telle et produkt som ikke hører til.
- `sett_rang(produkter, metrikker)`: `rang` = 1…N etter FR-19: (1) flaggede (`flagg_kort_historikk` eller `flagg_ets_taper`) etter `liste_wape` synkende med `None` sist, (2) uflaggede med `None`, (3) resten etter `liste_wape` synkende. Like verdier sorteres på `produkt_id` stigende (`str`). WAPE sammenlignes som `Fraction(sum_avvik, sum_faktisk)` fra metrikkene. Et produkt med `liste_wape ≠ None` uten tilsvarende metrikk, eller med `liste_wape ≠ sum_avvik / sum_faktisk`, gir `KjoringFeil`. Returnerer produktene sortert på `produkt_id`.
- `ets_taper.csv`: ett produkt, 36 måneder, `produkt_id,maaned,antall`, uavhengig av `testdata/`. Gjennom `kjoer` → `lag_backtest` → `lag_metrikker` → `sett_dommer` gir den `ets_taper`, flagget, begge WAPE-tallene og `prognosemodell = "ets"`.
- Modulene importerer ikke `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`. Samme input gir samme output.
- R2: hver AC-test er sett rød. Fasitverdier er uavhengige literaler.
- **Krav fra Mathias ved godkjenning (2026-12-08), hvert med egen test:**
  1. Dommeren sammenligner heltallene `sum_avvik` for de to modellene, aldri WAPE som flyttall (AD-7). Testen skal være rød hvis `regn_dommer` sammenligner `wape` (for eksempel metrikker der `wape`-feltet peker motsatt vei av `sum_avvik`).
  2. Lik `sum_avvik` gir `dommer = "lik"`, verken `ets_slaar` eller `ets_taper`, og `flagg_ets_taper` er `False`. Testen skal være rød både når likhet gir `ets_taper` og når likhet gir `ets_slaar`.

**Never:** Endring i `pipeline.py` utover kallet til `sett_rang` med tomme metrikker. Endring i `Kjoreresultat`, DB, API, `SKJEMAVERSJON` eller `backtest.py`. Avrunding av WAPE. Endring av `testdata/`. Ny avhengighet eller konfig (R1).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| ETS slår / taper / lik | `begge`, sum_faktisk > 0, sum_avvik ets <, >, = baseline | `ets_slaar` / `ets_taper` (flagget) / `lik` (ikke flagget) | N/A |
| Ingen salg | `begge`, sum_faktisk = 0 | `kan_ikke_sammenlignes`, ikke flagget, `liste_wape` `None` | N/A |
| Bare baseline | `sesongnaiv` | `dommer` `None`, aldri flagget, `liste_wape` = baseline-WAPE | N/A |
| Ingen backtest | `ingen` | `dommer` og `liste_wape` `None` | N/A |
| FR-19 | alle tre gruppene, `None` blant flaggede, like WAPE | rekkefølgen over, like på `produkt_id` | N/A |
| Like flyttall | to brøker med samme `float`, ulik `Fraction` | ordnet etter brøken | N/A |
| Feil dommer i sammendrag | `dommer` ≠ `regn_dommer` (også `None` ved `begge`) | — | `KjoringFeil` |
| `liste_wape` uten metrikk | `liste_wape` satt, metrikk mangler eller ulik | — | `KjoringFeil` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/dommer.py` -- ny: `sjekk_samsvar(produkter, metrikker) -> tuple[Produkt, ...]` (flyttet fra `lag_sammendrag`, returnerer sortert på `produkt_id`), `LISTE_MODELL`, `regn_dommer`, `sett_dommer(produkter, metrikker)`. Importerer ikke `metrikker.py`, så det blir ingen sirkel.
- `backend/src/prognos/domene/metrikker.py` -- `lag_sammendrag` bruker `sjekk_samsvar` og `regn_dommer` fra `dommer.py`, og får vakten. Feilmeldingene fra samsvarssjekken beholdes.
- `backend/src/prognos/domene/rangering.py` -- skriv `sett_rang` om etter FR-19 med `metrikker`. Fjern `ValueError` for Epic 5.
- `backend/src/prognos/domene/pipeline.py:69` -- `sett_rang(produkter, {})`; alle `liste_wape` er `None` til 5.4.
- `backend/src/prognos/domene/typer.py` -- `Dommer`, `Produkt`, `BacktestMetrikk`. Uendret.
- `backend/src/prognos/domene/backtest.py` -- `BACKTEST_MODELLER`, `lag_backtest`. Uendret.
- `backend/tests/domene/test_metrikker.py`, `backend/tests/fasit/test_backtest_fasit.py` -- setter dommer for hånd. Testene der dommeren ikke stemmer med metrikkene (f.eks. `ets_slaar` utenfor *S*, eller `None` ved `begge`), må få riktig dommer eller bli tester for vakten. Fasitliteralene endres ikke.
- `backend/tests/domene/test_rangering.py` -- skrives om. `test_wape_avvises_til_epic_5` fjernes.
- `backend/tests/domene/test_backtest.py` -- mønster for `_produkt` med `klassifiser`.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/dommer.py` -- ny modul med `sjekk_samsvar`.
- [x] `backend/src/prognos/domene/metrikker.py` -- bruk `sjekk_samsvar`, legg til dommervakten.
- [x] `backend/src/prognos/domene/rangering.py` og `pipeline.py` -- FR-19 med brøk.
- [x] `backend/tests/data/ets_taper.csv` -- ny, 36 måneder (se Design Notes).
- [x] `backend/tests/domene/test_dommer.py` -- ny: alle fem dommerverdiene med håndskrevne metrikker, `lik` ikke flagget, bare baseline aldri flagget, `liste_wape`-valget, samsvarsfeil, og `ets_taper.csv` gjennom de ekte modellene.
- [x] `backend/tests/domene/test_rangering.py` -- FR-19-liste med alle gruppene, like flyttall, `KjoringFeil`-radene.
- [x] `backend/tests/domene/test_metrikker.py`, `backend/tests/fasit/test_backtest_fasit.py` -- tilpass til vakten, og test vakten (feil dommer og `None` ved `begge` gir `KjoringFeil`).

**Acceptance Criteria:**
- Given `ets_taper.csv`, when den går gjennom kjernen, then er `dommer = "ets_taper"`, `flagg_ets_taper` sant, begge WAPE-tallene ikke `None`, og `prognosemodell = "ets"`.
- Given hele testpakken, when `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` kjøres i PowerShell, then er alt grønt.

## Implementation Notes

- `dommer.py` har `sjekk_samsvar` (flyttet fra `lag_sammendrag` med samme meldinger), `LISTE_MODELL`, `regn_dommer` og `sett_dommer`. `metrikker.py` importerer derfra, så det er ingen sirkel.
- `ets_taper.csv`: produktet `ETS-TAPER`, 2023-11 til 2026-10. Gjennom de ekte modellene: sesongnaiv 0/550, ETS 135/550.
- R2: disse mutasjonene ga rødt, én om gangen: `wape` i stedet for `sum_avvik` (krav 1), `<=` og `>=` ved likhet og flagg ved `lik` (krav 2), aldri flagg (AC-testen), bare baseline uten `liste_wape`, uten `kan_ikke_sammenlignes`, flyttall i stedet for `Fraction`, `None` først blant de flaggede, stigende WAPE, de to `KjoringFeil`-sjekkene i `_broek` og vakten fjernet (alle fem vakttestene).
- 5.2-testene der dommeren ikke stemte med metrikkene, har fått riktig dommer. «`ets_slaar` utenfor *S*» er nå et tilfelle i vakttesten. Fasitliteralene er uendret.
- PowerShell (R3): 438 tester grønne før reviewrettelsene, 440 etter. Rangtesten på ekte metrikker ble sett rød (sesongnaiv lest ved `begge` gir `KjoringFeil`). 135-testen er en ren literal og er ikke sett rød.

## Spec Change Log

## Review Triage Log

| # | Kilde | Funn | Dom | Rute | Begrunnelse |
|---|---|---|---|---|---|
| 1 | blind + edge + vg | `sett_rang` sjekker bare produkter med `liste_wape`. Et produkt som ikke har vært gjennom `sett_dommer`, rangeres stille uten WAPE | low | defer | Ingen kaller når dette i dag: pipelinen sender `{}` med vilje (Design Notes), og ingen produkter har metrikker før 5.4. Ført i `deferred-work.md` som krav til 5.4. |
| 2 | blind + edge | Duplikat `produkt_id` gir dobbel rang i `sett_rang` | false | avvist | Pipelinen bygger produktene med `groupby` over sortert salg, så id-ene er unike. Det samme gjaldt `sett_rang` før endringen. |
| 3 | blind | Vakten sjekker bare `dommer`, ikke `flagg_ets_taper` og `liste_wape` | low | avvist | `n` leses bare fra `dommer`. De to andre feltene settes i samme `replace` i `sett_dommer`. En ny vakt gir mer kode uten at feilen er vist. |
| 4 | blind + edge | Duplikatmeldingen sier «i sammendraget», men kalles også fra `sett_dommer` | low | patch | Direkte rettelse av teksten. Ingen test matcher den. |
| 5 | blind | `_broek` har én melding for flere årsaker, og testene mangler `match` | false | avvist | Verification-gap-laget viste at hver parametrisert rad blir rød når grenen sin fjernes. |
| 6 | blind + edge | ETS-taper-testen sjekker ETS bare som `> 0` og sammenligner `liste_wape` med kodens egen output | low | patch | ETS `sum_avvik` = 135 låses som literal, målt i planleggingen. `liste_wape == ets.wape` beholdes som sjekk av koblingen i `sett_dommer`. |
| 7 | blind | Ingen test kjører `sett_rang` på ekte `lag_metrikker`-output | low | patch | Testen for `ets_taper.csv` sjekker nå også at `sett_rang` gir rang 1 uten feil. |
| 8 | blind + edge | `regn_dommer` er offentlig, men validerer ikke input (`KeyError`) | low | patch | Begge kallerne kjører `sjekk_samsvar` først. Forutsetningen står nå i docstringen. Ingen ny vakt. |
| 9 | edge | `sett_dommer` kopierer en `wape` som ikke stemmer med summene | false | avvist | Metrikkene kommer bare fra `regn_metrikk` (samme vurdering som funn 5 i 5.2). `sett_rang` fanger avviket uansett. |
| 10 | blind | Fixturen har feil type og `type: ignore` | low | patch | Direkte rettelse av typen. |
| 11 | blind | Ingen test viser at `LISTE_MODELL["sesongnaiv"]` velger riktig modell når WAPE-verdiene er ulike | false | avvist | `sjekk_samsvar` avviser en `ets`-nøkkel ved `sesongnaiv`. Byttes modellen til `ets`, gir `test_bare_baseline_aldri_flagget_og_baseline_wape` `KeyError`, altså rødt. |
| 12 | blind | Docstringen i `pipeline.py` er utdatert, og det står ikke at `{}` er midlertidig | low | patch | Kommentar ved kallet som viser til 5.4, og docstringen er oppdatert. |
| 13 | verification-gap | Ingen hull funnet | — | — | — |

## Design Notes

**Vakten.** 5.2 leser `n` fra `Produkt.dommer` (AD-4), så regelen bare finnes i `regn_dommer`. Uten vakt gir en pipeline som kaller `lag_sammendrag` før dommeren er satt, `n = 0` uten feil. Vakten koster én sammenligning per produkt og gjør feilen høylytt. Den gjør scenarioet «`ets_slaar` utenfor *S*» i 5.2-testene umulig. Det blir en vakttest i stedet.

**Brøk.** `float(a/b)` kan være lik for ulike brøker med store tall. `Fraction` gjør rekkefølgen eksakt (AD-7).

**Tomme metrikker i pipelinen.** Til 5.4 har ingen produkter `liste_wape`, så `sett_rang(produkter, {})` gir FR-19 med bare `None`-gruppene, likt dagens rang.

**Konstruert tap (forsøkt i planleggingen).** 12 måneder flatt på 100, så `[40, 35, 50, 60, 80, 120, 150, 140, 90, 70, 55, 45]` to ganger, siste måned 2026-10: sesongnaiv sum_avvik 0, ETS 135, sum_faktisk 550. Sesongnaiv treffer eksakt fordi siste år gjentar året før. ETS blander inn det flate året.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
