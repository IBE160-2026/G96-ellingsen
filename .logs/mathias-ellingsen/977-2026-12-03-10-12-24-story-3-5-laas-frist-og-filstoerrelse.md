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

### Åpne punkter
- Oppdater AD-8 og AD-9 i ARCHITECTURE-SPINE.md: skallet bygger `avvist` for `fil_for_stor`, og en for stor fil gir 413 (beslutningsloggen 2026-12-03). Gjøres med `bmad-correct-course` eller `bmad-architecture`.
- Story 6.3 viser «Kjøringen tok mer enn to minutter og ble stoppet.» ved tidsavbrudd i klienten, mens backend nå sier «Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret.». Avgjør om 6.3 skal bruke backend-meldingen ved 500 `tidsavbrudd`.
- Etter et tidsavbrudd får Kari 409 «En annen opplasting pågår allerede …» til hennes egen forkastede kjøring er ferdig. Avgjør om teksten bør si dette.
- Når Story 3.5 settes til `done`: skriv en ny innførsel i `docs/ki-logg.md`.
