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

## 2026-12-08 kl. 14:26 — Mathias Ellingsen

### Oppgave
Implementere Story 6.1 fra speccen (`bmad-build`): zod-kontrakt og API-klient, spørringer, `format.ts`, `tekster.ts`, designtokens og dashbordskall.

### Plan
- Spec: `_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md`. Baseline er `f80dcb2`.
- Implementering i en subagent, så tre uavhengige reviewere (Blind Hunter, Edge Case Hunter og Verification Gap), triage og retting i samme subagent.

### Resultat
- Nye filer:
  - i `frontend/lib/`: `api/skjema.ts`, `api/klient.ts`, `api/sporringer.ts`, `format.ts` og `tekster.ts`
  - tester: `format`, `klient`, `tekster`, `tema` og `kontrakt`
- Endret:
  - `globals.css`: tokenene fra DESIGN.md, bare lys modus, ingen skygger og global fokusring
  - `button.tsx`: `dark:`, ringer og `outline-none` fjernet
  - `page.tsx`: skall med header, main, skjult h1 og `data-omraade`-plasser
  - `forside.spec.ts`, `package.json` (`zod ~4.6.7` og `@tanstack/react-query ~5.108.7`) og README
- Kontrakttesten starter selv backend på 8001 mot en midlertidig mappe. Den stopper straks hvis 8001 allerede svarer, eller hvis `uv` mangler.
- Review: 26 funn, ført i Review Triage Log.
  - 13 rettet, blant dem disse:
    - 201 uten `datasett_id` gir `ingen_kontakt`
    - `Advarsel` parses ikke-tom mot ekte backend
    - `skipToken` i hookene
    - de faste tekstene testes mot en uavhengig kopi
    - vakten i `tema.test` leser alle filer i `components/ui/`
  - 3 utsatt til `deferred-work.md`: prefiksinvalidering (6.2), `retry: 3` (6.3/6.5) og test av `sporringer.ts`
  - resten avvist med begrunnelse
- R2: reviewen kjørte mutasjonen der `encodeURIComponent` er fjernet, på nytt. 3 røde, slik implementeringen oppga. Fila ble tilbakestilt.
- Verifisert i PowerShell uten `PYTHONIOENCODING`:
  - `npm test`: 143 grønne, 11 s
  - `tsc`: ingen feil
  - Playwright: 6 grønne
  - `uv run pytest`: 477 grønne og 1 hoppet over, 172 s. Under 2× fra 165 s, så ikke noe funn etter tiltak 2.
- Speccen er `done`. Storyen står på `review` i sprint-status.

### Åpne punkter
- Walkthrough av Story 6.1, sett den til `done` og skriv innførsel i `docs/ki-logg.md`.
- 6.2: `invalidateQueries` på `['datasett']` må ha `exact: true` (`deferred-work.md`).
- 6.3/6.5: avgjør `retry` i TanStack Query. Standarden 3 gir *Ingen kontakt* etter ~7 s og prøver 404 på nytt (`deferred-work.md`).
- Første story som bruker hookene, tester `sporringer.ts` (`error.utfall`, nøklene) (`deferred-work.md`).

## 2026-12-08 kl. 14:31 — Mathias Ellingsen

### Oppgave
Sette Story 6.1 til `done` etter at Mathias selv hadde kjørt `npm test` og Playwright grønt. Føre valget om `button.tsx` i beslutningsloggen og skrive innførsel i `docs/ki-logg.md`.

### Plan
- Ny rad i beslutningsloggen. Story 6.1 satt til `done` i sprint-status. Ny innførsel i ki-loggen.

### Resultat
- Ny rad i `docs/research/research-plan.md`: `dark:`, `outline-none` og ringene på `aria-invalid` og `destructive` er bevisst fjernet fra `button.tsx` (R1).
- `sprint-status.yaml`: `6-1-…` er `done`.
- Ny innførsel i `docs/ki-logg.md`.
- Koden og dokumentene ligger i `f47dcd7`.

### Åpne punkter
- Ingen nye. De tre utsatte funnene for 6.2, 6.3/6.5 og `sporringer.ts` står fortsatt åpne i `issues.md`.
