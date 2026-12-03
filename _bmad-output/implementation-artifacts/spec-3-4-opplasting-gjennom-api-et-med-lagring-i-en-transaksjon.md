---
title: 'Story 3.4: Opplasting gjennom API-et med lagring i én transaksjon'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_commit: '075ebcc895664d2d1cb85925a56f826b707b0ad7'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Pipelinen fra 3.3 kjører bare i minnet. Kari kan ikke laste opp en fil, ingenting lagres, og regexene i AD-15 slipper gjennom `antall` med vilkårlig mange sifre og året `0000`. Et for stort tall flyter over i SQLite, og over 4300 sifre krasjer `fyll_ut`.

**Approach:** Valideringen får to nye radregler (beslutningsloggen 2026-12-02). `db/` får tabellene `datasett`, `salg` og `produkt` og `SKJEMAVERSJON = 2`. `db/innlasting.py::last_inn_datasett` kjører pipelinen i trådpool og skriver alt i én transaksjon. `POST /api/datasets` svarer med `{datasett_id, rapport}` eller `{rapport}`.

## Boundaries & Constraints

**Always:**
- **Nye radregler** i `domene/validering.py`, sjekket bare når regexen i AD-15 allerede er oppfylt: `antall` med mer enn 9 tegn (sifre telles i strengen, også nuller foran) og `maaned` med år under 1900 gir hver én radfeil med radnummer. Rekkefølgen i AD-15 beholdes: `maaned` før `antall` i samme rad. Kodene gjenbrukes (Mathias, 2026-12-02): `maaned_format` med «Rad {r}: året i maaned må være 1900 eller senere» og `antall_ugyldig` med «Rad {r}: antall kan ha høyst 9 sifre». `Feilkode` er uendret.
- `last_inn_datasett(motor, innhold, filnavn)` er eneste vei inn. Den kjører `pipeline.kjoer` med `run_in_threadpool` og skriver `datasett`, `salg` og `produkt` i **én** `AsyncSession`-transaksjon. Den returnerer `datasett_id` (eller `None`) og rapporten.
- `opplastet` = naiv UTC. `rapport` og `sammendrag` lagres som JSON (`model_dump(mode="json")`).
- Skallet bygger `feilet` med én feil og `rader = []`: `KjoringFeil` (ny i `domene/feil.py`) og ikke-endelige flyttall i resultatet gir `kjoring`. Alle andre unntak gir `uventet` og logges med stakk (`logger.exception`) til stdout. Ingenting lagres i noen av tilfellene.
- Meldingene (Mathias, 2026-12-02), ordrett: `kjoring` «Beregningen ga et ugyldig resultat.», `uventet` «Det oppstod en uventet feil i PROGNOS. Feilen er logget.», `ugyldig_forespoersel` «Forespørselen må inneholde en CSV-fil i feltet «fil».»
- `POST /api/datasets` (multipart, felt `fil`): `godkjent` → 201 `{datasett_id, rapport}`, `avvist` → 422 `{rapport}`, `feilet` → 500 `{rapport}`. En `RequestValidationError` på denne ruten gir `{rapport}` med `ugyldig_forespoersel` og status **400** (Mathias, 2026-12-02: manglende fil er en klientfeil). Det er et avvik fra tabellen i AD-9 og føres som ny rad i beslutningsloggen. Et punkt i `issues.md` sier at ARCHITECTURE-SPINE.md skal oppdateres gjennom riktig BMAD-workflow.
- **Norske feilsvar overalt** (Mathias, ved godkjenning, lukker punktet fra Story 1.1 i `issues.md`): på `POST /api/datasets` gir **alle** feil `{rapport}` på norsk, også FastAPIs valideringsfeil og uventede unntak utenfor `last_inn_datasett` (`uventet`, 500). På alle andre ruter gir `RequestValidationError` 422 og uventede unntak 500, begge som `{detail}` med norsk tekst fra `NORSKE_MELDINGER` i `api/feil.py`, slik AD-9 sier. 404 og 405 er uendret. Ingen engelsk tekst slipper ut. En test sjekker hvert tilfelle mot literaler i testen.
- `SKJEMAVERSJON` = 2. En fil med versjon 1 stopper med meldingen fra AD-13.
- **Urørt database ved feil** (Mathias, ved godkjenning): en test per tilfelle (`kjoring` og `uventet`) teller radene i `datasett`, `salg` og `produkt` med `sqlite3` etter svaret og forventer 0 i alle tre.
- Tegnsettregelen: alle meldinger med æ, ø og å testes mot literaler i testen. Avvist-testen laster opp `Kjøttboller` i cp1252 og får `tegnkoding` med meldingen ordrett. Logging testes i samme prosess. All fil-I/O har `encoding=` eller bruker bytes.
- R2: hver AC-test skal ha vært sett rød. R3: kommandoene kjøres i PowerShell.

**Never:** Lås, serverfrist, `tidsavbrudd` og `opptatt` (3.5). GET-endepunkter (3.6). Seed (3.7). Alembic, `PRAGMA foreign_keys`, nye avhengigheter eller konfig (R1). Endring av `testdata/`.

## I/O & Edge-Case Matrix

| Scenario | Input | Resultat |
|---|---|---|
| Godkjent | `syntetisk.csv` | 201, 1 `datasett`, 24 `produkt`, 789 `salg` |
| Avvist | `Kjøttboller` i cp1252 | 422 `tegnkoding`, 0 rader i alle tabeller |
| 9 sifre | `antall` = `999999999` | godkjent |
| 10 sifre | `antall` = `1000000000`, også `0000000001` | radfeil |
| År | `1900-01` godkjent, `1899-12` og `0000-01` radfeil |
| Pipeline kaster `KjoringFeil` | monkeypatch | 500 `kjoring`, 0 rader |
| Pipeline kaster `RuntimeError` | monkeypatch | 500 `uventet`, stakk logget, 0 rader |
| Skriving feiler midt i | monkeypatch etter `datasett` | 500 `uventet`, 0 rader (rollback) |
| Uten `fil` / ikke multipart | | 400 `{rapport}`, `ugyldig_forespoersel` |
| Samme fil to ganger | | to datasett, det første uendret |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/validering.py` -- `_radfeil` sjekker i rekkefølgen `tom_celle`, `antall_felt`, `maaned_format`, `antall_ugyldig`. Nye sjekker legges i grenen der regexen har matchet. Meldingene er modulkonstanter (`*_MELDING`).
- `backend/src/prognos/domene/typer.py` -- `Feilkode`, `Skallkode`, `Valideringsrapport`, `Kjoreresultat`, `Produkt`, `Salg`, `Sammendrag`. Flyttall finnes bare i `Produkt.liste_wape` og i `Sammendrag.total_*`.
- `backend/src/prognos/domene/feil.py` -- `DomeneFeil`, `FilAvvist`. Ny `KjoringFeil(DomeneFeil)`.
- `backend/src/prognos/domene/pipeline.py` -- `kjoer(innhold, filnavn) -> Kjoreresultat | Valideringsrapport`. Endres ikke.
- `backend/src/prognos/db/modeller.py` -- `Base`, `Skjemaversjon`. Nye modeller `Datasett`, `Salg`, `Produkt` (PK (`datasett_id`, `produkt_id`[, `maaned`]), FK til `datasett.id`).
- `backend/src/prognos/db/__init__.py` -- eksporter de nye modellene.
- `backend/src/prognos/oppstart.py` -- versjonsvakten fungerer uendret med ny `SKJEMAVERSJON`. `app.state.motor` er motoren.
- `backend/src/prognos/konstanter.py` -- `SKJEMAVERSJON` 1 → 2.
- `backend/src/prognos/main.py` -- `lag_app` registrerer ruter. `logging.basicConfig` må få `stream=sys.stdout` (kravet «stakk til stdout»).
- `backend/src/prognos/api/feil.py` -- `registrer_feilhaandterere`. Legg til håndterer for `RequestValidationError` som gir `{rapport}` bare for `POST /api/datasets` og ellers kaller FastAPIs standardhåndterer.
- `backend/tests/conftest.py` -- `db_sti`, `klient` (AD-14). Gjenbrukes.
- `backend/tests/api/test_oppstart.py` -- mønster for databasefil med gammel versjon (`_lag_versjonstabell`).
- `testdata/syntetisk.csv` -- leses med `read_bytes()` fra `BACKEND_MAPPE.parent / "testdata"`. 24 produkter, 789 rader uten hull.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/validering.py` + `typer.py` -- de nye radreglene -- beslutningsloggen 2026-12-02.
- [x] `backend/src/prognos/domene/feil.py` -- `KjoringFeil` -- AD-1, AD-8.
- [x] `backend/src/prognos/konstanter.py` -- `SKJEMAVERSJON = 2` -- AD-13.
- [x] `backend/src/prognos/db/modeller.py`, `db/__init__.py` -- tre tabeller -- AD-3.
- [x] `backend/src/prognos/db/innlasting.py` -- `last_inn_datasett` og `feilet_rapport(kode, melding)` -- AD-2, AD-8, AD-10.
- [x] `backend/src/prognos/api/skjema.py`, `api/datasett.py` -- svarmodellene og `POST /api/datasets` -- AD-9.
- [x] `backend/src/prognos/api/feil.py`, `main.py` -- håndterer for `RequestValidationError`, ruter, logging til stdout -- AD-9.
- [x] `docs/research/research-plan.md` -- ny rad i beslutningsloggen: 400 for `ugyldig_forespoersel`, avvik fra AD-9 -- Mathias 2026-12-02.
- [x] `.logs/mathias-ellingsen/issues.md` -- nytt åpent punkt: oppdater AD-9 i ARCHITECTURE-SPINE.md med 400 gjennom riktig BMAD-workflow (`bmad-correct-course` eller `bmad-architecture`).
- [x] `.logs/mathias-ellingsen/issues.md` -- merk punktet fra Story 1.1 (norske håndterere for `RequestValidationError` og uhåndterte unntak) som løst i Story 3.4.
- [x] `backend/tests/api/test_feilsvar.py` -- norske feilsvar: POST uten `fil`, POST som ikke er multipart, uventet unntak i ruten (POST gir `{rapport}`), og valideringsfeil og uventet unntak på en GET-testrute (gir `{detail}`).
- [x] `backend/tests/domene/test_validering.py` -- grensene i matrisen.
- [x] `backend/tests/api/test_opplasting.py`, `tests/api/test_oppstart.py` -- matrisen og testene i epics.md for 3.4.

**Acceptance Criteria:**
- Given en godkjent opplasting, when radene leses med `sqlite3`, then har `datasett` `filnavn`, `skilletegn`, `siste_maaned` 2026-10, `opplastet` uten tidssone, og `rapport` og `sammendrag` lik svaret.
- Given en databasefil med `skjemaversjon` = 1 (literal i testen), when appen starter, then kastes `GammeltSkjemaFeil` med meldingen fra AD-13 skrevet ordrett i testen.
- Given et unntak i pipelinen, when fila lastes opp, then har loggen en ERROR-post med stakk, og den går til stdout.
- Given kildekoden i `backend/src`, when den søkes gjennom, then lager bare `db/innlasting.py` objekter av `Datasett`, `Salg` og `Produkt`.

## Design Notes

`run_in_threadpool` gjelder bare `kjoer`. Skrivingen skjer etterpå i `async with AsyncSession(motor) as s, s.begin():`, så et unntak ruller tilbake alt. `last_inn_datasett` fanger alle unntak selv og returnerer `feilet`, slik at ruten aldri ser et ubehandlet unntak.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne.
- `npx playwright test` (i `frontend/`, med backend og frontend stoppet) -- grønne. Oppstarten er uendret.

## Implementation Notes

- `last_inn_datasett` returnerer `Innlasting(datasett_id, rapport)` (en `NamedTuple`). `_barnerader` er en egen funksjon, slik at testen kan få skrivingen til å feile etter at `datasett` er flushet.
- `KjoringFeil` logges også med stakk (`logger.exception`), i tillegg til `uventet`.
- En `HTTPException` under 500 på `POST /api/datasets` (Starlette kaster den med engelsk tekst, for eksempel «Missing boundary in multipart.») gir også `{rapport}` med `ugyldig_forespoersel` og samme status. Ellers ville engelsk tekst sluppet ut.
- Håndtereren for `Exception` logger med stakk. Starlette sender unntaket videre etter svaret, så uvicorn logger det i tillegg.
- `{detail}` for 422 på andre ruter: «Forespørselen har ugyldige verdier.» (ny i `NORSKE_MELDINGER`, teksten var ikke fastsatt).
- Testen for «bare `db/innlasting.py` lager modellobjekter» (`tests/test_innlastingsvei.py`) ser bare på navn importert fra `prognos.db`, fordi domenet har egne klasser `Salg` og `Produkt`.
- R2: alle nye AC-tester er sett røde med mutasjoner (grensene 10/1899 og 8/1901, versjon 1, uten NaN-sjekk, to transaksjoner, lokal tid i `opplastet`, logging til stderr, 422 på opplasting, uten `Exception`-håndterer, engelsk 422, `http_feil` uten rapport, modellkall i `api/`). Naiv UTC kontra tidssone kan ikke skilles i SQLite, fordi SQLAlchemy lagrer `DateTime` uten tidssone. Lokal tid ble fanget.
- Utviklerens `backend/data/prognos.db` har skjemaversjon 1 og stopper nå med AD-13-meldingen. Den må slettes før `python -m prognos` starter.

## Spec Change Log

## Review Triage Log

Runde 1 (2026-12-03). Lag: Blind Hunter (BH), Edge Case Hunter (ECH), Verification Gap (VG).

| Funn | Vurdering | Rute | Begrunnelse |
|---|---|---|---|
| VG1 + BH12 (del): fem `produkt`-kolonner skrives, men leses aldri tilbake fra SQLite | medium | patch | Bekreftet. Testen velger bare `produkt_id`, `rang`, `flagg_kort_historikk`, `liste_wape` og `dommer`, så byttede verdier slipper gjennom. |
| VG2: `utfylt = 1` lagres aldri gjennom opplastingen | medium | patch | Bekreftet. `syntetisk.csv` har ingen hull, og testen med 9 sifre har én rad. |
| VG3: NaN/inf-vakten er testet for 2 av 5 kilder | medium | patch | Bekreftet. Ingen test setter verdi i `total_wape.*` eller `total_dekning.sesongnaiv`. |
| VG4 + BH8 (del): logging med stakk er ikke testet for `kjoring` eller for `uventet_feil` i `api/feil.py` | medium | patch | Bekreftet ved grep: bare `innlasting`-grenen for `uventet` har `caplog`. |
| BH3: `/api/datasets` står som literal i både ruten og `OPPLASTING_STI` | low | patch | Bekreftet. Gis sti et nytt navn, faller håndtererne stille tilbake til `{detail}`. Rettingen er direkte. |
| BH1: annen 4xx enn 400 beholder statusen | false | avvist | Starlette kaster bare `HTTPException(400)` ved multipart-feil (`starlette/requests.py:297, 311`). Ingen annen 4xx kan nå ruten i dag. |
| ECH3, ECH6: `HTTPException` ≥ 500 på POST gir `{detail}` | false | avvist | Ingenting på ruten kaster `HTTPException` ≥ 500. Uventede unntak går til `uventet_feil` og gir `{rapport}` (testet). |
| BH2: `api/feil.py` importerer `feilet_rapport` fra `db/innlasting.py` | false | avvist | Speccen plasserer `feilet_rapport` i `db/innlasting.py`, og funnet nevner ingen konkret skade. |
| BH4: speccen og diffen er uenige om `typer.py`, status og datoer | false | avvist | `typer.py` trengte ingen endring fordi `Skallkode` hadde kodene fra før. `in-review` er workflow-status. 2026-12-03 er datoen for løsningen, og 2026-12-02 er datoen for beslutningen. |
| BH5: utviklerdatabasen stopper etter bump til versjon 2 | false | avvist | Dette er AD-13 slik det er ment. Meldingen sier selv at fila skal slettes. |
| BH6, ECH1: ingen grense for filstørrelse | low | avvist | Lokal app med én bruker (NFR-7: 200 × 36). En grense krever ny konstant, ny kode og ny melding, som ingen spec har bestilt (R1). Nevnes for Mathias. |
| BH7: `godkjent` med `datasett_id is None` gir 500 med `godkjent` | low | avvist | Kan ikke skje: `last_inn_datasett` gir alltid id sammen med `godkjent`. Rettingen krever en ekstra vakt. |
| BH8 (del): uvicorn logger stakken også til stderr | low | avvist | Kravet om stdout er oppfylt. Den ekstra kopien kommer fra Starlette/uvicorn, og det krever endring av middleware å fjerne den. |
| BH9, ECH4, ECH5: AD-2-sjekken fanger bare konstruktørkall | low | avvist | AC-en gjelder å «lage objekter». `insert()`, alias og `getattr` brukes ikke i koden, og sjekken ville blitt mer kompleks. |
| BH10: like testliteraler i to filer | low | avvist | Kosmetisk. Literaler i testen er et krav, og begge kopiene sammenlignes mot koden. |
| BH11, ECH2, VG-annet: `basicConfig` gjør ingenting hvis rotloggeren har håndterere | false | avvist | Sjekket: etter `import prognos.__main__` og uvicorns `dictConfig` har rotloggeren én `StreamHandler` til `<stdout>` (`disable_existing_loggers=False`). |
| BH12 (del): `skilletegn` `;` og `filnavn` `""` er ikke testet | low | avvist | Direkte tilordning fra `resultat`. Skilletegnet er testet i domenet. |
