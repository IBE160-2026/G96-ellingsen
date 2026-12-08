# Story 6.3: rapport ved feilet kjøring

## 2026-12-08 kl. 23:05 — Mathias Ellingsen

### Oppgave
Implementere Story 6.3 fra speccen med `bmad-build`: røde rapporter for *Kjøring feilet* (409/500/tidsavbrudd) og *Ingen kontakt*, visning av GET-feil, bytte som går tilbake ved feil, og nullstilling av ventende fokus. De to utsatte punktene fra 6.2 skulle lukkes.

### Plan
- Spec: [spec-6-3-rapport-ved-feilet-kjoering-opptatt-tjeneste-tidsavbrudd-og-ingen-kontakt.md](../../_bmad-output/implementation-artifacts/spec-6-3-rapport-ved-feilet-kjoering-opptatt-tjeneste-tidsavbrudd-og-ingen-kontakt.md). Baseline er `bef25b144fa0a398c1cf73359daddf45819018a7`.
- En subagent implementerte. Etterpå reviewet tre uavhengige lag (Blind Hunter, Edge Case Hunter og Verification Gap), og funnene ble triagert. Patchene gikk tilbake til den samme subagenten.

### Resultat
- `frontend/components/dashbord.tsx`:
  - `avvisning` er erstattet av unionen `roed` med variantene `avvist`, `feilet` og `ingenKontakt`.
  - `velg` henter før valget lagres, og velgeren går tilbake ved feil. `sisteValg`-ref-en forkaster svar på eldre valg.
  - Etter en 201 brukes `fetchQuery` og `getQueryState`.
  - GET-feil ved første innlasting gir *Ingen kontakt*, og «Lukk» henter på nytt (valg A).
  - Fokus nullstilles alltid.
- `frontend/e2e/feil.spec.ts` er ny og har 21 tester. «Andre utfall»-løkka og tidsavbruddstesten i `opplasting.spec.ts` er fjernet.
- Patcher fra reviewen:
  - `henter` er bare `proeverIgjen`. Det hindrer at rapporten blinker og at fokus flyttes ved `refetchOnWindowFocus`.
  - `lukk` henter lista på nytt når `liste.isError`, slik at det nye datasettet kommer med etter en 201 der lista feilet.
  - Nye tester: overlappende bytter, en opplasting under et bytte, 404, og «Lukk» som feiler igjen.
  - Kommentaren øverst i `dashbord.tsx` er oppdatert.
- R2: M1–M4 og M6–M9 er sett røde. M5 (fokus-nullstillingen fjernet) gir 0 røde. Reviewen kjørte M4 på nytt selv og fikk 3 røde (regelen fra retroen etter Epic 5).
- Verifisert i PowerShell uten `PYTHONIOENCODING`:

  | Kjøring | Resultat |
  |---|---|
  | `npm test` | 167/167 |
  | `tsc` | ingen feil |
  | `npx playwright test` | 39/39 |
  | `uv run pytest` | 477 grønne, 1 hoppet over, 169 s (under 2 × 165 s) |
- Speccen står på `done`, og sprintstatusen for 6.3 på `review`. Triageloggen står i speccen. De to punktene fra 6.2 er `resolved` i `deferred-work.md`, og to nye punkter er ført der.

### Åpne punkter
- M5: fokus-nullstillingen er ikke bevist av noen test, fordi alle veier som setter fokus, nå har et mål. Mathias avgjør om det holder (`deferred-work.md`).
- En frakoblet nettleser (`networkMode: "online"`) kan sette GET-spørringene på pause uten feil, så lasteboksen står uten slutt. Det fantes før 6.3, er ikke verifisert, og saken avgjøres med `context.setOffline(true)` (`deferred-work.md`).
- Story 6.3 står på `review`. Etter Mathias' gjennomgang settes den til `done`, og det føres en innførsel i `docs/ki-logg.md`.

## 2026-12-08 kl. 23:13 — Mathias Ellingsen

### Oppgave
Mathias tok stilling til de to utsatte reviewfunnene. Fokus-nullstillingen skal fjernes, fordi den ikke kan bevises med en test. Spørringene skal få `networkMode: "always"` (NFR-1), med en Playwright-test som er sett rød uten innstillingen. Begge valgene skal føres i beslutningsloggen, og punktene skal lukkes.

### Plan
- Fjerne nullstillingen i fokus-effekten og beholde testen for hengende fokus.
- Sette `networkMode: "always"` i alle `*Sporring`, og teste med en side der nettleseren melder at den er frakoblet. `addInitScript` setter `navigator.onLine` til `false` og sender `offline`. `context.setOffline` ville også stoppet forespørslene til backend.
- Føre to nye rader i beslutningsloggen, lukke punktene i `deferred-work.md` og `issues.md`, og kjøre alle testene.

### Resultat
- `frontend/components/dashbord.tsx`: fokus-effekten er tilbake til `if (maal) { maal.focus(); setFokus(null); }`.
- `frontend/lib/api/sporringer.ts`: `networkMode: "always"` i de fire `*Sporring`.
- `frontend/e2e/feil.spec.ts`: ny test, «dashbordet laster når nettleseren melder at den er frakoblet». Den er grønn med innstillingen og rød uten (kjørt i PowerShell, fila gjenopprettet etterpå).
- `docs/research/research-plan.md`: to nye rader i beslutningsloggen. `deferred-work.md` har fått `resolved` på begge punktene. Speccen har fått seksjonen «Etter reviewen: beslutninger fra Mathias».
- Testene i PowerShell uten `PYTHONIOENCODING`:

  | Kjøring | Resultat |
  |---|---|
  | `npm test` | 167/167 |
  | `tsc` | ingen feil |
  | `npx playwright test` | 40/40 |
  | `uv run pytest` | 477 grønne, 1 hoppet over, 172 s |

### Åpne punkter
- Opplastingen (`useMutation` i `dashbord.tsx`) bruker fortsatt `networkMode: "online"`. Melder nettleseren at den er frakoblet, kan opplastingen bli stående på pause bak sløret. Det er ikke testet. Mathias avgjør om den skal få den samme innstillingen.
- Story 6.3 står på `review`. Etter gjennomgangen settes den til `done`, og det føres en innførsel i `docs/ki-logg.md`.

## 2026-12-08 kl. 23:19 — Mathias Ellingsen

### Oppgave
Mathias besluttet at opplastingen også skal ha `networkMode: "always"` (NFR-1), med en test som er sett rød uten innstillingen. Beslutningen skal føres i beslutningsloggen, og testene kjøres på nytt. Når alt er grønt, settes Story 6.3 til `done`, og det skrives en innførsel i `docs/ki-logg.md`.

### Plan
- Sette `networkMode: "always"` i `useMutation` i `dashbord.tsx`. Init-skriptet flyttes til hjelperen `meldFrakoblet` i `e2e/feil.spec.ts`, og det legges til en test for opplasting.
- R2-kjøring uten innstillingen, ny rad i beslutningsloggen og full testkjøring.

### Resultat
- `frontend/components/dashbord.tsx`: opplastingen har `networkMode: "always"`, og `retry: 0` står fortsatt (FR-7).
- `frontend/e2e/feil.spec.ts`: ny test, «opplastingen gir godkjent rapport når nettleseren melder at den er frakoblet». Den er grønn med innstillingen og rød uten (sløret ble stående), kjørt i PowerShell med fila gjenopprettet etterpå.
- Ny rad i beslutningsloggen, og et notat i speccen.
- Testene i PowerShell uten `PYTHONIOENCODING`:

  | Kjøring | Resultat |
  |---|---|
  | `npm test` | 167/167 |
  | `tsc` | ingen feil |
  | `npx playwright test` | 41/41 |
  | `uv run pytest` | 477 grønne, 1 hoppet over, 171 s |
- Story 6.3 er `done` i `sprint-status.yaml`, og innførselen står i `docs/ki-logg.md`. Koden ligger i `2e064eb`.

### Åpne punkter
Ingen.
