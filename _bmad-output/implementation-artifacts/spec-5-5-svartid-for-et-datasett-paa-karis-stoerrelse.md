---
title: 'Story 5.5: Svartid for et datasett på Karis størrelse'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: '646f49147c348c13dbe94b1517405b647236fb68'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-5-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Ingen test viser at NFR-7 holder, altså at 200 produkter × 36 måneder er ferdig innen 60 s gjennom API-et. I tillegg kjører hver opplasting av `syntetisk.csv` nå backtesten. Det økte tiden for testpakken fra 68 s til 330 s (målt 325 s i dag, 2026-12-08). Rundt 85 kjøringer av kjernen à cirka 3,3 s står for nesten hele tiden.

**Approach:** Lag en treg pytest-test som genererer 200 × 36 i `tmp_path` og laster fila opp to ganger: først en oppvarming som bare måles og skrives ut, deretter en kjøring som skal gi `201` innen 60 s. README får kommandoen for de trege testene, maskinen og den målte tiden. Testene som bare leser det syntetiske datasettet, deler én opplasting gjennom en felles fikstur.

## Boundaries & Constraints

**Always:**
- Den store fila lages med `testdata/generator.py --produkter 200 --maaneder 36 --ut <tmp_path>/…` (seed 42 som standard) og sjekkes aldri inn.
- Svartidstesten laster opp to ganger etter hverandre gjennom `POST /api/datasets`. Låsen (AD-10) tillater ikke samtidige opplastinger. Begge tidene måles med `time.perf_counter` og skrives ut med `print`, så de vises med `-s`. Andre kjøring: `201`, `rapport.status == "godkjent"`, `antall_produkter == 200`, og en produktdetalj med `prognose` og `backtest.ets` ≠ `null`. Tiden skal være under 60 s.
- Den trege testen er merket `treg` og kjøres ikke av `uv run pytest`. README har kommandoen for å kjøre den, en linje som starter med `Maskin:` (prosessor, minne, operativsystem) og den målte tiden. `tests/test_repo.py` sjekker kommandoen og `Maskin:`-linjen.
- Er den kalde kjøringen over 80 % av `SERVERFRIST_S` (88 s), føres det som funn i `issues.md` (AD-2 *Deferred*: oppvarming ved oppstart).
- Felles fikstur: én opplasting av `syntetisk.csv` gjennom API-et per testøkt. Hver test som bruker fiksturen, får sin egen kopi av databasefila og en ny app mot kopien. Bare tester som ikke endrer databasen og ikke trenger tom database, flyttes over. Tester som endrer databasen eller trenger tom database, beholder sin egen opplasting (krav fra Mathias 2026-12-08).
- **Gjenbruk av kjernekjøringen (beslutning fra Mathias 2026-12-08, valg 1B):** en autouse-fikstur i `backend/tests/api/conftest.py` bytter `pipeline.kjoer` med en versjon som husker resultatet per innholdsbytes for hele testøkta, og leverer en dypkopi ved hver retur. Gjenbruket ligger bare i testoppsettet, aldri i `src/`. Tester som er avhengige av den ekte kjøringen, slår det av. Det gjelder spioner (`cross_validation`, `kjoer`), feilinjeksjon (omslag rundt `kjoer`, feil ved skriving), serverfrist og lås (`test_samtidighet.py`, seeding som venter på låsen) og F13-testene for determinisme (komma og semikolon). En egen test viser at gjenbruket faktisk er av for disse, og at det er på for en vanlig test.
- **Treg test (beslutning fra Mathias 2026-12-08, valg 2a):** `--treg`-flagget legges inn med `pytest_addoption` i `backend/tests/conftest.py`, og markøren `treg` registreres i `pytest_configure`. Uten `--treg` hoppes `treg`-tester over. Kommandoen er `uv run pytest --treg -m treg`. Ingen endring i `pyproject.toml`.
- Ingen nye pakker. Ingen påstand svekkes, og ingen test fjernes. R2: AC-testene er sett røde.
- Tiden for hele pakken måles i PowerShell før og etter (før: 325 s). Begge tidene føres i sesjonsloggen.
- **136 s-målet (beslutning fra Mathias 2026-12-08, valg A):** implementer som besluttet og mål tiden i PowerShell. Blir den over 136 s, føres to ting. I `issues.md` kommer et funn med tidene per gruppe: lesetester, feilinjeksjon, lås og serverfrist, F13 og spioner, og resten. I beslutningsloggen i `docs/research/research-plan.md` kommer en ny rad om at målet på 136 s erstattes av den målte tiden. Begrunnelsen er at vilkårene om ekte kjøring for feilinjeksjon, lås, serverfrist, F13 og spioner veier tyngre enn testtiden. Storyen kan settes til `done`.

**Never:** Endringer i `src/` (testene, README og den nye raden i beslutningsloggen er det eneste som endres). Endring av `testdata/`. Lavere krav enn 60 s for andre kjøring. Oppvarming ved oppstart av backend (utsatt etter AD-2).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Varm kjøring | 200 × 36, andre opplasting | `201` med prognose og backtest, < 60 s | testen feiler med målt tid |
| Kald kjøring | 200 × 36, første opplasting | tiden skrives ut, ingen grense | over 88 s: funn i `issues.md` |
| Vanlig kjøring | `uv run pytest` | den trege testen kjøres ikke | N/A |

</frozen-after-approval>

## Code Map

- `testdata/generator.py:187-250` -- `generer_stort`/`--produkter --maaneder --ut`. Gjenbrukes via subprocess som i `tests/testdata/test_generator.py:60` (`kjoer_generator`). Ingen endring.
- `backend/tests/conftest.py` -- `db_sti`, `klient`. Her kommer `syntetisk_opplastet` (sesjonsskop, synkron: `asyncio.run` med `lag_app(…, seed_sti=None)` + `ASGITransport`, gir databasefil, `datasett_id` og POST-svaret) og en funksjonsskopt fikstur som kopierer fila til `tmp_path` og gir en klient mot kopien. Dessuten `--treg` og markørene (2a).
- `backend/tests/api/conftest.py` -- ny: fiksturen `gjenbrukt_kjoering` (autouse, husker resultatet per bytes i en ordbok på modulnivå, `copy.deepcopy` ved retur). Avslag med en markør registrert i `tests/conftest.py`, `pytest_configure` (for eksempel `ekte_kjoering`), satt på testene eller modulene som er avhengige av den ekte kjøringen. Hele `test_samtidighet.py` får `pytestmark`.
- `backend/tests/api/test_gjenbruk.py` -- ny: viser at `pipeline.kjoer` er den ekte funksjonen i en test med `ekte_kjoering`, at den er byttet ut uten markøren, og at alle testene i listen over avhengige har markøren (samles inn via `request.session.items`).
- Flyttes til fiksturen (leser bare): `test_lesing.py` `test_ukjent_datasett_gir_404` (12), `test_ukjent_produkt_gir_404`, `test_produktdetalj_for_p101`/`p121`, `test_produktliste_sortert_paa_rang`; `test_backtest_api.py` `formen…`, `nfr5…`, `f7…`, `f8…`, `sammendraget_kan_regnes_etter…`, `listen_er_sortert…`, `godkjent_opplasting_skriver_backtest_radene`; `test_prognose_api.py` `test_syntetisk_alle_produkter_og_ingen`, `test_prognoseradene_i_databasen`; `test_opplasting.py` `test_godkjent_salg_er_lik_fila`. Sjekk hver kandidat for skriving før flyttingen.
- Beholder egen opplasting: alt som kaller `_sett_opplastet`, `UPDATE`, laster opp flere ganger, tester selve POST-svaret og tidspunktet (`test_godkjent_gir_201_og_lagrer_alt`), låsen, seed, F11/F13 og feilinjeksjon.
- `backend/tests/api/test_svartid.py` -- ny treg test.
- `backend/tests/test_repo.py` -- `README_KOMMANDOER` + `Maskin:`-sjekk.
- `README.md:65-90` -- seksjonen *Tester*.

## Tasks & Acceptance

**Execution:**
- [x] `backend/tests/conftest.py` -- `--treg`, markørene `treg` og `ekte_kjoering`, og fiksturen for felles opplasting.
- [x] `backend/tests/api/conftest.py` -- gjenbruk av kjernekjøringen. Markér de avhengige testene med `ekte_kjoering`.
- [x] `backend/tests/api/test_gjenbruk.py` -- testen som viser at gjenbruket er av for de avhengige testene og på for vanlige tester.
- [x] `backend/tests/api/test_lesing.py`, `test_backtest_api.py`, `test_prognose_api.py`, `test_opplasting.py` -- flytt lesetestene til fiksturen, uten å endre påstandene.
- [x] `backend/tests/api/test_svartid.py` -- NFR-7-testen.
- [x] `README.md`, `backend/tests/test_repo.py` -- kommando, maskin og målt tid, og testen av dem.
- [x] Mål pakken i PowerShell. Over 136 s: funn i `.logs/<bruker>/issues.md` med tidene per gruppe og en ny rad nederst i beslutningsloggen i `docs/research/research-plan.md` (eksisterende rader endres ikke).

**Acceptance Criteria:**
- Given `uv run pytest --treg -m treg` fra `backend/` i PowerShell, when den kjøres, then består svartidstesten og skriver ut begge tidene.
- Given `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` i PowerShell, when den tas tid på, then er alt grønt, og tiden er under 136 s (eller funn og ny rad i beslutningsloggen etter valg A).
- Given svartidstesten med grensen satt til 0,001 s, when den kjøres, then feiler den (R2). Given en lesetest som bruker fiksturen og bytter til feil `datasett_id`, then feiler den.

## Implementation Notes

## Spec Change Log

## Review Triage Log

| # | Funn | Kilde | Vurdering | Begrunnelse | Rute |
|---|---|---|---|---|---|
| 1 | Gjenbruket kan forgiftes eller skjule feilinjeksjon, og markørsjekken bruker en håndført liste | VG, BH, ECH | medium | Ingen nåværende umerket test patcher noe under `pipeline.kjoer` (VG grepet alle `monkeypatch.setattr` i `tests/api/`), men en ny umerket feilinjeksjonstest vil passere eller feile avhengig av rekkefølgen. Listen følger valg 1B i den låste delen. En vakt vil utvide beslutningen. | defer (legges fram for Mathias) |
| 2 | Statusen for den kalde opplastingen sjekkes ikke | VG, BH, ECH | low | Feiler oppvarmingen (tidsavbrudd, 409), feiler den varme kjøringen av feil grunn, eller så skjules feilen. Rettelsen er én påstand. | patch |
| 3 | «33 s for begge opplastingene» er tvetydig | BH | low | Kan leses som 33 s til sammen. Direkte rettelse. | patch |
| 4 | Det syntetiske datasettet regnes to ganger per økt | BH | low | Sant (sesjonsfiksturen kjører før autouse-fiksturen), men det koster ~3 s, og rettelsen kobler to conftest-filer. | avvist |
| 5 | Maskinlinjetesten krever ikke prosessor og sjekker ikke målt tid | BH | low | Speccen krever at testen sjekker kommandoen og `Maskin:`-linjen, og det gjør den. Strengere tekstsjekk gir mer kompleksitet uten tydelig gevinst. | avvist |
| 6 | README forklarer ikke `--treg`/`-m treg` hver for seg eller `ekte_kjoering` | BH | low | Riktig kommando står der, og markøren er dokumentert i conftest og `pytest --markers`. | avvist |
| 7 | `issues.md`: gamle punkter er ikke lukket, og det nye står som åpent | BH | false | Lukkingen gjøres av `sesjonslogg` ved slutten av økta. Det nye punktet er funnet som valg A krever. | avvist |
| 8 | Raden i beslutningsloggen setter ingen ny grense, og 179 s mot 175 s er uforklart | BH | low | Innholdet følger valg A. Differansen er innsamling og oppsett utenfor `--durations`. | avvist |
| 9 | Fiksturnavnene avviker fra Code Map | BH | low | Rettelsen vil være å endre speccen. | avvist |
| 10 | Ingen test viser at dypkopien beskytter mot mutasjon, eller at `Valideringsrapport` gjenbrukes | BH | low | `copy.deepcopy` er standardbibliotek. Identitetssjekkene viser at kopien lages. | avvist |
| 11 | Mangler ki-logg og `done` | BH | false | Gjøres når storyen settes til `done`, etter gjennomgangen. | avvist |
| 12 | Delvis utvalg (`-k`, node-id) gir feilaktig «finnes ikke lenger» | ECH | low | Sant når bare noen tester i en listet modul velges sammen med `test_gjenbruk.py`. Uvanlig bruk, og `continue` vil svekke sjekken for omdøping som er sett rød. | avvist |
| 13 | `syntetisk_opplastet` sammen med `db_sti`/`klient` gir samme sti | ECH | false | Ingen test bruker begge. En framtidig test feiler høyt med `FileExistsError`, den deler ikke stille. | avvist |
| 14 | `-m treg` uten `--treg` hopper over med kode 0 | ECH | low | Skip-grunnen viser riktig kommando, og README har den. Vakten legger til en gren. | avvist |

## Design Notes

**Kopi per test.** Fiksturen kopierer den ferdige fila, så en lesetest aldri ser en annen tests endringer, og rekkefølgen i økta spiller ingen rolle. Ny app mot kopien er billig (bare skjemasjekk). F11 viser allerede at lesing etter gjenåpning gir samme svar.

**`asyncio.run` i sesjonsfiksturen.** Synkrone fiksturer kjøres utenfor pytest-asyncios løkke, så det trengs ingen ny `loop_scope`-konfig.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; Measure-Command { uv run pytest }` -- forventet: alt grønt, tiden føres i sesjonsloggen.
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest --treg -m treg -s` -- forventet: grønt, tidene skrevet ut.
