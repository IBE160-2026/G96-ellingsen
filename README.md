# G96 — Agent47

Gruppeprosjekt i **IBE160 Programmering med KI** ved Høgskolen i Molde, høsten 2026 (15 studiepoeng).

Repoet inneholder gruppens applikasjon PROGNOS (salgsprognoser for småbedrifter) og dokumentasjon av utvikling, testing og kvalitetssikring med KI.

## Medlemmer

- Mathias Ellingsen

## Kjøre PROGNOS lokalt

PROGNOS kjører helt lokalt. Du trenger ikke Docker, miljøvariabler, `.env`-fil, API-nøkler eller betalte tjenester. Bare installasjonen trenger nett. Etter installasjonen virker appen og testene uten nett.

### Forutsetninger

| Verktøy | Versjon |
|---------|---------|
| Python | 3.12 (uv henter den selv hvis den mangler) |
| uv | 0.13.x |
| Node.js | ≥ 22.12 (med npm) |
| git | for å klone repoet |

uv installeres etter oppskriften på <https://docs.astral.sh/uv/getting-started/installation/>. Node.js (med npm) lastes ned fra <https://nodejs.org/>.

### Terminal på Windows

Bruk **PowerShell**, som er standardterminalen i VS Code. `npm test` (Vitest) feiler med «Cannot read properties of undefined (reading 'config')» når arbeidsmappa har liten stasjonsbokstav (`c:\…`). Feilen ligger i Vitest/Vite. PowerShell skriver stasjonsbokstaven om til `C:` og er ikke rammet. Testede rundganger i andre terminaler:

- **cmd:** gå til mappa med stor bokstav, `cd /d C:\…\frontend`.
- **Git Bash:** `cd /c/…/frontend` kan feile, avhengig av hvordan terminalen startes. Bruk stor bokstav i stien, `cd /C/…/frontend`.

### Installasjon

Fra rotmappa i repoet:

```
cd backend
uv sync --frozen
cd ../frontend
npm ci
npx playwright install chromium
```

`uv sync --frozen` og `npm ci` installerer de låste versjonene fra `backend/uv.lock` og `frontend/package-lock.json`. Den siste kommandoen laster ned nettleseren Playwright-testene bruker.

### Start

Start backend og frontend i hver sin terminal.

Backend, fra `backend/`:

```
uv run uvicorn prognos.main:app --port 8000
```

Frontend, fra `frontend/`:

```
npm run dev
```

Åpne <http://127.0.0.1:3000>. Frontend lytter bare på 127.0.0.1, som backend, så andre maskiner på nettverket når den ikke. Databasefila `backend/data/prognos.db` opprettes automatisk ved første oppstart. Det syntetiske datasettet `testdata/syntetisk.csv` lastes inn automatisk når databasen er tom, så appen har data å vise med en gang. Helsesjekken svarer `{"status":"ok"}` på <http://127.0.0.1:3000/api/health> (gjennom frontend) og på <http://127.0.0.1:8000/api/health> (direkte).

### Tester

Backend-tester, fra `backend/`:

```
uv run pytest
```

Kjør kommandoen fra `backend/`, ikke fra rotmappa. Der finnes ingen `pyproject.toml`, så `uv run pytest` stopper med «Failed to spawn: pytest» og «program not found». Er backend-miljøet aktivert, starter pytest, men uten innstillingene i `backend/pyproject.toml`, og mange av testene feiler.

Den trege testen for svartid (NFR-7) kjøres ikke av `uv run pytest`. Den lager 200 produkter × 36 måneder i en midlertidig mappe og laster fila opp to ganger gjennom API-et. Første opplasting er oppvarming. Andre opplasting skal være ferdig innen 60 s. Kjør den fra `backend/`, med `-s` for å se tidene:

```
uv run pytest --treg -m treg -s
```

Maskin: AMD Ryzen 5 8400F (6 kjerner, 12 tråder), 16 GB minne, Windows 11 Home 10.0.26300.

Målt 2026-12-08 på maskinen over: 33 s for hver av opplastingene, både den kalde og den varme. Hele testen tok 66 s med generatoren.

Frontend-tester (Vitest), fra `frontend/`. Backend trenger ikke kjøre fra før: kontrakttesten starter selv en backend på port 8001 mot en midlertidig database og stopper den etterpå. Den krever derfor `uv`. En backend som kjører på 8000, er ikke i veien.

```
npm test
```

Ende-til-ende-tester (Playwright), fra `frontend/`. Stopp backend og frontend først, siden testene starter begge selv på port 8000 og 3000, mot en midlertidig database:

```
npx playwright test
```

## Slik ble KI brukt og kvalitetssikret

KI (Claude Code, med BMAD-skillene i `.claude/skills/`) skrev det meste av koden og testene. Mathias styrte med beslutninger, leste diffene og kjørte manuelle kontroller. Hver story gikk gjennom spec, implementering og en uavhengig gjennomgang med egne subagenter før den ble satt til `done`.

**Dokumentasjon**

- [KI-loggen](docs/ki-logg.md): én innførsel per ferdig story og etter hver retro.
- [Beslutningsloggen](docs/research/research-plan.md): valg og begrunnelser. Den gjelder først ved konflikt.
- Retroene: [epic 1](_bmad-output/implementation-artifacts/epic-1-retro-2026-11-18.md), [epic 2](_bmad-output/implementation-artifacts/epic-2-retro-2026-12-02.md), [epic 3](_bmad-output/implementation-artifacts/epic-3-retro-2026-12-05.md), [epic 4](_bmad-output/implementation-artifacts/epic-4-retro-2026-12-05.md), [epic 5](_bmad-output/implementation-artifacts/epic-5-retro-2026-12-08.md).
- Planleggingen: [PRD](_bmad-output/planning-artifacts/prds/prd-G96-ellingsen-2026-11-14/prd.md), [arkitekturspinen](_bmad-output/planning-artifacts/architecture/architecture-G96-ellingsen-2026-11-17/ARCHITECTURE-SPINE.md), [DESIGN.md](_bmad-output/planning-artifacts/ux-designs/ux-G96-ellingsen-2026-11-14/DESIGN.md), [EXPERIENCE.md](_bmad-output/planning-artifacts/ux-designs/ux-G96-ellingsen-2026-11-14/EXPERIENCE.md) og [epics.md](_bmad-output/planning-artifacts/epics.md).
- Testene: [backend/tests/](backend/tests/) (pytest) og [frontend/e2e/](frontend/e2e/) (Playwright). Vitest-testene ligger ved siden av koden i [frontend/](frontend/).

**Kvalitetssikring.** En test teller først når den er sett feile (R2 i retro 1). Testdata genereres med fast seed, og fasiten regnes for hånd, uavhengig av koden. Data, seed og intervallnivå justeres aldri for å få en test grønn.

### Sporbarhet: krav til test

Kravene F1–F14 står i PRD-en. Hver rad viser til en test som finnes og kjører grønt (`fil::testnavn`, fra `backend/tests/` eller `frontend/e2e/`).

| Krav | Test |
|------|------|
| F1 Prognose for 6 måneder med P10/P50/P90 | `domene/test_modeller.py::test_f1_ett_produkt_24_maaneder` |
| F2 P10 ≤ P50 ≤ P90, ingen negative verdier | `domene/test_modeller.py::test_naer_null_gir_ikke_negative_verdier` og `test_f1_ett_produkt_24_maaneder` |
| F3 Én serie per produkt, alle `produkt_id` med | `api/test_prognose_api.py::test_syntetisk_alle_produkter_og_ingen` |
| F4 Ugyldig CSV avvises med feilmelding | `domene/test_validering.py::test_ac_fil_med_flere_feil_gir_hele_feillista` |
| F5 Historikknivå: sesongnaiv og ingen prognose | `domene/test_nivaa.py::test_grensene` og `domene/test_modeller.py::test_modellvalg_paa_grensene` |
| F6 Scenarioer = P10, P50, P90 i rekkefølge | `domene/test_scenario.py::test_scenariomaaned_er_identisk_med_p_verdiene` |
| F7 ETS har lavere WAPE enn baseline | `api/test_backtest_api.py::test_f7_total_wape_ets_er_lavere_enn_sesongnaiv` |
| F8 Intervalldekning mellom 65 % og 95 % | `api/test_backtest_api.py::test_f8_total_dekning_ets_er_mellom_065_og_095` |
| F9 Samme seed gir samme datasett | `testdata/test_generator.py::test_samme_seed_gir_byte_identiske_filer` |
| F10 Dashbordet viser alt uten feil | `arbeidsflyt.spec.ts::UJ-1: opplasting av en egen fil gir rapport, liste, graf og scenariotabell uten konsollfeil (F10)` |
| F11 Lagret resultat er likt etter omstart | `api/test_prognose_api.py::test_f11_prognose_og_scenariototal_er_like_etter_omstart` |
| F12 Start uten Docker eller nøkler, helsesjekk OK | `api/test_oppstart.py::test_foerste_oppstart_oppretter_mappe_fil_og_versjon` og `helse.spec.ts::helsesjekken svarer ok gjennom proxyen`. Manuell kontroll: UJ-1 med nettverket koblet fra og egen CSV (NFR-1), ført i sesjonsloggen med dato og maskin |
| F13 Semikolon gir samme resultat som komma | `api/test_prognose_api.py::test_f13_komma_og_semikolon_gir_samme_prognose` |
| F14 Manglende måned fylles med 0 og gir advarsel | `domene/test_utfylling.py::test_ett_hull_gir_en_utfylt_maaned_og_en_advarsel` |
