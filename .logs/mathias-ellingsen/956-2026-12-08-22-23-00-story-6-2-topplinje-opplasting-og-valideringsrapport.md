# Story 6.2: Topplinje, opplasting og valideringsrapport

## 2026-12-08 kl. 22:23 — Mathias Ellingsen

### Oppgave
Fullføre `bmad-build` for Story 6.2 etter at forrige økt ble avbrutt etter rettelsene fra review runde 1. Tre ting gjensto: hele e2e-pakken og UJ-4-testen alene, R2-mutasjoner for de nye e2e-testene, og backend-testene med tidtaking.

### Plan
- Spec: [spec-6-2-topplinje-opplasting-og-valideringsrapport.md](../../_bmad-output/implementation-artifacts/spec-6-2-topplinje-opplasting-og-valideringsrapport.md). Implementering og review runde 1 ble gjort i den avbrutte økten, som ikke ble logget.
- Påstandene i Implementation Notes ble regnet som ikke bevist og kjørt på nytt i PowerShell (`Remove-Item Env:PYTHONIOENCODING` først, R3).
- Hver mutasjon gjøres på en sikkerhetskopi, og koden gjenopprettes byte for byte før sluttverifiseringen.

### Resultat
- `npx playwright test`: 22/22 grønne. UJ-4 (`e2e/opplasting.spec.ts:203`) alene: grønn, så den avhenger ikke av rekkefølgen.
- R2-mutasjoner:
  - `>` byttet med `>=` i `components/dashbord.tsx` gjorde «nøyaktig 10 MB sendes» rød (`toHaveText`). «Over 10 MB» var fortsatt grønn.
  - `setAvvisning(null)` fjernet fra `velg` gjorde «samme fil to ganger …» rød på `[data-feilliste]` (linje 463).
  - `hendelse.target.value = ""` fjernet i `components/topplinje.tsx` gjorde den samme testen rød på `toHaveJSProperty("value", "")` (linje 456). Sjekken lå alt i testen.
- Sluttverifisering etter gjenopprettingen: `tsc --noEmit` uten feil, `npm test` 167/167, `npx playwright test` 22/22, `uv run pytest` 477 passed og 1 skipped på 167 s (170,8 s veggtid). Det er under grensen på 2 × 165 s.
- Implementation Notes i speccen er rettet (pytest-tid 167 s) og utvidet med kjøringen fra denne økten. Speccen står på `done`, og sprintstatus står på `review`.
- `issues.md`: de to punktene fra 6.1 (`exact: true` og test av `sporringer.ts`) og punktet om at 6.2 skal implementeres er lukket. Servere ble ikke startet etter testene.

### Åpne punkter
- Walkthrough av Story 6.2 (står på `review`). Sett den til `done` i sprintstatus, og skriv en innførsel i `docs/ki-logg.md`.
- 6.3: GET-feil vises ikke. Feilet detalj gir `Skeleton` uten slutt, og feilet liste gir en tom velger (`deferred-work.md`, reviewfunn 9).
- 6.3: Ventende fokus blir hengende når 409/500/*Ingen kontakt* kommer uten `<h2>` (`deferred-work.md`, reviewfunn 10).
