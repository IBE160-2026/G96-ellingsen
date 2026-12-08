# Epic 5 Context: Backtest mot sesongnaiv baseline

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Kari skal kunne se om ETS treffer bedre enn «samme måned i fjor». Modellene etterprøves rullerende på de siste 6 månedene. Resultatet er WAPE og intervalldekning per produkt og totalt, en dommer per produkt, flagget *ETS taper*, full rangering av produktlisten med WAPE og et WAPE-sammendrag. Alt regnes én gang i kjernen, lagres i samme transaksjon som resten av datasettet og serveres uendret av API-et, slik at Kari kan regne tallene etter. Etter epicen kjøres hele løpet (validering, prognose og backtest) i én forespørsel innen 60 s for 200 produkter × 36 måneder, og FR-7 er ferdig. Prinsippet *baseline først* gjelder: ETS får aldri en WAPE uten at baseline har en ved siden av. Story 5.1–5.4 er ferdige. Det som gjenstår, er svartiden (5.5) og å få ned tiden for hele testpakken etter at backtesten kom inn i hver opplasting.

## Stories

- Story 5.1: Rullerende backtest i kjernen
- Story 5.2: WAPE, intervalldekning og totaler
- Story 5.3: Dommer, flagget *ETS taper* og rangering med WAPE
- Story 5.4: Backtest i opplastingen og i API-et
- Story 5.5: Svartid for et datasett på Karis størrelse

## Requirements & Constraints

- **Backtest:** rullerende, 6 opprinnelser, horisont 1 måned, steg 1. De 6 `maaned`-verdiene er de 6 siste månedene i datasettet, like for alle produktene. Modellen bruker bare historikk til og med opprinnelsen.
- **Grenser etter historikklengde:** under 18 måneder gir ingen backtest, 18–29 bare baseline-backtest, 30 eller mer gir både baseline og ETS. Et produkt med 24–29 måneder får ETS-prognose, men bare baseline-backtest.
- **WAPE per produkt og modell:** sum_avvik / sum_faktisk over de 6 punktene, `null` når sum_faktisk = 0 (vises som «–»). **Dekning:** antall_treff / antall_punkt (alltid 6). Metrikker finnes bare for modeller som er backtestet.
- **Totaler over én mengde *S*:** produktene med backtest for begge modellene og sum_faktisk > 0. Total WAPE = Σ sum_avvik / Σ sum_faktisk, total dekning = Σ antall_treff / Σ antall_punkt over *S*, ikke snittet per produkt. `m` = |S|, `n` = antall i *S* der ETS slår baseline. |S| = 0 gir `m = n = 0` og alle totaler `null`.
- **ETS taper:** produktet flagges, begge WAPE-tallene vises, og ETS beholdes som prognosemodell. Like tall gir ikke flagget, og WAPE «–» gir det aldri.
- **Sortering (FR-19):** flaggede produkter (kort historikk eller ETS taper) først etter WAPE synkende med `null` sist, så uflaggede uten WAPE, så resten etter WAPE synkende. Like verdier etter `produkt_id` stigende.
- **Kvalitetsmål på det syntetiske datasettet:** F7 = total ETS-WAPE lavere enn sesongnaiv, F8 = total ETS-dekning mellom 0,65 og 0,95. Begge er testet og grønne gjennom API-et i 5.4. Hvis en av dem senere feiler, føres det som funn i `issues.md`, og testen merkes `pytest.mark.xfail(strict=True)` med `reason` som viser til funnet. Data, seed (42) og intervallnivå (80 %) justeres aldri (SM-C1, SM-C2).
- **Etterprøvbarhet (NFR-5):** håndregnet fasit i `backend/tests/fasit/`. Gjennom API-et skal `wape` være lik `sum_avvik / sum_faktisk` fra punktene i samme svar.
- **Svartid (NFR-7):** 200 × 36 lages i testen i en midlertidig mappe med generatorens valg for stort datasett, og sjekkes ikke inn. Fila lastes opp to ganger gjennom `POST /api/datasets`. Første kjøring er oppvarming og måles og skrives ut uten grense. Andre kjøring gir `201` med rapport, prognose og backtest innen 60 s. Testen merkes som treg i pytest og kjøres med egen kommando i README. README oppgir maskinen (prosessor, minne, OS) og målt tid. Nærmer den kalde kjøringen seg `SERVERFRIST_S = 110`, føres det som funn i `issues.md` (oppvarming ved oppstart er utsatt til da).
- **Tid for testpakken:** etter 5.4 tok `uv run pytest` fra `backend/` 330 s mot 68 s før. Tester som bare leser det syntetiske datasettet etter opplasting, skal dele én opplasting gjennom en felles fikstur. Uten de trege testene skal pakken ta under 136 s på samme maskin. Tester som endrer databasen eller trenger en tom database, beholder sin egen opplasting. Ingen nye pakker eller ny konfig (R1). Tidene før og etter måles i PowerShell og føres i sesjonsloggen.
- **Alt eller ingenting og varighet:** en feil i backtesten gir `500 {rapport}` med koden `kjoring` og null nye rader. Komma og semikolon gir identisk resultat (F13). Lese-endepunktene svarer identisk etter at appen er laget på nytt mot samme fil (F11).

## Technical Decisions

- **Ren kjerne (AD-1):** backtest, metrikker og rangering ligger i `domene/` og importerer aldri `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`. Produktene behandles sortert på `produkt_id`, `n_jobs=1`, ingen `fallback_model`.
- **statsforecast-kall (AD-6):** ett `cross_validation(h=1, n_windows=6, step_size=1)` per modell over alle produktene som skal backtestes med den, `freq="MS"`, `level=[80]`. Grensene 12, 18, 24 og 30 finnes bare i `domene/nivaa.py`.
- **Etterbehandling (AD-5, med presiseringene fra 2026-12-05):** sjekk endelighet, så `rund_ikke_negativ` (kaster selv `KjoringFeil` ved NaN/inf), så P10 ≤ P50 ≤ P90. Et unntak fra modellkallet gir koden `kjoring`, ikke `uventet`, og stakken logges.
- **Dommer, flagg og rang (AD-7):** lagrede verdier. `dommer` sammenligner heltallene `sum_avvik`. WAPE sammenlignes som brøk for stabil rekkefølge. Frontend sorterer aldri.
- **Lagret, ikke regnet ved lesing (AD-3, AD-4):** tabellene `backtest_punkt` og `backtest_metrikk`, felt på `produkt` og `datasett.sammendrag` (`total_wape`, `total_dekning`, `n`, `m`). Ingen SQL-`SUM`/`AVG` eller TS-beregning.
- **Pipeline og lagring (AD-2):** `last_inn_datasett` er eneste vei inn og skriver alt i én transaksjon. Kjøretiden per pipelinesteg logges på INFO til stdout. Serverfristen er `SERVERFRIST_S = 110`, og klienten gir opp etter 120 s.
- **Trådpool og lås (AD-10):** pipelinen kjøres i `run_in_threadpool` under én prosessvid `asyncio.Lock`. En låst lås gir straks 409, og låsen holdes til tråden er ferdig, også etter tidsavbrudd. Svartidstesten må derfor kjøre de to opplastingene etter hverandre.
- **Konvensjoner:** ingen miljøvariabler, konstantene ligger i `konstanter.py`. Norsk snake_case uten alias. WAPE og dekning er urundede brøker, `null` betyr udefinert.
- **Tester (AD-14):** `lag_app(db_sti)` mot midlertidig fil og `ASGITransport`. Kjør fra `backend/` med `uv run pytest`. R3: kommandoer i README verifiseres i PowerShell med `Remove-Item Env:PYTHONIOENCODING` i samme kall. R2: en akseptkriterietest teller først når den er sett rød.

## Cross-Story Dependencies

- **Innad i epicen:** 5.1 lager punktene, 5.2 metrikkene og totalene, 5.3 dommer, `n` og rang, og 5.4 kobler alt inn i pipelinen, skjemaet og API-et. 5.5 måler hele løpet fra 5.4 og rydder testpakken som 5.4 gjorde treg.
- **Epic 2:** 5.5 bruker generatorens valg for stort datasett fra Story 2.2 (for eksempel `--produkter 200 --maaneder 36 --ut STI`).
- **Epic 6:** backtest-tabellen, WAPE-oversikten («n av m») og produktlisten leser feltene fra 5.4 uendret, og feltnavnene blir zod-kontrakten. Frontend velger backtest-tilstand bare ut fra `backtest_nivaa`. Playwright laster opp `backend/tests/data/ets_taper.csv`. Kontrollen av UJ-1 uten nett (NFR-1) kommer i Story 6.8.
