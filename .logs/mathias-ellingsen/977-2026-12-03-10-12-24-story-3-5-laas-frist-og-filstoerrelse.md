# Story 3.5: lås, serverfrist og filstørrelse

## 2026-12-03 kl. 10:12 — Mathias Ellingsen

### Oppgave
Bygge Story 3.5 med `bmad-build`. Målet er at bare én opplasting kjører om gangen, at kjøringen har en serverfrist, og at filer over 10 MB avvises. Mathias ba om å følge tegnsettregelen fra retroen for Epic 2 og om at `proxyClientMaxBodySize` settes slik at meldingen om filstørrelse når frem gjennom frontend.

### Plan
- Kompilerte `epic-3-context.md` på nytt, fordi `epics.md` var nyere enn den lagrede konteksten.
- Skrev spec: [spec-3-5-en-opplasting-om-gangen-og-serverfrist.md](../../_bmad-output/implementation-artifacts/spec-3-5-en-opplasting-om-gangen-og-serverfrist.md). Mathias avgjorde tre spørsmål:
  - En for stor fil gir status `avvist` og HTTP 413 med den nye koden `fil_for_stor`.
  - Serverfristen gir sin egen melding om tidsavbrudd.
  - Proxygrensen er 11 MB, og et nytt krav i Story 6.2 sjekker filstørrelsen i frontend.
- Ved godkjenning la Mathias til to krav, hvert med egen test: helse og GET svarer mens en opplasting kjører, og låsen slippes etter alle utfall.
- Implementasjon og review ble gjort med subagenter. Reviewen hadde tre lag og én runde, og fire funn ble rettet.

### Resultat
- **Backend:**
  - `konstanter.py` har `SERVERFRIST_S = 110` og `MAKS_FILSTOERRELSE = 10 * 1024 * 1024`.
  - Låsen er en `asyncio.Lock` i `app.state.innlastingslaas`, laget i `lag_app`. Fristen kan sendes inn som `lag_app(db_sti, serverfrist_s=…)`.
  - `last_inn_datasett(motor, innhold, filnavn, laas, frist_s)` svarer straks `opptatt` hvis låsen er tatt. Ellers venter den på pipelinen med `asyncio.wait` og forkaster resultatet ved tidsavbrudd.
  - Låsen holdes til pipelinetråden er ferdig, også ved tidsavbrudd og når ruten avbrytes. Et unntak i tråden etter tidsavbruddet logges med stakk.
  - Ruten leser høyst grensen + 1 byte og gir 413 `avvist`/`fil_for_stor` før låsen tas. Statuskodene er 409, 413, 422 og 500.
- **Frontend:** `next.config.ts` har `proxyClientMaxBodySize: 11 * 1024 * 1024`. Det er en ny vitest-test og to nye Playwright-tester gjennom proxyen: nøyaktig 10 MB gir 201, og grensen + 1 byte gir 413 med meldingen ordrett.
- **Tester:** de nye testfilene er `tests/api/test_samtidighet.py` og `tests/api/test_filstoerrelse.py`, i tillegg til e2e-testen `e2e/filstoerrelse.spec.ts`. Alle AC-testene er sett røde mot en mutasjon av koden (R2).
- **Dokumenter:**
  - Beslutningsloggen har en ny rad om 413/`fil_for_stor` (avvik fra AD-8 og AD-9), meldingen ved tidsavbrudd og proxygrensen.
  - `epics.md` har et nytt akseptkriterium og en ny test i Story 6.2.
- **Verifisert i PowerShell** etter `Remove-Item Env:PYTHONIOENCODING` (R3): pytest ga 211 grønne, vitest 16 grønne og Playwright 6 grønne.
- **Review:** 4 funn ble rettet (test av avbrutt rute, 10 MB gjennom proxyen, AD-8 i beslutningsloggen, testlinjen i 6.2). De øvrige ble avvist med begrunnelse i triageloggen i speccen.
  - Etter reviewen er det kjent at Starlette spooler hele kroppen til disk før ruten leser den. Forespørsler direkte mot port 8000 har derfor ingen grense for hvor mye som skrives til disk. Minnet er likevel avgrenset, og backend lytter bare på 127.0.0.1.
- Storyen står som `review` i sprint-status. Speccen er `done`. Punktet om filstørrelse fra Story 3.4 i `issues.md` er lukket.

### Avgjørelser etter presentasjonen
Mathias kjørte testene selv og bestemte:
1. AD-8 og AD-9 oppdateres samlet med `bmad-correct-course` etter Epic 3, sammen med 400-avviket fra Story 3.4.
2. Begge tekstene for tidsavbrudd beholdes. Backend-meldingen vises ved serverfristen, og EXPERIENCE-teksten bare når klientens grense på 120 s slår inn. Story 6.3 i `epics.md` er delt i to akseptkriterier og har fått en tilpasset testlinje.
3. 409-meldingen er nå «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.»:
   - Testen i `test_samtidighet.py` ble endret først og var rød (3 failed) mot den gamle koden. Deretter ble `OPPTATT_MELDING` endret, og pytest ga 211 grønne.
   - `epics.md` (3.5 og 6.3), `epic-3-context.md` og speccen er oppdatert, med en innførsel i Spec Change Log.
   - Endringen er ført i beslutningsloggen.
4. Det godtas at hele kroppen spooles til disk ved direkte opplasting til port 8000. Det er ført i beslutningsloggen.

Story 3.5 er satt til `done`, og innførselen i `docs/ki-logg.md` er skrevet. Koden og dokumentene ligger i `51ea528`.

### Åpne punkter
- AD-8 og AD-9 i ARCHITECTURE-SPINE.md oppdateres samlet med `bmad-correct-course` etter Epic 3: 400 fra 3.4, og 413 og skallbygd `avvist` fra 3.5.
- 409-teksten i EXPERIENCE.md (*Faste tekster*) skal endres til «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.» gjennom riktig workflow. Den kan tas med i samme `bmad-correct-course`.
