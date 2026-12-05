# Epic 4 Context: Prognose med prediksjonsintervall og scenarioer

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Hvert produkt med nok historikk skal få en prognose for de neste 6 månedene med P10, P50 og P90. Verdiene er hele tall og aldri negative, og modellen velges etter historikknivået. Kari får i tillegg scenarioene Pessimistisk, Forventet og Optimistisk med scenariototal for horisonten. Alt regnes i den rene kjernen, lagres i samme transaksjon som resten av datasettet og serveres uendret av API-et. Prognosen kjøres i samme forespørsel som valideringen, gjennom innlastingsveien fra Epic 3. Kari slipper dermed å lage prognosen i regneark, og tallene er de samme etter en omstart.

## Stories

- Story 4.1: Prognose per produkt med nullgrense og heltallsavrunding
- Story 4.2: Scenarioer, scenariototaler og kontroll mot fasiten
- Story 4.3: Prognose og scenarioer i opplastingen og i API-et

## Requirements & Constraints

- **Modell etter historikknivå:** `ets` (24 måneder eller mer) får ETS-prognose. `sesongnaiv` (12–23) får bare sesongnaiv prognose. `ingen` (under 12) får ingen prognose, men produktet skal fortsatt finnes i resultatet. Bare prognosen fra `prognosemodell` lagres og vises.
- **Horisont:** de 6 månedene etter siste måned i datasettet. Den er lik for alle produktene og skrives som `ÅÅÅÅ-MM`. Alle `produkt_id` fra input skal finnes i output.
- **Intervall:** 80 % prediksjonsintervall. P10 og P90 er grensene, og intervallnivået endres aldri (SM-C2).
- **Nullgrense og avrunding:** P-verdiene settes først til minst 0 og rundes så halvt opp til heltall. Etter det gjelder P10 ≤ P50 ≤ P90 i hver måned.
- **Scenarioer:** Pessimistisk = P10, Forventet = P50 og Optimistisk = P90 i hver måned. Scenariototalen er summen av de 6 avrundede månedsverdiene per scenario. `ingen`-produkter har ingen scenarioer, og alle tre totalene er `null`. Merknaden om totalene vises først i Epic 6.
- **Etterprøvbarhet:** et lite håndskrevet prognoseeksempel i heltall, med håndregnede scenariototaler, ligger sammen med testene og sendes direkte til scenariomodulen. AutoETS håndregnes ikke.
- **Kontroll mot fasiten:** for det støyfrie produktet i `testdata/uten_stoy.csv` skal avrundet ETS-P50 ligge innenfor 5 % av `fasit.json` i hver av de 6 horisontmånedene. Feiler testen, føres det som et funn i `issues.md`. Data, seed, fasit og generator justeres aldri for å få testen grønn (SM-C1).
- **Alt eller ingenting:** en kjøringsfeil i prognosen gir `500 {rapport}` med `feilet` og koden `kjoring`, og ingen rader lagres i noen tabell. Det gjelder også når selve statsforecast-kallet kaster et unntak, ikke bare når resultatet har NaN eller inf: koden er da `kjoring` og ikke `uventet`, og hele stakken logges. Testen bruker en spion på `StatsForecast.forecast` som kaster, og skal være sett rød først.
- **Determinisme og varighet:** to kjøringer på samme input gir identiske prognoser. Komma og semikolon gir identisk prognose og scenariototal (F13). Svarene er identiske etter at appen er laget på nytt mot samme databasefil (F11).

## Technical Decisions

- **Ren kjerne (AD-1):** bare `domene/` kaller statsforecast og regner scenariototaler. `domene/` importerer aldri `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`, og importtesten håndhever det. Produktene behandles sortert på `produkt_id`. statsforecast kjøres med `n_jobs=1` og uten `fallback_model`.
- **statsforecast-kall (AD-6), i `domene/modeller.py`:** ett `forecast(h=6)`-kall per modell, over alle produktene med den `prognosemodell`. `ds` er `pd.Timestamp` for den første i måneden, og `freq="MS"`. Modellene er `AutoETS(season_length=12)` og `SeasonalNaive(season_length=12)` med `level=[80]`. P10 er kolonnen `-lo-80` og P90 er `-hi-80`. Grensene 12/18/24/30 finnes bare i `domene/nivaa.py`, så modellvalget leser `prognosemodell` derfra.
- **Fast rekkefølge etter modellkallet (AD-1, AD-5):** (1) alle verdier sjekkes for NaN og inf, og en ikke-endelig verdi gir en kjøringsfeil fra `domene/feil.py`. (2) `rund_ikke_negativ` kalles på P10, P50 og P90. (3) P10 ≤ P50 ≤ P90 sjekkes, og brudd gir en kjøringsfeil. Etter dette brukes bare heltall.
- **Én avrundingsfunksjon (AD-5):** `domene/avrunding.py::rund_ikke_negativ(x) = np.floor(np.maximum(x, 0) + 0.5)` som `int64` for endelige verdier. Får den NaN eller inf, kaster den selv `KjoringFeil` i stedet for å gi et meningsløst heltall. Endelighetssjekken etter modellkallet står likevel først. Det er den eneste funksjonen som runder P-verdier, og backtesten i Epic 5 bruker den også.
- **Scenarioer i kjernen (AD-3):** `domene/scenario.py` regner scenariototalene fra de avrundede heltallene.
- **Pipeline:** `domene/pipeline.py` kjører prognose og scenarioer etter klassifiseringen, og `Kjoreresultat` får dem med.
- **Lagring (AD-2, AD-3):** `db/innlasting.py::last_inn_datasett` er eneste vei inn, både for opplasting og seed. Den skriver prognose og scenariofelt i samme transaksjon som resten. Tabellen `prognose` har nøkkelen (`datasett_id`, `produkt_id`, `maaned`) og heltallene `p10`, `p50` og `p90`. `produkt` får `scenario_p10`, `scenario_p50` og `scenario_p90`, som er `NULL` uten prognose.
- **Skjema (AD-13):** `SKJEMAVERSJON` økes. En databasefil med forrige versjon stopper backend med den faste norske meldingen. Ingen Alembic.
- **API (AD-9):** `POST /api/datasets` gir `500 {rapport}` når status er `feilet` (`kjoring`, `tidsavbrudd`, `uventet`). `GET /api/datasets/{id}/products/{produkt_id:path}` får `prognose[{maaned, p10, p50, p90}]` med 6 måneder sortert stigende, og `scenariototal{p10, p50, p90}`. For `ingen` er `prognose` en tom liste og `scenariototal` `null`. `prognosemodell` er `ets`, `sesongnaiv` eller `null`. API-et serialiserer lagrede verdier uendret, og verken SQL eller frontend regner summer.
- **Konvensjoner:** norsk snake_case uten alias, med `ae`/`oe`/`aa` for æ/ø/å. Modell-id-ene er `ets` og `sesongnaiv`. P-verdier og summer er heltall i JSON, og `null` betyr udefinert, aldri 0. Kjøretiden per pipelinesteg logges på INFO til stdout. Ingen kode leser miljøvariabler. Konstanter ligger i `prognos/konstanter.py`.
- **Tester:** kjernen testes med pytest uten DB. NFR-5-fasiten ligger i `backend/tests/fasit/`. Skalltestene følger AD-14: `lag_app(db_sti)` med midlertidig fil og `ASGITransport`, og F11 testes ved å lage appen på nytt mot samme fil. Testene kjøres fra `backend/` med `uv run pytest`. En akseptkriterietest teller først når den er sett rød (R2), og fasittester sammenligner med uavhengige konstanter.

## Cross-Story Dependencies

- **Epic 3 (ferdig):** bygger på `nivaa.py` (`historikknivaa`, `prognosemodell`), utfyllingen, `siste_maaned`, `last_inn_datasett`, låsen og serverfristen, rapportkoden `kjoring` og lese-endepunktene. Epic 4 utvider disse og lager ingen ny innlastingsvei.
- **Epic 2 (ferdig):** `syntetisk.csv`, `uten_stoy.csv` og `fasit.json` brukes som de er. Filene endres bare ved å kjøre generatoren på nytt.
- **Innad i epicen:** 4.1 (prognose og avrunding) er ferdig. 4.2 (scenarioer) bruker den avrundede prognosen. 4.3 kobler begge inn i pipelinen, skjemaet og API-et, og bygger også oversettelsen av unntak fra statsforecast-kallet til `kjoring`, som ble utsatt fra 4.1.
- **Epic 5:** gjenbruker `rund_ikke_negativ`, modelloppsettet i `modeller.py` og `nivaa.py`, og fullfører FR-7 med backtesten i samme forespørsel. Den øker `SKJEMAVERSJON` igjen.
- **Epic 6:** grafen og scenariotabellen leser `prognose`, `scenariototal` og `prognosemodell` fra produktdetaljen og viser merknaden om scenariototalene. Feltnavnene her blir zod-kontrakten der.
