# Story 3.6: Lese-endepunkter og gjenåpning etter omstart

## 2026-12-03 kl. 10:40 — Mathias Ellingsen

### Oppgave
Bygge Story 3.6 med `bmad-build`: de fire GET-endepunktene etter AD-9, slik at Kari kan åpne et lagret datasett igjen etter omstart uten å laste opp på nytt (FR-6, F11, F13, NFR-3). Mathias krevde ved godkjenningen at speccen dekker spesialtegn i `produkt_id` (som `/`), norsk 404, en F11-test som starter appen på nytt mot samme databasefil, og produktlisten sortert på `rang`. README skulle få en kort merknad om at backend-testene må kjøres fra `backend/`.

### Plan
- `epic-3-context.md` ble kompilert på nytt, fordi `epics.md` var endret etter den (subagent).
- Spec: [spec-3-6-lese-endepunkter-og-gjenaapning-etter-omstart.md](../../_bmad-output/implementation-artifacts/spec-3-6-lese-endepunkter-og-gjenaapning-etter-omstart.md). Den ble beholdt hel på om lag 2000 tokens, etter Mathias' valg.
- Implementeringen ble gjort av en subagent, og koden ble deretter gjennomgått av tre uavhengige lag (Blind Hunter, Edge Case Hunter og Verification Gap).

### Resultat
- **Ny `backend/src/prognos/db/lesing.py`:** fire lesefunksjoner som bare bruker `select`. De kjører ikke pipelinen og tar ikke låsen. En `id` utenfor 1..2⁶³−1 gir `None` uten at databasen spørres.
- **`api/skjema.py`:** svarmodellene etter AD-9. `opplastet` sendes som ISO 8601 med `Z` og alltid seks siffer for mikrosekunder.
- **`api/datasett.py`:** fire GET-ruter. Ukjent datasett gir 404 «Fant ikke datasettet.», og ukjent produkt gir 404 «Fant ikke produktet.». Produktdetaljen har foreløpig `prognose: []`, `scenariototal: null` og `backtest: {sesongnaiv: null, ets: null}`.
- **Tester:** de nye testene ligger i `tests/api/test_lesing.py` og `tests/api/test_gjenaapning.py`.
  - F11 lager appen på nytt mot samme databasefil.
  - F13 sammenligner opplasting med komma og med semikolon.
  - En pipelinespion, en test for låsen og en for spesialtegn (`/`, mellomrom, `%`, `?#`, æøå).
  - Implementeringsagenten oppgir at hver ny test ble sett rød mot en bevisst feil i koden (R2).
- **Endret test:** `test_feilsvar.py` sjekket 405 med `GET /api/datasets`. Den ruten finnes nå, så testen bruker `DELETE`.
- **README** (*Tester*): merknaden forklarer hva som skjer fra rotmappa. Uten miljø gir det «Failed to spawn: pytest». Med miljøet aktivert starter pytest uten innstillingene fra `backend/`, og mange tester feiler. Atferden er prøvd i PowerShell (R3).
- **Review runde 1:** tre funn ble rettet direkte: `id` som gir overflow (500 → 404), seks siffer for mikrosekunder, og tester av P-101 og av lagrede `dommer`, `flagg_ets_taper` og `liste_wape`. Ni funn ble avvist med begrunnelse, og ingen ble utsatt. Begrunnelsene står i triageloggen i speccen.
- `uv run pytest` i PowerShell uten `PYTHONIOENCODING` gir 252 passed.
- Speccen står som `done`.
- Etterpå kjørte Mathias testene selv (252 passed). Story 3.6 er satt til `done` i sprint-status, og det er lagt til en innførsel i `docs/ki-logg.md`.
- `epics.md`, Story 6.4: nytt Given/When/Then og en ny Playwright-test i testlista. `produkt_id` med `%2F`, mellomrom og æøå skal virke gjennom Next-proxyen (Mathias 2026-12-03).
- To punkter i `issues.md` er lukket (gjennomgangen av 3.6 og `%2F` gjennom proxyen).

### Åpne punkter
Ingen nye.
