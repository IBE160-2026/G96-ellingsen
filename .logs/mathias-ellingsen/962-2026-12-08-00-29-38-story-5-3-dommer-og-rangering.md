# Story 5.3: dommer, flagget ETS taper og rangering med WAPE

## 2026-12-08 kl. 00:29 — Mathias Ellingsen

### Oppgave
Bygge Story 5.3 med `bmad-build` og vurdere punktet i `issues.md` om en sjekk av at dommeren stemmer med mengden *S* (reviewfunn 6 i 5.2).

### Plan
- Spec: [spec-5-3-dommer-flagget-ets-taper-og-rangering-med-wape.md](../../_bmad-output/implementation-artifacts/spec-5-3-dommer-flagget-ets-taper-og-rangering-med-wape.md). Mathias godkjente hele speccen med vakten og la til to krav, hvert med egen test:
  1. Dommeren sammenligner heltallene `sum_avvik`, aldri WAPE som flyttall.
  2. Lik `sum_avvik` gir `lik` og ingen flagg.
- Før speccen ble skrevet, prøvde jeg serien for `ets_taper.csv` mot de ekte modellene.
- Implementering ved subagent. Review med tre lag (blind, edge case, verification gap), og rettelsene ble gjort av samme subagent.

### Resultat
- Ny `backend/src/prognos/domene/dommer.py`:
  - `sjekk_samsvar` er flyttet hit fra `lag_sammendrag`.
  - `LISTE_MODELL`.
  - `regn_dommer` sammenligner heltallene `sum_avvik`.
  - `sett_dommer` setter `dommer`, `flagg_ets_taper` og `liste_wape`.
- `metrikker.py`: `lag_sammendrag` har fått en vakt som gir `KjoringFeil` når `dommer` ikke er lik `regn_dommer`. Dette løser issues-punktet om dommeren mot *S*.
- `rangering.py`: `sett_rang(produkter, metrikker)` følger FR-19 og sammenligner WAPE som `Fraction`. `pipeline.py` kaller den med `{}` til 5.4.
- `backend/tests/data/ets_taper.csv` har 12 flate måneder og deretter et sesongmønster som gjentas to ganger. ETS får `sum_avvik` 135 og sesongnaiv 0, av 550. Dette løser punktet fra 2026-11-17 om en konstruert serie.
- Tester:
  - `test_dommer.py` er ny.
  - `test_rangering.py` er skrevet om.
  - 5.2-testene har fått dommere som stemmer med metrikkene. Fasitliteralene er uendret.
  - Mutasjonene er ført i speccen (R2).
- Review: 13 funn. 6 ble rettet direkte, 6 avvist og 1 utsatt til 5.4 (`deferred-work.md`). Triageloggen står i speccen.
- PowerShell (R3): 440 tester grønne. Mathias kjørte testene selv fra `backend/` (440 bestått), og Story 5.3 er nå `done` i sprint-status.
- Ny innførsel i `docs/ki-logg.md`. Koden ligger i `16d41af`.

### Åpne punkter
- Story 5.4: når `{}` fjernes fra `sett_rang`-kallet, må `sett_rang` kreve fullt samsvar med metrikkene (`deferred-work.md`, reviewfunn 1).
