---
title: 'Story 4.3: Prognose og scenarioer i opplastingen og i API-et'
type: 'feature'
created: '2026-12-05'
status: 'done'
baseline_commit: '6ddbf794a9edc3617e928b7e4d73f5c78848d392'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Kjernen lager prognose (4.1) og scenarioer (4.2), men ingenting av det kjøres ved opplasting, lagres eller vises i API-et. Produktdetaljen svarer alltid `prognose: []` og `scenariototal: null`. Et unntak fra selve `StatsForecast.forecast` rapporteres i dag som `uventet` og ikke som `kjoring`.

**Approach:** `pipeline.kjoer` kjører `lag_prognose` og `lag_alle_scenarioer` etter klassifiseringen, og `Kjoreresultat` får dem med. `last_inn_datasett` skriver tabellen `prognose` og scenariofeltene på `produkt` i samme transaksjon som resten. `SKJEMAVERSJON` går fra 2 til 3. Produktdetaljen serialiserer de lagrede heltallene uendret. Unntak fra modellkallet gjøres om til `KjoringFeil` med det opprinnelige unntaket som årsak (`raise … from e`), slik at skallet gir `kjoring` og `logger.exception` logger hele stakken (beslutningsloggen 2026-12-05).

## Boundaries & Constraints

**Always:**
- Ren kjerne (AD-1): oversettelsen av unntaket skjer i `domene/modeller.py` rundt `sf.forecast`. `domene/` importerer fortsatt aldri `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`.
- Alt eller ingenting: en `KjoringFeil` fra prognosen eller scenarioene, også en som kommer fra et unntak i statsforecast, gir `500 {rapport}` med status `feilet`, koden `kjoring` og `KJORING_MELDING`. Ingen rader lagres i noen tabell, heller ikke i `prognose`. Loggposten på ERROR fra `prognos.db.innlasting` har `exc_info`, og stakken viser det opprinnelige unntaket fra spionen.
- Lagring (AD-3): `prognose(datasett_id, produkt_id, maaned)` er nøkkelen, og `p10`, `p50` og `p90` er heltall som ikke kan være NULL. `produkt` får `scenario_p10`, `scenario_p50` og `scenario_p90`, som er `NULL` uten prognose. `last_inn_datasett` er eneste vei inn (AD-2), også for seed.
- API (AD-9): `PrognosePunkt` og `Scenariototal` får `int` i stedet for `float`. `prognose` har 6 måneder sortert stigende. `scenariototal` er de lagrede summene, og verken SQL eller API regner summer. For `ingen` er `prognose` `[]` og `scenariototal` `null`.
- AD-13: en databasefil med versjon 2 stopper backend med `GAMMELT_SKJEMA_MELDING`. Ingen Alembic.
- R2: hver AC-test skal ha vært sett rød, også spiontesten på `StatsForecast.forecast` (rød før `try/except` i `modeller.py`, med koden `uventet`). Forventede verdier i API-testene sammenlignes med uavhengige verdier eller egenskaper (rekkefølge, sum, antall), ikke med kjernens egen output.

- Mathias, 2026-12-05, ved godkjenningen: F11-raden og `ingen`-raden i matrisen skal ha egne, navngitte tester i `tests/api/test_prognose_api.py`. Begge skal være sett røde (R2). F11 blir rød ved at prognosen ikke lagres og bare ligger i minnet, og `ingen` blir rød ved at `None` lagres som 0.

**Never:** Endringer i avrundingen, modelloppsettet eller `scenario.py`. Backtest, dommer og WAPE (Epic 5). Merknaden om bredt spenn og frontend (Epic 6). Logging av kjøretid per pipelinesteg (ikke bestilt i noen story ennå, R1). Endring av `testdata/`. Ny avhengighet eller konfig (R1). Andre unntak enn de fra modellkallet gjøres ikke om til `kjoring`.

## I/O & Edge-Case Matrix

| Scenario | Input | Resultat | Feil |
|---|---|---|---|
| Ett produkt, 24 måneder | CSV 2024-11 … 2026-10 | `prognosemodell` `ets`, 6 måneder 2026-11 … 2027-04, P10 ≤ P50 ≤ P90, ingen negative (F1, F2) | – |
| `syntetisk.csv` | opplasting | alle 24 `produkt_id` i `GET …/products`. 23 har 6 prognosemåneder, og `ingen`-produktet har `[]` og `null` (F3, F5) | – |
| Scenariototal | hvert produkt med prognose | `scenariototal.pX == sum(m.pX for m in prognose)` for X = 10, 50, 90 (F6) | – |
| Kjøringsfeil i prognosen | `lag_prognose` kaster `KjoringFeil` | `500`, `kjoring` | 0 nye rader i alle fire tabellene |
| Unntak fra statsforecast | spion på `StatsForecast.forecast` kaster `RuntimeError` | `500`, `kjoring` (ikke `uventet`) | 0 nye rader. Loggposten har stakken, og `RuntimeError` er årsaken |
| Under 12 måneder (`ingen`) | CSV med ett produkt på 11 måneder og ett på 24 | opplastingen er `godkjent` (201, ingen feil). `ingen`-produktet har `prognosemodell` `null`, `prognose: []` og `scenariototal: null` i API-et, og `scenario_p10`, `scenario_p50` og `scenario_p90` er alle tre NULL i databasen | – |
| Omstart (F11) | appen lages på nytt mot samme fil | `prognose` og `scenariototal` identiske for både et `ets`-, et `sesongnaiv`- og et `ingen`-produkt fra `syntetisk.csv`. Testen sammenligner de to svarene felt for felt og sjekker at prognosen ikke er tom for `ets` | – |
| Komma og semikolon (F13) | samme innhold med begge skilletegn | `prognose` og `scenariototal` identiske | – |
| Gammelt skjema | databasefil med versjon 2 | backend stopper med `GAMMELT_SKJEMA_MELDING` | – |

</frozen-after-approval>

## Code Map

Alle stiene er under `backend/`.

- `src/prognos/domene/typer.py:167` -- `Kjoreresultat` får `prognoser: dict[str, tuple[Prognosemaaned, ...]]` og `scenarioer: dict[str, Scenarioer]`. Bruk `Mapping` eller `tuple` hvis frozen krever det.
- `src/prognos/domene/pipeline.py:50-82` -- klassifiseringen bygger `produkter`. Kall `lag_prognose(salg, produkter, siste_maaned)` og så `lag_alle_scenarioer(...)` før `return`.
- `src/prognos/domene/modeller.py:115-116` -- `_kjoer_modell` kaller `sf.forecast`. Pakk kallet inn: `except Exception as e: raise KjoringFeil(...) from e`. `KjoringFeil` selv skal ikke pakkes inn på nytt.
- `src/prognos/db/modeller.py:51` -- ORM-modellen `Produkt` får tre `Mapped[int | None]`. Ny ORM-modell `Prognose` (tabellen `prognose`) med FK til `datasett` og nøkkelen (`datasett_id`, `produkt_id`, `maaned`). Eksporter den i `src/prognos/db/__init__.py`.
- `src/prognos/db/innlasting.py:87-134` -- `_barnerader` lager også `Prognose`-rader og scenariofeltene. `except KjoringFeil` (l.193) logger allerede med `logger.exception`, så den trenger ingen endring.
- `src/prognos/db/lesing.py:63` -- `hent_produkt` / `ProduktMedHistorikk` får også prognoseradene, sortert på `maaned`.
- `src/prognos/api/skjema.py:72-87` -- `float` → `int`, og «Fylles i Epic 4» fjernes.
- `src/prognos/api/datasett.py:105-128` -- fyll `prognose` og `scenariototal` fra de lagrede verdiene. `scenariototal` er `None` når `scenario_p50` er `NULL`.
- `src/prognos/konstanter.py:17` -- `SKJEMAVERSJON = 3`.
- Testene som må følge med:
  - `tests/api/test_oppstart.py:88` (`test_skjemaversjon_er_2`) og `:108` (kolonnene gjennom PRAGMA, nå også `prognose`).
  - `TABELLER` / `_antall_rader` i `tests/api/test_opplasting.py:28`, `test_seed.py:45`, `test_samtidighet.py:111` og `test_filstoerrelse.py:71`. De får `prognose`.
  - `MODELLER` i `tests/test_innlastingsvei.py:14`.
  - `tests/api/test_lesing.py:245-274`, som har `prognose: []` for P121/P101. Sjekk nivået og rett testen.
  - `test_seed.py:56` får tellingen `prognose` = 23 × 6 = 138.
- Mønstre som gjenbrukes:
  - `test_kjoringfeil_gir_500_kjoring_og_ingen_rader` (`test_opplasting.py:238`) for caplog og nullrader.
  - `_klient(db_sti)` i `test_gjenaapning.py:25` for F11. F13-testen (`:105`) sammenligner allerede hele detaljsvaret og dekker prognosedelen når den er fylt.

## Tasks & Acceptance

**Execution:**
- [x] `src/prognos/domene/modeller.py` -- unntak fra `sf.forecast` blir `KjoringFeil` med årsak.
- [x] `src/prognos/domene/typer.py`, `pipeline.py` -- `Kjoreresultat` med prognoser og scenarioer.
- [x] `src/prognos/konstanter.py`, `db/modeller.py`, `db/__init__.py` -- skjema v3.
- [x] `src/prognos/db/innlasting.py`, `db/lesing.py` -- skrive og lese.
- [x] `src/prognos/api/skjema.py`, `api/datasett.py` -- produktdetaljen.
- [x] `tests/domene/test_modeller.py` -- en spion som kaster, gir `KjoringFeil` med `__cause__` som er spionens unntak.
- [x] `tests/api/test_prognose_api.py` -- ny: matriseradene for 24 måneder, `syntetisk.csv`, scenariototal, kjøringsfeil, statsforecast-unntak (med caplog), F11 og F13.
- [x] `tests/api/test_oppstart.py` -- versjon 3 og en fil med versjon 2 som stopper. Rett de eksisterende testene fra Code Map.

**Acceptance Criteria:**
- Given at skjemaet opprettes, when tabellene leses med PRAGMA, then finnes `prognose` med nøkkelen (`datasett_id`, `produkt_id`, `maaned`) og INTEGER `p10`/`p50`/`p90`, og `produkt` har `scenario_p10`/`p50`/`p90`, som kan være NULL.
- Given første oppstart med seed, when tabellene telles, then har `prognose` 138 rader.
- Given hele testpakken, when `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` kjøres i PowerShell, then er alt grønt, også `test_importer.py` og `test_innlastingsvei.py`.

## Implementation Notes

- To tester i `tests/api/test_samtidighet.py` lastet opp den ekte `syntetisk.csv` på nytt med serverfristen 0,2 s etter tidsavbruddet. Med prognosen bruker pipelinen mer enn 0,2 s, så testene setter `app.state.serverfrist_s` tilbake til `SERVERFRIST_S` før neste opplasting. Hensikten (låsen slippes) er den samme.
- Ekstra test `test_feil_ved_skriving_av_prognosen_ruller_tilbake_alt` gir R2-mutasjonen «prognoseradene i egen transaksjon» noe å feile på: en dobbel måned bryter nøkkelen i `prognose` under skrivingen, og ingen rader blir igjen.
- Matrisen sier «godkjent (200, ingen feil)» for `ingen`-raden. `POST` svarer `201` (AD-9), og testen sjekker `201`, `godkjent` og tom `feil`. `GET` svarer `200`.
- R2 sett rødt: uten `except Exception` (uventet), uten `from e`, `SKJEMAVERSJON = 2`, `None` lagret som 0 (`ingen`-testen), API-et som regner `p50` selv, prognosen i egen transaksjon etter commit, og prognosen holdt i minnet per app i stedet for lagret (F11-testen).

## Spec Change Log

- 2026-12-05, Mathias, etter implementeringen: den låste matriseraden «Under 12 måneder (`ingen`)» er rettet fra «godkjent (200, ingen feil)» til «godkjent (201, ingen feil)».
  - **Årsak:** `POST /api/datasets` svarer 201 ved `godkjent` (AD-9). 200 var en skrivefeil i planleggingen. Implementeringsagenten meldte avviket, og det ble lagt fram for Mathias etter regelen fra retroen for Epic 3.
  - **Kode og tester:** ingen endring. Testen sjekket allerede 201, `godkjent` og tom `feil`.

## Review Triage Log

Runde 1 (blind, edge case, verification gap). Verification gap fant ingen hull.

| # | Funn | Vurdering | Begrunnelse / rute |
|---|---|---|---|
| 1 | `scenarioer` mangler en `produkt_id` → `KeyError` → `uventet` (edge, blind) | low | Når ikke fram: `lag_prognose` gir nøkler for alle produktene (4.1), og `lag_alle_scenarioer` gir én per prognosenøkkel (4.2). Fiksen er en ny vakt. Avvist. |
| 2 | `prognoser` med ekstra `produkt_id` gir foreldreløse rader (edge, blind) | low | Når ikke fram av samme grunn. Avvist. |
| 3 | Ingen sammensatt FK fra `prognose` til `produkt` (edge, blind) | low | `salg` har samme mønster (bare FK til `datasett`), og AD-3 krever bare nøkkelen. Eneste skriver er `last_inn_datasett`. Avvist. |
| 4 | Summen av seks P-verdier flyter over INTEGER (edge) | false | `antall` har høyst 9 sifre (beslutningsloggen 2026-12-02). Seks prognoser langt over det er fortsatt mange størrelsesordener under 2^63. Avvist. |
| 5 | Halvfylte `scenario_pX` eller totaler uten prognose blir `null` uten varsel (edge, blind) | low | Når ikke fram: `Scenarioer` setter enten alle tre totalene eller ingen, og eneste skriver er innlastingen. Fiksen er en ny vakt ved lesing. Avvist. |
| 6 | `StatsForecast(...)` og `_lag_modell` står utenfor `try` og gir fortsatt `uventet` (edge, blind) | low | Ekte: beslutningen gjelder unntak fra modellkallet, og oppsettet er en del av det. Fiksen er å flytte to linjer inn i `try`. Patch med test (R2). |
| 7 | `except Exception` er for vid (MemoryError, API-endringer) (blind) | false | Beslutningsloggen 2026-12-05 sier at alle unntak fra statsforecast-kallet skal gi `kjoring`, og stakken logges. Avvist. |
| 8 | Rollback-testen sjekker bare 500 (edge, blind) | low | Ekte: en annen 500 før skrivingen ville også gitt grønt. Patch: sjekk kroppen (`uventet`) og at `exc_info` er `IntegrityError`. |
| 9 | AD-9-testen endrer bare `scenario_p50` (blind) | low | Ekte: et API som leser p50 og summerer p10 og p90 selv, ville passert. Patch: endre alle tre kolonnene. |
| 10 | Tidsbudsjettet for den ekte pipelinen er ikke testet (blind) | low | Seed- og opplastingstestene kjører hele `syntetisk.csv` med den vanlige fristen (110 s) og er grønne. Hele pakken tar under 60 s. 60 s-kravet hører til Epic 5. Avvist. |
| 11 | Testhjelperne er kopiert (`_antall_rader`, `_klient`, `KJORING`), og F13 er testet to ganger (blind) | low | Kosmetisk, og mønsteret med lokale hjelpere finnes fra før. Den egne F13-testen er bestilt i matrisen. Avvist. |
| 12 | PRAGMA-testen sjekker ikke typene til nøkkelkolonnene (blind) | low | Nøkkelrekkefølgen er sjekket, og typene kommer fra de samme `Mapped`-typene som i `salg`. Avvist. |
| 13 | `test_produktdetalj_for_p101` sjekker bare egenskaper (blind) | low | At verdiene leses fra databasen og er `int`, dekkes av `test_scenariototal_leses_fra_databasen` og `_sjekk_prognose`. Avvist. |

Utfall: patch 6, 8 og 9 er gjort. Den nye testen `test_unntak_fra_modelloppsettet_gir_kjoringfeil_med_aarsak` var rød før flyttingen, og AD-9-testen ble rød både når API-et summerte P10 selv og når det summerte P90 selv (R2). Ingenting er utsatt. Etter patchene: 333 passed i PowerShell uten `PYTHONIOENCODING`.

## Design Notes

R2-mutasjoner som skal gi rødt: uten `try/except` rundt `sf.forecast` (gir `uventet`), uten `from e` (årsaken mangler i loggposten), prognoseradene skrevet etter commit eller i en egen transaksjon (rader blir igjen), `SKJEMAVERSJON` som ikke er økt. F6-testen kan ikke se om API-et regner summen selv i stedet for å lese `scenario_pX`. Derfor endrer en egen test `produkt.scenario_p50` direkte i SQLite-fila etter opplastingen og sjekker at `GET` gir den endrede verdien (AD-9: lagrede verdier serialiseres uendret).

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
