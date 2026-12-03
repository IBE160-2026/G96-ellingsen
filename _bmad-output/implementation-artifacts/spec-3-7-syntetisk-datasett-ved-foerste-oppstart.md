---
title: 'Story 3.7: Syntetisk datasett ved første oppstart'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_commit: '087bd05ddeae0b25c3c9603bcddca57ad9262209'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** En sensor som starter PROGNOS første gang, ser en tom app og må ha en egen CSV-fil for å prøve den (FR-25). I tillegg skriver backend og generatoren norske stoppmeldinger i cp1252 når stderr går til en pipe på Windows, så «å» blir `0xE5` (beslutningsloggen 2026-12-02).

**Approach:** Lifespan i `oppstart.py` kjører versjonsvakten, `create_all` og så `seed_if_empty`. Den laster `testdata/syntetisk.csv` gjennom `last_inn_datasett` med samme lås som opplastingen, men bare når `datasett` er tom. Feilet seeding stopper backend med en norsk melding. `python -m prognos` og `testdata/generator.py` kaller `sys.stderr.reconfigure(encoding="utf-8")` først i `main()`.

## Boundaries & Constraints

**Always:**
- Rekkefølge: versjonsvakt, `create_all`, `seed_if_empty`. Ved `GammeltSkjemaFeil` kjøres ikke seedingen.
- `seed_if_empty` sjekker om `datasett` har rader. Er den tom, leses fila som bytes og sendes til `last_inn_datasett` med filnavnet `syntetisk.csv` og `app.state.innlastingslaas`. Seedingen **venter** på låsen og svarer ikke «opptatt».
- Seedingen er godkjent bare når `rapport.status == "godkjent"`. En manglende fil, en avvist rapport og en feilet rapport logges med `logger.error` og stopper oppstarten med `SeedFeil` (norsk melding, se under).
- `lag_app(db_sti, serverfrist_s=…, seed_sti=SEED_STI)`. `SEED_STI` er en ny konstant i `konstanter.py` (`<repo>/testdata/syntetisk.csv`, regnet fra `BACKEND_MAPPE`). `seed_sti=None` betyr ingen seeding. Det brukes bare i tester som trenger tom database.
- `reconfigure` kalles før argparse, så også argparse-feil kommer i UTF-8.
- Tegnsettregelen: meldinger testes ordrett mot literaler i testen. Seedfeil testes i samme prosess. All fil-I/O har `encoding=` eller er bytes.
- UTF-8-testene kjører underprosessen **uten** `-X utf8`. `PYTHONIOENCODING` og `PYTHONUTF8` fjernes fra miljøet til barneprosessen, så testen kan bli rød også i Claude-skallet. Stderr leses som bytes og dekodes med streng `utf-8`.
- R2: hver AC-test skal ha vært sett rød. UTF-8-testene skal være røde uten `reconfigure`. R3: kommandoene kjøres i PowerShell uten `PYTHONIOENCODING`.
- **Ved godkjenning** (Mathias, 2026-12-03): seedingen har to stoppmeldinger. Mangler fila: «Fant ikke det syntetiske datasettet (testdata/syntetisk.csv). Hent fila fra Git på nytt, og start backend igjen.» Avvist eller feilet: «Det syntetiske datasettet kunne ikke lastes inn: {første feilmelding i rapporten}». Specen beholdes hel, selv om den er over 1600 tokens. Det skal finnes en egen test der en ny oppstart mot en database som allerede har data, ikke laster inn datasettet på nytt. Antall rader i `datasett` og `id`-ene leses med `sqlite3` før og etter, og de skal være like.

**Never:** Ny `SKJEMAVERSJON` eller nye tabeller. Endring av pipelinen, POST-ruten eller lesingen. Endring av `testdata/syntetisk.csv`, `fasit.json` eller `uten_stoy.csv`. Miljøvariabler i appkoden (AD-11). Nye avhengigheter. Frontend-endringer, utover å kjøre Playwright.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Resultat |
|---|---|---|
| Første oppstart | tom databasefil | `GET /api/datasets` gir ett datasett, `filnavn` `syntetisk.csv`, status `godkjent` |
| Andre oppstart | samme fil | fortsatt ett datasett |
| Data fra før | ett opplastet datasett, så ny oppstart | ingen seeding |
| Seedfil mangler | `seed_sti` til en fil som ikke finnes | `SeedFeil` med norsk melding, ingen rader |
| Seedfil avvises | `seed_sti` til en CSV med feil | `SeedFeil` med norsk melding, ingen rader |
| Gammelt skjema | versjon 1 | `GammeltSkjemaFeil`, ingen seeding |
| Lås tatt | testen holder `innlastingslaas` | seedingen venter, og datasettet lagres etter at låsen er sluppet |
| `python -m prognos` | gammelt skjema, stderr til pipe | stderr er UTF-8 med «start på nytt.» |
| `generator.py --produkter 0 --ut STI` | stderr til pipe | exit 2, stderr er UTF-8 med «må være minst 1» |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/oppstart.py` -- `lag_lifespan` får `seed_sti` og kaller `seed_if_empty(motor, laas, seed_sti)` etter `klargjoer_database`. Ny `SeedFeil(RuntimeError)`. Mønsteret for logging og `raise` er som for `GammeltSkjemaFeil`.
- `backend/src/prognos/db/innlasting.py::last_inn_datasett` -- nytt nøkkelordargument `vent: bool = False`. `True` gir `await laas.acquire()` uten opptatt-sjekken. Resten er uendret.
- `backend/src/prognos/main.py::lag_app` -- tar `seed_sti` og sender den til `lag_lifespan`. Kommentaren om 3.7 ved låsen oppdateres.
- `backend/src/prognos/__main__.py::main` -- `reconfigure` først. Standard `seed_sti`.
- `backend/src/prognos/konstanter.py` -- `SEED_STI` og meldingskonstantene.
- `testdata/generator.py::main` -- `sys.stderr.reconfigure(encoding="utf-8")` først, og `import sys`. Datafilene endres ikke, så F9-byte-testen er fortsatt grønn.
- `backend/tests/conftest.py` og direkte `lag_app(db_sti…)`-kall i `test_feilsvar`, `test_filstoerrelse`, `test_gjenaapning`, `test_helse`, `test_lesing`, `test_oppstart` (`_start`) og `test_samtidighet` -- legg til `seed_sti=None`, så de beholder tom database og id 1.
- `backend/tests/test_cli.py` -- `falsk_run` trengs fortsatt. Sjekk at `main` sender `SEED_STI`.
- `frontend/playwright.config.ts` -- uendret. Backend seeder i 4 ms (målt).
- `README.md` linje 63 -- én setning om automatisk innlasting.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/konstanter.py` -- `SEED_STI` og meldingene -- FR-25, AD-11.
- [x] `backend/src/prognos/db/innlasting.py` -- `vent` -- AD-10.
- [x] `backend/src/prognos/oppstart.py` -- `seed_if_empty`, `SeedFeil` og rekkefølgen i lifespan -- AD-2, AD-13.
- [x] `backend/src/prognos/main.py`, `__main__.py` -- `seed_sti` og `reconfigure`.
- [x] `testdata/generator.py` -- `reconfigure`.
- [x] Eksisterende tester -- `seed_sti=None` (se Code Map).
- [x] `backend/tests/api/test_seed.py` (ny) -- matrisen unntatt de to underprosess-radene. Låstesten starter lifespan som en oppgave mens låsen holdes, viser at datasettet ikke er lagret ennå, slipper låsen og viser ett datasett. Testen for rekkefølgen viser at seedingen ikke kjøres ved gammelt skjema.
- [x] `backend/tests/test_stderr.py` (ny) -- de to underprosess-radene, uten `-X utf8`, og `--port 0`.
- [x] `backend/tests/test_repo.py` -- README nevner «lastes inn automatisk» og `syntetisk.csv`.
- [x] `README.md` -- setningen.

**Acceptance Criteria:**
- Given en tom databasefil, when backend startes med standard `seed_sti`, then gir `GET /api/datasets` nøyaktig ett datasett. `rapport.per_nivaa` og `antall_produkter` er like literalene som allerede er fasit i `test_opplasting.py` for `syntetisk.csv`.
- Given en seedfil som mangler, when backend starter, then reiser lifespan `SeedFeil` med meldingen ordrett som literal, og `datasett` har 0 rader (lest med `sqlite3`).
- Given `npx playwright test` i `frontend/`, when backend og frontend er stoppet på forhånd, then starter begge, og testene er grønne.

## Design Notes

Sjekken for tom database ligger før låsen. Det kan ikke gi to datasett i drift, fordi uvicorn ikke tar imot forespørsler før lifespan-oppstarten er ferdig. Låsen er med for at AD-10 skal gjelde begge veiene inn, og den testes direkte.

`seed_sti=None` i testene hindrer at hver test kjører pipelinen. Det blir viktig når Epic 4 og 5 legger til AutoETS. Produksjonsveiene (`__main__` og `main.app`) bruker standardverdien.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne.
- `npx playwright test` (PowerShell, i `frontend/`, med backend og frontend stoppet) -- grønn.
- `uv run python -m prognos` mot en tom `--db` i en midlertidig mappe -- `GET http://127.0.0.1:8000/api/datasets` gir ett datasett.

## Implementation Notes

- `app.state.seed_sti` er lagt til, slik `app.state.db_sti` allerede fantes, så `test_cli` kan se hvilken seedfil `main` gir appen. Det står ikke i Code Map, så det er tatt med i reviewen (R1).
- Seedingen bruker standardfristen `SERVERFRIST_S`, ikke `app.state.serverfrist_s`, i tråd med signaturen i specen.
- I `python -m prognos` når AD-13-meldingen stderr gjennom uvicorns traceback. `logger.error` skriver til stdout, som ikke er endret, fordi specen bare gjelder stderr.
- `test_stderr.py` fjerner `PYTHONIOENCODING` og `PYTHONUTF8` fra miljøet til underprosessen. Det er testkode og ikke appkode, så det bryter ikke AD-11.
- R2: 12 mutasjoner, og hver nye test ble rød:
  - `reconfigure` fjernet, hver for seg i backend og generator
  - seeding av
  - sjekken for tom database fjernet
  - `vent=False`
  - egen lås i stedet for appens
  - seeding ved gammelt skjema
  - manglende, avvist og feilet fil godtatt
  - `__main__` med `seed_sti=None`
  - README-setningen fjernet

  Mutasjonen av `reconfigure` i `__main__` er kjørt på nytt i hovedsesjonen og gir `UnicodeDecodeError`.
- R3 (PowerShell uten `PYTHONIOENCODING`):
  - `uv run pytest` ga 263 passed.
  - `npx playwright test` ga 6 passed.
  - `python -m prognos` mot en tom fil ga ett datasett, `syntetisk.csv` med id 1.

- Etter reviewen:
  - `seed_if_empty` fanger `OSError` i stedet for bare `FileNotFoundError`. På Windows gir en mappe som seedsti `PermissionError`. Den nye testen ble rød med den gamle fangsten.
  - `seed_if_empty` får `frist_s`, og lifespan sender `app.state.serverfrist_s`. Dette erstatter punktet over om standardfristen.
  - Etter rettingene gir `uv run pytest` 264 passed, og `npx playwright test` gir 6 passed (PowerShell uten `PYTHONIOENCODING`).

## Spec Change Log

## Review Triage Log

Runde 1 (2026-12-03). Lag: Blind Hunter (BH), Edge Case Hunter (ECH), Verification Gap (VG).

| Funn | Vurdering | Rute | Begrunnelse |
|---|---|---|---|
| ECH1 + BH3: en seedsti som er en mappe eller ikke kan leses, gir rå `OSError` | low | patch | Bekreftet: bare `FileNotFoundError` fanges. Rettingen er å fange `OSError` i stedet, med en ny test der stien er en mappe. |
| BH1: seedingen bruker ikke `app.state.serverfrist_s` | low | patch | Bekreftet. Rettingen er ett argument, og da følger seedingen fristen `lag_app` får, som opplastingen gjør. |
| ECH5 + ECH8 + BH4: `logger.error` går til stdout, som fortsatt er cp1252 til en pipe | low | defer | Det er riktig, men det gjaldt også AD-13-meldingen før denne storyen. Beslutningen fra 2026-12-02 bestiller bare stderr, og stoppmeldingen når stderr gjennom uvicorns traceback. Ført i `deferred-work.md`. |
| ECH2 + BH2: sjekken for tom database ligger før låsen | low | avvist | Valget er begrunnet i Design Notes. To samtidige prosesser mot samme tomme fil krever at noen starter to backender bevisst. Rettingen krever en vakt på tvers av prosesser. |
| ECH3: datasettet kommer tilbake hvis alle datasett slettes | false | avvist | Ingen kode sletter datasett (Story 3.6). |
| ECH4: et tidsavbrudd i seedingen lar tråden fortsette | low | avvist | Seedingen tar 4 ms (målt), og fristen er 110 s. Avbrudd av tråden ville kreve ny mekanisme. |
| ECH6 + BH11: `sys.stderr` er `None` under pythonw | low | avvist | `python -m prognos` og generatoren kjøres aldri med pythonw, og README bruker `uv run`. Rettingen ville være en ny vakt. |
| ECH7 + BH5: `rapport.feil[0]` når `feil` er tom | false | avvist | `feilet_rapport` har alltid én feil, og `avvist` bygges bare fra `FilAvvist(feil)` med feilene som fantes. |
| BH6: Playwright seeder nå før `/api/health` | false | avvist | Arkitekturen sier at Playwright kjører mot ekte backend med seed. Seedingen tar 4 ms, og Playwright ga 6 passed. |
| BH7: med seeding som standard i `lag_app` kan nye tester seede uten å vite det | low | avvist | Valget er begrunnet i Design Notes. En test som glemmer `seed_sti=None`, får id-er som er forskjøvet og blir rød. En egen fabrikk er ikke bestilt (R1). |
| BH8: `seed_if_empty` er et engelsk navn | false | avvist | Navnet står i arkitekturspinen og i akseptkriteriene for Story 3.7, og de går foran. |
| BH9: filnavnet er alltid `syntetisk.csv` | false | avvist | Story 3.7 krever filnavnet `syntetisk.csv`. Andre stier brukes bare i testene. |
| BH10: README nevner ikke hva som skjer når seedingen feiler | low | avvist | Storyen ber bare om å nevne automatisk innlasting. Stoppmeldingen sier selv hva brukeren skal gjøre. |
| VG: ingen hull | – | – | VG har sjekket at UTF-8-testen blir rød uten `reconfigure` (`0xe5`), og at alle kall til `lag_app` har `seed_sti=None`. |
