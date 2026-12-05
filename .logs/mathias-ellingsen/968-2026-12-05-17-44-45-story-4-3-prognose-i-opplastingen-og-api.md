# Story 4.3 prognose i opplastingen og API-et

## 2026-12-05 kl. 17:44 — Mathias Ellingsen

### Oppgave
Bygge Story 4.3 med `bmad-build`. Prognose og scenarioer skal kjøres ved opplasting, lagres i samme transaksjon og vises i produktdetaljen. Mathias minnet om kravet i `epics.md`: et unntak fra modellkallet gir `kjoring` med hele stakken logget. Ved godkjenningen ba han om egne tester for F11 (likt svar etter omstart) og for produkter med under 12 måneder (`prognose: []`, `null` i scenariototalene, ingen feil).

### Plan
- Spec: [spec-4-3-prognose-og-scenarioer-i-opplastingen-og-i-api-et.md](../../_bmad-output/implementation-artifacts/spec-4-3-prognose-og-scenarioer-i-opplastingen-og-i-api-et.md), som Mathias godkjente samlet (omtrent 2 600 tokens). De to testkravene er ført inn i den låste delen.
- En subagent undersøkte koden og en annen implementerte. Etterpå kom tre uavhengige gjennomganger (blind, edge case, verification gap) og patcher fra den samme implementeringsagenten.

### Resultat
- **Kjernen:**
  - `domene/modeller.py`: modelloppsettet og `sf.forecast` står i én `try`. Andre unntak gjøres om til `KjoringFeil(...) from e`, mens `KjoringFeil` sendes videre uendret.
  - `pipeline.kjoer` kjører `lag_prognose` og `lag_alle_scenarioer`, og `Kjoreresultat` har fått feltene `prognoser` og `scenarioer`.
- **Databasen:** `SKJEMAVERSJON` er 3. Ny tabell `prognose` med nøkkelen (`datasett_id`, `produkt_id`, `maaned`) og heltallene `p10`/`p50`/`p90`, som ikke kan være NULL. `produkt` har fått `scenario_p10`/`p50`/`p90`, som kan være NULL. `last_inn_datasett` skriver alt i samme transaksjon som før, og `hent_produkt` leser prognosen.
- **API-et:** `PrognosePunkt` og `Scenariototal` har heltall. Produktdetaljen serialiserer de lagrede verdiene uendret.
- **Tester:** ny fil `backend/tests/api/test_prognose_api.py` med blant annet:
  - spiontesten på `StatsForecast.forecast`: 500 `kjoring`, `__cause__` er spionens unntak, stakken ligger i loggen, og ingen rader er lagret;
  - F11 for et `ets`-, et `sesongnaiv`- og et `ingen`-produkt;
  - `ingen`-testen med NULL i alle tre databasefeltene;
  - en AD-9-test som endrer alle tre `scenario_pX` direkte i SQLite;
  - en test av tilbakerulling når selve skrivingen feiler med `IntegrityError`.

  I tillegg nye tester i `test_modeller.py` og `test_oppstart.py` (versjon 2 stopper backend, PRAGMA for `prognose`), og oppdaterte tabell-lister og rad-tellinger i de eksisterende testene.
- **R2:** hver mutasjon ga rødt. Uten `try/except` blir spiontestene røde med `uventet`, og det er gjentatt i hovedøkta. De andre mutasjonene: uten `from e`, `SKJEMAVERSJON` 2, `None` lagret som 0, API-et som summerer selv (P10, P50 og P90 hver for seg), prognosen i egen transaksjon, og prognosen bare i minnet (F11).
- **Gjennomgangen:** 13 funn. 3 er rettet (modelloppsettet inn i `try`, AD-9-testen på alle tre kolonnene, og at tilbakerullingstesten sjekker svaret og `IntegrityError`). 10 er avvist med begrunnelse. Ingenting er utsatt.
- **Endring utenfor kartet:** to låsetester i `test_samtidighet.py` setter serverfristen tilbake til `SERVERFRIST_S` før den siste opplastingen, fordi den ekte pipelinen med prognose bruker mer enn 0,2 s.
- 333 passed i PowerShell uten `PYTHONIOENCODING`. Speccen er `done`, og Story 4.3 står på `review` i `sprint-status.yaml`.
- **Oppfølging samme dag:**
  - Mathias rettet den låste matriseraden «Under 12 måneder» fra 200 til 201, og rettingen er notert i Spec Change Log.
  - Han kjørte testene selv (333 passed) og så på P-101 og P-121 i API-et. Summene for P-101 (767, 839 og 911) stemmer med scenariototalen.
  - Story 4.3 er satt til `done`, og innførselen er skrevet i `docs/ki-logg.md`. Epic 4 står som `in-progress` til retroen.

### Åpne punkter
Ingen.
