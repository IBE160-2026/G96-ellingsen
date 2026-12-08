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
