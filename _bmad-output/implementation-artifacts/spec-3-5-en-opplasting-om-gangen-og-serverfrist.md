---
title: 'Story 3.5: Én opplasting om gangen og serverfrist'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_commit: '6436997339a65d4aaa071ecc40d6df97a5295be4'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `POST /api/datasets` har ingen lås, ingen frist og ingen grense for filstørrelse. To opplastinger kan kjøre samtidig. En kjøring som henger, kan lagre etter at klienten har gitt opp, og da er «Ingenting er lagret» usant. `await fil.read()` leser hele fila, og Next-proxyen avkorter kropper over 10 485 760 byte uten å si fra.

**Approach:** Ruten leser høyst `MAKS_FILSTOERRELSE + 1` byte og avviser en for stor fil før låsen og pipelinen. `last_inn_datasett` tar en prosessvid `asyncio.Lock` (409 `opptatt` hvis den er tatt) og en frist (`SERVERFRIST_S = 110`, kan sendes inn). Ved tidsavbrudd forkastes resultatet, og låsen holdes til pipelinetråden er ferdig. `proxyClientMaxBodySize` settes i `next.config.ts`.

## Boundaries & Constraints

**Always:**
- Konstanter i `konstanter.py`: `SERVERFRIST_S = 110` og `MAKS_FILSTOERRELSE = 10 * 1024 * 1024`. Ingen miljøvariabler.
- `last_inn_datasett(motor, innhold, filnavn, laas, frist_s=SERVERFRIST_S)`. Er `laas.locked()`, svares det straks `opptatt` uten å vente. Ellers tas låsen før pipelinen og slippes når både pipelinetråden og skrivingen er ferdige, også ved avvist, feilet, unntak og tidsavbrudd.
- Tidsavbrudd: pipelinen har brukt mer enn `frist_s`, så resultatet forkastes uten skriving, og svaret er 500 `{rapport}` med `feilet` og `tidsavbrudd`. Tråden får kjøre ferdig. Et unntak fra den etterpå logges med stakk og gir ingen advarsel om et unntak som aldri ble hentet.
- `opptatt` → 409 `{rapport}`, `feilet`, med meldingen ordrett: «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.» (Mathias, 2026-12-03, etter review: erstatter teksten fra EXPERIENCE.md, se beslutningsloggen)
- `tidsavbrudd`-meldingen (Mathias, 2026-12-03), ordrett: «Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret.»
- **For stor fil** (Mathias, 2026-12-03): status `avvist`, HTTP **413** `{rapport}`, ny `Feilkode` `fil_for_stor`, `rader = []`, tellerne 0. Meldingen ordrett: «Fila er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen.» Skallet bygger denne `avvist`-rapporten før låsen og pipelinen. 413 avviker fra AD-9 og føres som ny rad i beslutningsloggen, sammen med koden og meldingen.
- **Proxygrensen** (Mathias, 2026-12-03): `proxyClientMaxBodySize: 11 * 1024 * 1024`. Filer over 11 MB gir fortsatt `ugyldig_forespoersel` gjennom proxyen. Derfor får Story 6.2 i `epics.md` et nytt akseptkriterium: frontend sjekker størrelsen før opplasting mot en konstant lik `MAKS_FILSTOERRELSE` og viser *Fil avvist* med den samme meldingen ordrett, uten å sende forespørselen.
- `/api/health` og all lesing tar aldri låsen. **Egen test** (Mathias, ved godkjenning): mens en opplasting holder låsen (pipelinen venter på en `threading.Event`), svarer `GET /api/health` 200 og andre GET-forespørsler svarer uten å vente. Lese-endepunktene kommer i 3.6, så testen bruker `/openapi.json` og en GET-testrute lagt til i testappen. Opplastingen er fortsatt ikke ferdig etter svarene.
- **Låsen slippes etter alle utfall** (Mathias, ved godkjenning): én egen test per utfall, altså godkjent, avvist, `kjoring`, `uventet` og `tidsavbrudd` (etter at tråden er ferdig). Hver test sjekker at neste opplasting av `syntetisk.csv` gir 201, ikke 409.
- `experimental.proxyClientMaxBodySize` i `next.config.ts` er satt over grensen pluss multipart-overhead (beslutningsloggen 2026-12-03). Den nye linjen er bestilt der (R1).
- Tegnsettregelen: alle meldinger med æ, ø og å testes mot literaler i testen. All fil-I/O har `encoding=` eller bruker bytes. Logging testes i samme prosess.
- R2: hver AC-test skal ha vært sett rød, også testen for filstørrelse uten sjekken. R3: kommandoene kjøres i PowerShell.

**Never:** Seed (3.7) eller GET-endepunkter (3.6). Sjekk av filstørrelse i frontend (Epic 6). Avbrudd av pipelinetråden. Nye avhengigheter. Endring av `testdata/`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Resultat |
|---|---|---|
| Tidsavbrudd | frist 0,2 s, pipelinen venter på en `threading.Event` | 500 `tidsavbrudd`, 0 rader |
| Samtidige | A holder låsen, B poster | B 409 `opptatt`, A 201 |
| Etter tidsavbrudd | tråden kjører fortsatt | ny POST 409, og når tråden er ferdig: 201 |
| Helse under kjøring | A holder låsen | `GET /api/health` 200 |
| Låsen slippes | etter godkjent, avvist, `kjoring`, `uventet` og `tidsavbrudd` | neste POST gir 201 |
| Nøyaktig grensen | CSV på `MAKS_FILSTOERRELSE` byte (ekstra kolonne som fyll) | godtas (201) |
| Grensen + 1 | én byte mer | 413 `avvist` `fil_for_stor`, 0 rader, pipelinen kalles ikke |
| For stor fil mens låsen er tatt | grensen + 1, A holder låsen | 413 (størrelsen sjekkes før låsen) |
| Gjennom proxyen | grensen + 1 byte via `http://127.0.0.1:3000/api/datasets` | 413 med meldingen ordrett, ikke 400 |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/konstanter.py` -- nye `SERVERFRIST_S` og `MAKS_FILSTOERRELSE`.
- `backend/src/prognos/db/innlasting.py` -- `last_inn_datasett` (linje ~120). `feilet_rapport(kode, melding)` og `Innlasting` gjenbrukes. Nye meldingskonstanter ved siden av `KJORING_MELDING`.
- `backend/src/prognos/main.py::lag_app` -- legger `app.state.innlastingslaas = asyncio.Lock()` og `app.state.serverfrist_s = SERVERFRIST_S` (en ny parameter `serverfrist_s` med standardverdi). Seed i 3.7 gjenbruker samme lås via `app.state`.
- `backend/src/prognos/api/datasett.py::last_opp_datasett` -- `await fil.read(MAKS_FILSTOERRELSE + 1)` og sjekk av størrelse. Statuskart: `opptatt` 409, `tidsavbrudd` 500. `_RAPPORTSVAR` får de nye kodene.
- `backend/src/prognos/domene/typer.py` -- `Feilkode` får `fil_for_stor`. `Skallkode` har `tidsavbrudd` og `opptatt` fra før. `RapportFeil.kode` er `Rapportkode`.
- `backend/tests/domene/` -- sjekk om en test låser hele `Feilkode`-lista. I så fall oppdateres den med en literal.
- `backend/src/prognos/api/feil.py` -- uendret. `OPPLASTING_STI` gjenbrukes.
- `backend/tests/api/test_opplasting.py` -- mønster: `_last_opp`, `_antall_rader`, `_feilet`, `monkeypatch.setattr(pipeline, "kjoer", …)`. Nye tester i `tests/api/test_samtidighet.py` og `tests/api/test_filstoerrelse.py` (retro Epic 2: ikke la testfiler vokse).
- `backend/tests/conftest.py` -- `klient` lager appen internt. En test med lav frist lager appen selv med `lag_app(db_sti, serverfrist_s=0.2)`.
- `frontend/next.config.ts` -- `experimental` har i dag `proxyTimeout` og `agentUpgrade`. Next 16.4.6 tar et tall i byte (`config-shared.d.ts:1318`, standard 10485760).
- `frontend/tests/oppsett.test.ts` -- vitest-mønster for `experimental`.
- `frontend/e2e/` -- Playwright starter backend og frontend selv. Ny `e2e/filstoerrelse.spec.ts` poster gjennom proxyen.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/konstanter.py` -- to konstanter -- AD-2, beslutningsloggen 2026-12-03.
- [x] `backend/src/prognos/db/innlasting.py` -- lås, frist, `opptatt`, `tidsavbrudd` og logging av sene unntak -- AD-2, AD-10.
- [x] `backend/src/prognos/main.py` -- låsen og fristen i `app.state` -- AD-10, AD-14.
- [x] `backend/src/prognos/api/datasett.py` + `domene/typer.py` -- grensen for filstørrelse, `fil_for_stor` og statuskart (409, 413, 500) -- AD-9.
- [x] `frontend/next.config.ts` + `frontend/tests/oppsett.test.ts` -- `proxyClientMaxBodySize` -- AD-11.
- [x] `docs/research/research-plan.md` -- ny rad: 413 `avvist` `fil_for_stor` med ordrett melding (avvik fra AD-9), og ordrett `tidsavbrudd`-melding -- Mathias 2026-12-03.
- [x] `_bmad-output/planning-artifacts/epics.md` -- Story 6.2: nytt Given/When/Then for sjekk av filstørrelse i frontend før opplasting, en ny test i testlista, og beslutningsloggen 2026-12-03 i **Dekker** -- Mathias 2026-12-03.
- [x] `backend/tests/api/test_samtidighet.py`, `test_filstoerrelse.py`, `frontend/e2e/filstoerrelse.spec.ts` -- matrisen og testlista i epics.md.

**Acceptance Criteria:**
- Given at låsen er tatt, when en ny POST kommer, then svarer den uten å vente på pipelinen, og `pipeline.kjoer` kalles ikke (teller i testen).
- Given en fil på grensen + 1 byte, when den lastes opp, then kalles `pipeline.kjoer` ikke, og ruten har lest høyst grensen + 1 byte.
- Given tidsavbrudd og et unntak i tråden etterpå, when tråden er ferdig, then har loggen en ERROR-post med stakk.

## Design Notes

Kjernen i låsen (et `asyncio.Lock.acquire` på en ledig lås gir ikke fra seg kontrollen, så sjekk og opptak er atomiske):

```python
if laas.locked():
    return Innlasting(None, feilet_rapport("opptatt", OPPTATT_MELDING))
await laas.acquire()
oppgave = asyncio.ensure_future(run_in_threadpool(pipeline.kjoer, innhold, filnavn))
try:
    resultat = await asyncio.wait_for(asyncio.shield(oppgave), frist_s)
    ...  # som i dag: avvist, NaN-vakt, _skriv
finally:
    slipp når oppgaven er ferdig (add_done_callback hvis den ikke er det)
```

Låsen ligger i `app.state` og ikke i en modulvariabel, fordi pytest-asyncio gir hver test sin egen event-loop, og en `asyncio.Lock` som har ventet, er bundet til én loop. Én app per prosess gjør låsen prosessvid i drift.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne.
- `npx vitest run` (i `frontend/`) -- grønne.
- `npx playwright test` (i `frontend/`, med backend og frontend stoppet) -- grønne, også `filstoerrelse.spec.ts`.

## Implementation Notes

- Fristen bruker `asyncio.wait({oppgave}, timeout=frist_s)` i stedet for `wait_for(shield(...))`. `wait` avbryter aldri oppgaven, og et `TimeoutError` fra selve pipelinen kan ikke forveksles med fristen.
- Låsen slippes i `finally` når oppgaven er ferdig. Ellers (tidsavbrudd eller avbrutt rute) slippes den i en `add_done_callback` som henter unntaket og logger det med stakk på ERROR.
- Den for store fila får `avvist_rapport("fil_for_stor", …)` fra `db/innlasting.py`, bygget i ruten før låsen. Statuskartet er `_statuskode` i `api/datasett.py`.
- `tests/domene/test_validering.py::test_ac_rapportskjemaet_har_feltene_fra_ad8` låste hele kodelista og har fått `fil_for_stor`.
- R2: alle nye tester er sett røde mot mutasjoner (uten størrelsessjekk, `fil.read()` uten grense, uten `locked()`-sjekk, 409→500, slipp straks ved tidsavbrudd, aldri slipp etter tidsavbrudd, ingen slipp etter ferdig kjøring, ingen logging av sent unntak, ingen frist, `/api/health` som tar låsen, og uten `proxyClientMaxBodySize` for vitest og Playwright).

## Spec Change Log

- 2026-12-03, etter presentasjonen (Mathias): BH2 i triageloggen. Etter et tidsavbrudd får Kari 409 selv om bare hennes egen forkastede kjøring går, så «En annen opplasting pågår allerede …» er usant. Mathias endret 409-meldingen i den låste delen til «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.». Testen i `test_samtidighet.py` ble endret først og var rød mot den gamle koden (R2), og deretter ble `OPPTATT_MELDING` endret. `epics.md` (3.5 og 6.3) og `epic-3-context.md` er oppdatert. EXPERIENCE.md står som punkt i `issues.md`. KEEP: alt annet i implementasjonen er uendret.
- 2026-12-03 (Mathias): det er godtatt at hele kroppen spooles til disk ved direkte opplasting til port 8000 (ECH2 og BH4), og det er ført i beslutningsloggen. Begge tekstene for tidsavbrudd beholdes: backend-meldingen ved serverfristen, og EXPERIENCE-teksten bare når klientens grense på 120 s slår inn (Story 6.3).

## Review Triage Log

Runde 1 (2026-12-03). Lag: Blind Hunter (BH), Edge Case Hunter (ECH), Verification Gap (VG).

| Funn | Vurdering | Rute | Begrunnelse |
|---|---|---|---|
| VG1 + BH6: ingen test avbryter ruten mens pipelinetråden kjører | medium | patch | Gapet er bekreftet av VG (søk etter `cancel`/`CancelledError` ga ingen treff). Hvis `_slipp_naar_ferdig` flyttes inn i grenen for tidsavbrudd, blir låsen aldri sluppet ved en avbrutt rute, og ingen test slår ut. |
| BH5: ingen e2e-test for nøyaktig grensen gjennom proxyen | medium | patch | Bekreftet. `filstoerrelse.spec.ts` har bare grensen + 1. 201 på grensen er bare testet med ASGITransport, som ikke går gjennom proxyen, så marginen på 11 MB er ikke bevist. |
| BH1: skallet bygger `avvist`, som avviker fra AD-8, men beslutningsloggen nevner bare AD-9 | medium | patch | Bekreftet. AD-8 sier «Skallet bygger bare `feilet`». Når spinen oppdateres, må begge AD-ene med. |
| BH8: testlinjen i 6.2 sjekker ikke at datasettet som var valgt, beholdes | low | patch | Bekreftet. Rettingen er en direkte endring av linjen i testlista. |
| BH11 (del): oppfølgingen av spinen står ikke i `issues.md` | low | patch | Bekreftet. Legges inn som åpent punkt gjennom `sesjonslogg`, slik som i 3.4. |
| BH11 (del): `sprint-status.yaml` og `epic-3-context.md` er ikke med i diffen | false | avvist | De er workflow-filer og hører ikke til koden. Diffen dekker bevisst backend, frontend, docs og planning-artifacts. |
| ECH1, ECH5, VG-annet: `_skriv` har ingen frist etter at pipelinen er ferdig | low | avvist | AD-2 og speccen gir fristen til pipelinen. Skrivingen av 200 produkter tar millisekunder. Det er bare et problem hvis pipelinen er ferdig like før 110 s, og rettingen krever en ny frist rundt transaksjonen. |
| ECH2, BH4: Starlette spooler hele kroppen til disk før ruten leser | low | avvist | Riktig, men minnet er avgrenset (spool over 1 MB går til disk), og backend lytter bare på 127.0.0.1 med én bruker. Rettingen krever middleware. Nevnes for Mathias. |
| ECH3: `serverfrist_s` ≤ 0 eller `None` | false | avvist | Bare testene og standardverdien setter parameteren. Ingen kode kan sende 0 eller `None`. |
| ECH4: unntak mellom `acquire` og `try` | false | avvist | Det er ingen `await` mellom dem, og `ensure_future(run_in_threadpool(...))` lager bare en coroutine og en task. En avbrytelse kan ikke komme inn der. |
| BH2: etter tidsavbrudd får Kari 409 «En annen opplasting pågår», og «ble stoppet» stemmer ikke helt | low | avvist | 409 etter tidsavbrudd er et akseptkriterium i epics.md, og begge tekstene ble valgt av Mathias ved godkjenning. Rettingen ville endret den låste delen av speccen. Nevnes for Mathias. |
| BH3: en tråd som henger, blokkerer opplasting til omstart, og slippingen logges ikke | low | avvist | AD-10 krever at låsen holdes til tråden er ferdig. Tidsavbruddet logges allerede som ERROR. En tråd som aldri blir ferdig, har ikke skjedd med statsforecast. |
| BH7: ingenting tvinger seed til å bruke samme lås | false | avvist | Testlista i Story 3.7 har «`seed_if_empty` tar den samme låsen som `POST /api/datasets`». Kravet testes der. |
| BH9: hjelpefunksjonene i testene er kopiert tre ganger | low | avvist | Kosmetisk. Retroen for Epic 2 ber om nye testfiler, og flytting til conftest er en refaktorering ingen har bestilt. |
| BH10: `_statuskode` gir 500 for ukjente koder | low | avvist | Gjelder bare framtidige koder. `ugyldig_forespoersel` gir 400 i `api/feil.py` og når aldri `_statuskode`. |
