---
title: 'Story 3.6: Lese-endepunkter og gjenåpning etter omstart'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_commit: '0231e63ce4cf3afed30f5ffbbf93073d3f083c7f'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Et datasett lagret med `POST /api/datasets` kan ikke hentes ut igjen. Kari må laste opp på nytt etter hver omstart (FR-6, F11, NFR-3, UJ-4).

**Approach:** Fire GET-endepunkter etter AD-9 leser de lagrede verdiene gjennom nye lesefunksjoner i `db/lesing.py` og serialiserer dem uendret med Pydantic-modeller i `api/skjema.py`. Lesingen kjører aldri pipelinen og tar aldri opplastingslåsen.

## Boundaries & Constraints

**Always:**
- Svarformene står ordrett i AD-9 og i Story 3.6 i `epics.md`. Feltnavnene er uten alias.
- `GET /api/datasets` sorteres på `opplastet` synkende og deretter `id` synkende. En tom database gir `[]`.
- `opplastet` er lagret som naiv UTC og serialiseres som ISO 8601 med `Z`, med mikrosekundene uendret. Eksempel: `2026-12-03T10:18:45.123456Z`.
- `rapport` og `sammendrag` valideres gjennom `Valideringsrapport` og `Sammendrag` og blir samme JSON-verdi som ved lagringen.
- Produktlisten sorteres på lagret `rang` (`ORDER BY rang`). `historikk` sorteres stigende på `maaned`. Ingen SQL-`SUM`/`AVG`, og ingenting regnes ut (AD-3).
- Produktdetaljen har foreløpig `prognose: []`, `scenariototal: null` og `backtest: {sesongnaiv: null, ets: null}`. Epic 4 og 5 fyller disse feltene.
- Ruten er `/api/datasets/{id}/products/{produkt_id:path}`. En URL-kodet `produkt_id` med `/`, mellomrom, `%`, `?`, `#` eller æøå hentes riktig.
- 404 `{detail}` med fast norsk tekst: «Fant ikke datasettet.» for ukjent `id`, også på `/products` og på produktdetaljen. «Fant ikke produktet.» for en ukjent `produkt_id` i et datasett som finnes. Et produkt som bare finnes i et annet datasett, gir 404.
- En `id` som ikke er et heltall, gir som før 422 `{detail}` «Forespørselen har ugyldige verdier.» (eksisterende håndterer, ingen endring).
- Tegnsettregelen: alle meldinger testes mot literaler i testen. Databasen leses i testene med `sqlite3` der verdier sammenlignes uavhengig av koden.
- R2: hver AC-test skal ha vært sett rød. R3: kommandoene kjøres i PowerShell.
- **Ved godkjenning** (Mathias, 2026-12-03): speccen skal dekke at `produkt_id` med spesialtegn som `/` virker i URL-en, at ukjent datasett eller produkt gir norsk 404, at F11 testes ved å starte appen på nytt mot samme databasefil, og at produktlisten er sortert på `rang`. README får en kort merknad om at backend-testene må kjøres fra `backend/`. Hva som skjer fra rotmappa, prøves i PowerShell og beskrives slik det faktisk er (R3).

**Never:** Nye tabeller, ny `SKJEMAVERSJON` eller prognose- og backtestdata (Epic 4 og 5). Endringer i `db/innlasting.py`, POST-ruten eller låsen. Frontend, zod eller proxy-test av `%2F` (Epic 6). Nye avhengigheter. Endring av `testdata/`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Resultat |
|---|---|---|
| Tom database | `GET /api/datasets` | 200 `[]` |
| To datasett | lastet opp etter hverandre | nyeste først |
| Lik `opplastet` | to rader med samme tid (satt med `sqlite3`) | høyest `id` først |
| Rapporten | `GET /api/datasets/{id}` | `rapport` == `rapport` fra POST-svaret |
| Ukjent datasett | `/api/datasets/999`, `/999/products`, `/999/products/P-101` | 404 «Fant ikke datasettet.» |
| Ukjent produkt | `/1/products/P-999` | 404 «Fant ikke produktet.» |
| Produkt i annet datasett | `P/1` bare i datasett 2, hentes fra datasett 1 | 404 «Fant ikke produktet.» |
| Spesielle tegn | `P/1`, `P 1`, `50%`, `A?B#C`, `Kjøttboller` URL-kodet | 200 med riktig `produkt_id` |
| Lås tatt | testen holder `app.state.innlastingslaas` | alle fire GET svarer 200 |
| Ikke-heltall | `/api/datasets/abc` | 422 `{detail}` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/db/modeller.py` -- `Datasett`, `Salg` og `Produkt`. Leses bare, endres ikke.
- `backend/src/prognos/db/lesing.py` (ny) -- async lesefunksjoner som tar `AsyncEngine`: `hent_datasettliste`, `hent_datasett`, `hent_produktliste` og `hent_produkt` (produkt + salg i én `AsyncSession`). De gir `None` for ukjent datasett eller produkt. `select(...)` bare, aldri `Datasett(...)`, slik at `tests/test_innlastingsvei.py` fortsatt er grønn.
- `backend/src/prognos/api/skjema.py` -- nye modeller: `DatasettElement`, `DatasettSvar` (rapport: `Valideringsrapport`, sammendrag: `Sammendrag`), `ProduktElement`, `HistorikkPunkt`, `PrognosePunkt{maaned, p10, p50, p90}`, `Scenariototal{p10, p50, p90}`, `Backtest{sesongnaiv: None, ets: None}` og `ProduktDetaljSvar`. `opplastet` får en serializer som gir `Z`.
- `backend/src/prognos/api/datasett.py` -- fire GET-ruter på samme `ruter`, med `request.app.state.motor`. 404 med `HTTPException(404, detail=...)`. `api/feil.py::http_feil` beholder egen tekst. Meldingskonstantene ligger i `api/datasett.py`.
- `backend/src/prognos/domene/typer.py` -- `Sammendrag`, `Valideringsrapport` og Literal-typene for nivå og dommer gjenbrukes i svarmodellene.
- `backend/src/prognos/domene/pipeline.py::kjoer` -- målet for spionen (`monkeypatch.setattr(pipeline, "kjoer", …)`, mønster fra `test_opplasting.py`).
- `backend/tests/conftest.py` -- `klient` og `db_sti`. F11-testen lager appen to ganger med `lag_app(db_sti)` og `lifespan_context`.
- `backend/tests/api/test_opplasting.py` -- mønster for `_last_opp` og `SYNTETISK`. Kopier hjelperen og ikke importer den (BH9 i 3.5 er avvist, og flytting er ikke bestilt).
- Nye testfiler (retro Epic 2: ikke la testfiler vokse): `backend/tests/api/test_lesing.py` (form, sortering, 404, tegn og lås) og `backend/tests/api/test_gjenaapning.py` (F11, F13 og spion).

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/db/lesing.py` -- lesefunksjonene -- AD-2, AD-3, AD-10.
- [x] `backend/src/prognos/api/skjema.py` -- svarmodellene og `Z`-serialisering -- AD-9.
- [x] `backend/src/prognos/api/datasett.py` -- fire GET-ruter og 404 -- AD-9, FR-6.
- [x] `backend/tests/api/test_lesing.py` -- matrisen, og formen på hvert svar mot literaler. Produktlisten for `syntetisk.csv` sammenlignes med rekkefølgen fra `test_godkjent_salg_er_lik_fila`. Historikken for P-121 sammenlignes med radene fra `syntetisk.csv` lest med `csv`.
- [x] `backend/tests/api/test_gjenaapning.py` -- F11, F13 og spionen.
- [x] `README.md` (avsnittet *Tester*) -- kort merknad om at backend-testene må kjøres fra `backend/` -- Mathias 2026-12-03.

**Acceptance Criteria:**
- Given et datasett lastet opp i én app, when en ny app lages med `lag_app` mot samme fil, then er alle fire svarene (liste, datasett, produkter og detaljen for hvert produkt i `syntetisk.csv`) like med `==` som før.
- Given at `pipeline.kjoer` er byttet ut med en teller etter opplastingen, when alle fire endepunktene kalles, then er telleren 0.
- Given samme innhold med komma og med semikolon, when detaljene for hvert produkt hentes, then er de like, og `GET /api/datasets/{id}` er ulik bare i `id`, `filnavn`, `opplastet` og `skilletegn`.

## Design Notes

`opplastet` lagres naivt (Story 3.4). Pydantic gir `Z` bare for en datetime med UTC-sone, så serializeren setter sonen før dumpingen:

```python
@field_serializer("opplastet")
def _utc(self, v: datetime) -> str:
    return v.replace(tzinfo=UTC).isoformat().replace("+00:00", "Z")
```

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne, også `tests/test_innlastingsvei.py`.

## Implementation Notes

- `tests/api/test_feilsvar.py::test_get_paa_opplastingsstien_gir_fortsatt_norsk_405` krevde 405 på `GET /api/datasets`, som denne storyen legger til. Testen bruker nå `DELETE` (omdøpt til `test_delete_paa_opplastingsstien_gir_fortsatt_norsk_405`) og tester fortsatt norsk 405.
- Produktdetaljen sjekker datasettet først (`hent_datasett`) og så produktet, så `/999/products/P-101` gir «Fant ikke datasettet.».
- F13-testen krever ikke ulik `opplastet`, fordi to opplastinger rett etter hverandre kan få samme tid med grov klokkeoppløsning. Ulikheten ellers er nøyaktig `{id, filnavn, skilletegn}`.
- `opplastet` serialiseres med `isoformat(timespec="microseconds")`, så også 0 mikrosekunder gir seks sifre (`…:45.000000Z`). Dette avviker fra koden i Design Notes (funn i review).
- En `id` utenfor 1..2**63-1 gir `None` i lesefunksjonene uten å spørre databasen, og dermed 404 «Fant ikke datasettet.». Uten vakten ga en for stor id `OverflowError` og 500 (funn i review).
- R2: hver ny test er sett rød med en mutasjon (sortering, `Z`, rang, historikkrekkefølge, 404-tekstene, datasettsjekk og datasettfilter, `:path`, pipelinekall i ruten, ustabilt svar, lås i ruten, `id: str`, endret rapport, endret `antall` i semikolonfila).
- R3: fra rotmappa i ren PowerShell gir `uv run pytest` «error: Failed to spawn: pytest» / «program not found» (exit 2). Med `backend/.venv` aktivert (som i VS Code) starter pytest uten `backend/pyproject.toml`-innstillingene og gir 28 failed og 55 errors.

## Spec Change Log

## Review Triage Log

Runde 1 (2026-12-03). Lag: Blind Hunter (BH), Edge Case Hunter (ECH), Verification Gap (VG).

| Funn | Vurdering | Rute | Begrunnelse |
|---|---|---|---|
| ECH1 + BH1: `id` utenfor SQLites INTEGER-område gir 500 | medium | patch | Reprodusert: `/api/datasets/99999999999999999999` og `/products` gir `OverflowError` og 500 «Det oppstod en intern feil.». Ukjent datasett skal gi 404. Lesefunksjonene gir `None` utenfor 1..2**63-1. `0` og `-1` testes også. |
| VG1: produktdetaljen er verdisjekket bare for P-121 | medium | patch | Bekreftet. P-121 har allerede verdiene som en hardkoding av `prognosemodell=None`, `dommer=None` og `flagg_ets_taper=False` ville gitt, og testene i `test_gjenaapning.py` sammenligner bare svar med svar. Det kommer en test av P-101 med literaler, og en test der `dommer`, `flagg_ets_taper` og `liste_wape` settes med sqlite3. |
| ECH2 + BH4 (del): `opplastet` uten brøkdel når mikrosekundene er 0 | low | patch | Bekreftet (`isoformat()`). Formatet varierer mellom datasett. Rettingen er ett argument (`timespec="microseconds"`). |
| ECH3 + BH4 (del): serializeren gir feil tid for en tidssone som ikke er UTC | false | avvist | Kolonnen er `Mapped[datetime]` uten sone. SQLAlchemy på SQLite gir alltid en naiv datetime, og bare `_skriv` skriver naiv UTC. |
| ECH4 + BH5: tom `produkt_id` (`/products/`) | low | avvist | Prøvd: gir 404 «Fant ikke produktet.», som stemmer (produktet `""` finnes ikke). Frontend bygger aldri den URL-en. `%2F` gjennom proxyen hører til Epic 6 (Never). |
| ECH5: lagret verdi utenfor Literal gir ValidationError | false | avvist | Bare pipelinen skriver, med de samme Literal-typene (`domene/typer.py`). |
| ECH6 + BH2: datasettsjekk og produkt leses i to økter, og hele `Datasett`-raden lastes | low | avvist | Ingenting sletter datasett, så det kan ikke bli et inkonsistent øyeblikksbilde. Den ekstra lesingen tar millisekunder. Rettingen krever omstrukturering av `hent_produkt`. |
| BH3: 404 og 422 mangler i OpenAPI `responses` | low | avvist | Frontend bruker en håndskrevet zod-kopi (AD-9) og ikke generert kode. Det ville gitt nytt offentlig skjema som ingen har bestilt (R1). |
| BH6: `teller.kall == 0` kan ikke slå ut alene fordi spionen kaster | low | avvist | Testen som helhet feiler når pipelinen kalles (500 i `_hent_ok`), og den ble sett rød med et pipelinekall i ruten. Kosmetisk. |
| BH7: README-merknaden er vag | false | avvist | Mathias ba om en kort merknad. Feilmeldingen fra rotmappa står ordrett, og atferden er prøvd i PowerShell (R3). |
| BH8: workflow-filene og ki-loggen mangler i diffen | false | avvist | Diffen dekker bevisst backend og README, som i 3.5. Ki-loggen føres når storyen settes til `done`. |
| BH9: hardkodede antall og hjelpere kopiert mellom testfilene | low | avvist | Testdataene endres aldri for hånd (SM-C1), og 24 er fasit. Flytting av hjelperne er avvist før (BH9 i 3.5). |
