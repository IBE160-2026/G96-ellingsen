# Story 6.1: API-klient og dashbordskall

## 2026-12-08 kl. 14:02 — Mathias Ellingsen

### Oppgave
Kjøre `bmad-build` for Story 6.1 (API-klient, kontrakt og dashbordskall med designtokens). Først skulle tiltak 1 fra Epic 5-retroen inn som fast regel i `AGENTS.md`: reviewen kjører minst én av mutasjonene som implementeringen sier ga rød test, og alltid den som gjelder et akseptkriterium.

### Plan
- Regelen inn i `AGENTS.md` og tiltaket satt til `done` i `sprint-status.yaml`.
- En subagent kompilerte `epic-6-context.md`. To subagenter undersøkte frontend, API-skjemaene, DESIGN.md og EXPERIENCE.md.
- Speccen skrevet: [spec-6-1](../../_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md).

### Resultat
- `AGENTS.md` har en ny regel fra retroen for Epic 5 (tiltak 1). Tiltak 13 i `sprint-status.yaml` er `done`.
- `_bmad-output/implementation-artifacts/epic-6-context.md` er ny.
- Speccen er godkjent av Mathias, er på omtrent 3 000 tokens (holdt samlet etter eget valg) og har status `ready-for-dev`. Story 6.1 er `ready-for-dev` og epic 6 er `in-progress` i `sprint-status.yaml`.
- To endringer fra Mathias er skrevet inn i den låste delen:
  1. `npm test` skal ikke kreve at backend kjører. Kontrakttesten starter selv en backend på port 8001 mot en midlertidig database, og README skal si det.
  2. shadcn `input` og `select` legges ikke til i 6.1 (R1). Det er ført i `deferred-work.md` at de kommer i 6.2 og 6.4.
- Undersøkelsen fant at seed-datasettet har `backtest_nivaa` `ingen`, `sesongnaiv` og `begge`, og at Node gir «nov. 2026», «7,4 %» og «1 110» med hardt mellomrom. Tidspunktet må bygges med `formatToParts` for å få «kl. 09.42».
- Ingen kode er endret ennå.

### Åpne punkter
- Implementere Story 6.1 i en ny `bmad-build`-økt (speccen er `ready-for-dev`).
- EXPERIENCE.md har ingen mal for `aria-label` på grafen ved historikknivå *ingen*, selv om arkitekturen sier at den skal ligge i `tekster.ts`. Avgjøres i 6.5.
