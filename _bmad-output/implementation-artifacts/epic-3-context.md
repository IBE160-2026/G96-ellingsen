# Epic 3 Context: CSV-import, validering og lagring

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Kari skal kunne laste opp en CSV gjennom API-et og få en fullstendig valideringsrapport. Rapporten viser enten alle feilene med radnummer, eller en godkjenning med utfylte måneder, historikknivå og flagget *kort historikk*. Et godkjent datasett lagres i SQLite og kan hentes uendret etter omstart. Det syntetiske datasettet lastes inn automatisk når databasen er tom. Epicen lager den eneste innlastingsveien og alle de seks endepunktene. Epic 4 og 5 fyller senere inn prognose- og backtest-feltene i den samme pipelinen og det samme API-et, uten å lage en ny vei inn. Status nå: 3.1–3.4 er `done`, og 3.5–3.7 gjenstår.

## Stories

- Story 3.1: CSV-leser med gjenkjenning av skilletegn
- Story 3.2: Validering av rader med fullstendig feilliste
- Story 3.3: Utfylling, historikknivå og godkjent rapport
- Story 3.4: Opplasting gjennom API-et med lagring i én transaksjon
- Story 3.5: Én opplasting om gangen og serverfrist
- Story 3.6: Lese-endepunkter og gjenåpning etter omstart
- Story 3.7: Syntetisk datasett ved første oppstart

## Requirements & Constraints

- **Format:** kolonnene `produkt_id`, `maaned` (`ÅÅÅÅ-MM`) og `antall` (heltall ≥ 0). Ekstra kolonner ignoreres. Fila leses som UTF-8 med eller uten BOM. Skilletegnet (komma eller semikolon) gjenkjennes fra overskriften. Samme innhold med komma og med semikolon gir identisk salgshistorikk (F13). `12,5` i en semikolonfil gir heltallsfeilen.
- **Validering:** én feil avviser hele fila. Da lagres ingenting, og **alle** feilene listes med radnummer. Radnummeret er linjenummeret, og overskriften er linje 1. Duplikater nevner begge radnumrene. `"001"` og `"1"` er ulike produkter.
  - Mangler en påkrevd kolonne, sjekkes radene likevel: `mangler_kolonne` først, så radfeil for kolonnene som finnes. Kolonnen som mangler, gir ingen radfeil, og duplikatsjekken hoppes over uten `produkt_id` eller `maaned`. `tegnkoding` og `skilletegn` stopper fortsatt lesingen.
  - I tillegg til regexene: `antall` har høyst 9 tegn («Rad {r}: antall kan ha høyst 9 sifre», kode `antall_ugyldig`), og året i `maaned` er 1900 eller senere («Rad {r}: året i maaned må være 1900 eller senere», kode `maaned_format`). Sjekkes bare når regexen er oppfylt.
- **Filstørrelse (3.5):** `MAKS_FILSTOERRELSE = 10 * 1024 * 1024` i `konstanter.py`. En større fil avvises før pipelinen med `{rapport}` og norsk melding, og ingenting lagres. Backend leser høyst grensen + 1 byte. Kode, statuskode og ordrett melding fastsettes i speccen for 3.5. `experimental.proxyClientMaxBodySize` i `next.config.ts` settes over grensen pluss multipart-overhead, fordi Next-proxyen ellers avkorter kroppen ved nøyaktig 10 485 760 byte og gir `ugyldig_forespoersel`.
- **Utfylling (F14):** manglende måneder fra produktets første måned til og med siste måned i datasettet fylles med 0 og merkes `utfylt`. Hvert produkt med utfylte måneder gir én advarsel.
- **Historikknivå (F5):** lengden telles etter utfylling med begge endepunktene. Under 12 måneder gir `ingen`, 12–23 gir `sesongnaiv` og 24 eller mer gir `ets`. `ingen` og `sesongnaiv` flagges med *kort historikk*. Rapporten viser antall produkter per nivå. Grensetestene er 11/12, 17/18, 23/24 og 29/30.
- **Lagring (FR-6, F11, NFR-3):** API-svarene er like før og etter omstart. Gjenåpning kjører ikke pipelinen. Samme fil lastet opp to ganger gir to datasett, og ingenting overskrives.
- **Alt eller ingenting (FR-7):** validering og lagring skjer i én forespørsel. En avvist fil, en feilet kjøring og et tidsavbrudd lagrer ingenting.
- **Seed (FR-25):** første oppstart med tom database gir ett datasett. Oppstart med data legger ikke til noe. Feilet seeding stopper backend med en norsk melding.
- **Rang uten WAPE (FR-19, første del):** flaggede produkter først, deretter uflaggede. Innenfor hver gruppe sorteres de på `produkt_id` stigende med Pythons `str`-sammenligning. `liste_wape` er `null`, `flagg_ets_taper` er usant og `dommer` er `null`. `sammendrag` har `m = n = 0` og alle `total_*` = `null`.
- **Norsk (NFR-4):** alle meldinger i rapporten og alle `{detail}` er på norsk og skrives ordrett som i EXPERIENCE.md og AD-15. Backend eier meldingene, også 409-teksten.
- **Tegnsettregel for Epic 3** (retro Epic 2, tiltak 1), gjelder særlig 3.1, 3.2, 3.4, 3.5 og 3.7:
  - (a) Meldinger med æ, ø og å testes ordrett mot tekst som er skrevet i testen, ikke mot en konstant som er importert fra koden.
  - (b) Stoppmeldinger og andre prosessmeldinger testes i samme prosess. Trengs en underprosess, brukes `-X utf8` og `encoding="utf-8"`. Unntaket er testen i 3.7, som bevisst kjører uten `-X utf8` for å bevise `reconfigure`.
  - (c) `tegnkoding`-testen bruker cp1252-bytes som er ugyldige i UTF-8 (for eksempel `Kjøttboller` med `0xF8`). En test med bare ASCII kan aldri bli rød. BOM-testen bruker æ, ø eller å.
  - (d) All fil-I/O har eksplisitt `encoding=` eller bruker bytes.
- **UTF-8 i stderr** (beslutningsloggen 2026-12-02): `python -m prognos` og `testdata/generator.py` kaller `sys.stderr.reconfigure(encoding="utf-8")` ved oppstart. Testene leser fortsatt stderr som UTF-8. Dette løser det utsatte punktet om generatoren i `deferred-work.md`.
- **Prosjektregler:**
  - R1: ingen konfig, avhengighet eller flagg uten bestilling.
  - R2: hver akseptkriterietest skal ha vært sett rød.
  - R3: kommandoene verifiseres i PowerShell med `Remove-Item Env:PYTHONIOENCODING` først.
  - Ingen miljøvariabler. De genererte testdatafilene endres aldri for hånd.

## Technical Decisions

- **Kjerne og skall:**
  - `domene/` er ren og deterministisk. Den importerer aldri `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`, og en importtest håndhever det. Produktene behandles sortert på `produkt_id`.
  - Domenefeil ligger i `domene/feil.py`. `domene/pipeline.py` returnerer enten en `Valideringsrapport` med status `avvist`, eller et `Kjoreresultat` med status `godkjent`.
- **CSV-leseren:**
  - `csv.reader` på tekst dekodet som `utf-8-sig`, aldri `pandas.read_csv`. Radnummeret er `reader.line_num`.
  - Tomme linjer hoppes over, men telles. Verdiene er `str` og `strip()`-es. Overskriftene skiller mellom store og små bokstaver.
  - Skilletegnet er det som gir flest påkrevde kolonner. Uavgjort eller null treff gir `skilletegn`. Færre enn tre påkrevde kolonner gir én `mangler_kolonne` per kolonne som mangler.
  - Regex: `antall` `^[0-9]+$` og `maaned` `^\d{4}-(0[1-9]|1[0-2])$`.
- **Rekkefølgen på feilene:**
  - Først feil i fila som helhet: `tegnkoding`, `skilletegn`, `mangler_kolonne`, `ingen_datarader`.
  - Deretter radfeil etter radnummer, og innenfor en rad etter kolonnerekkefølgen: `tom_celle`, `antall_felt`, `maaned_format`, `antall_ugyldig`, `duplikat`.
  - Hver ekstra duplikatrad gir én feil som viser til den første raden.
- **`Valideringsrapport` (Pydantic):**
  - Feltene er `status`, `feil[{kode, melding, rader[]}]`, `advarsler[{produkt_id, maaneder[], melding}]`, `antall_produkter`, `per_nivaa{ingen, sesongnaiv, ets}` og `antall_kort_historikk`.
  - Kjernen bygger `godkjent` og `avvist`. Skallet bygger bare `feilet`, med én av kodene `kjoring`, `tidsavbrudd`, `opptatt`, `ugyldig_forespoersel` eller `uventet`.
  - Rapporten lagres som JSON og returneres uendret. Advarslene sorteres på `produkt_id`, og månedene i dem stigende.
- **Grensene i `domene/nivaa.py`:** dette er den eneste kilden for grensene 12, 18, 24 og 30. Den setter `historikknivaa`, `prognosemodell` og `backtest_nivaa`:
  - under 12: `ingen` / `null` / `ingen`
  - 12–17: `sesongnaiv` / `sesongnaiv` / `ingen`
  - 18–23: `sesongnaiv` / `sesongnaiv` / `sesongnaiv`
  - 24–29: `ets` / `ets` / `sesongnaiv`
  - 30 og mer: `ets` / `ets` / `begge`
- **Én innlastingsvei:**
  - `db/innlasting.py::last_inn_datasett(innhold, filnavn)` er den eneste veien inn, både for opplasting og seed.
  - Pipelinen kjøres med `run_in_threadpool`. Deretter skrives alt i **én** `AsyncSession`-transaksjon.
  - Serverfristen er `SERVERFRIST_S = 110` og kan sendes inn som parameter, slik at testene kan bruke en lav frist. Når fristen går ut, forkastes resultatet, og svaret er `tidsavbrudd`.
  - NaN, inf og uventede unntak gir `feilet`, og unntaket logges med stakk til stdout.
- **Samtidighet:**
  - En prosessvid `asyncio.Lock` tas før pipelinen. Er låsen tatt, er svaret straks `409` med `opptatt`.
  - Låsen holdes til pipelinetråden er ferdig, også etter tidsavbrudd.
  - Seed tar den samme låsen. Lesing og `/api/health` tar den aldri.
- **Skjema:**
  - `datasett` har `id`, `filnavn`, `opplastet` (naiv UTC, serialisert med `Z`), `skilletegn`, `siste_maaned`, `rapport` (JSON) og `sammendrag` (JSON).
  - `salg` har `antall` og `utfylt`.
  - `produkt` har `historikklengde`, `historikknivaa`, `prognosemodell`, `backtest_nivaa`, `dommer`, `flagg_kort_historikk`, `flagg_ets_taper`, `liste_wape` og `rang`.
  - Primærnøklene er sammensatte og starter med (`datasett_id`, `produkt_id`).
  - Skjemaendringer øker `SKJEMAVERSJON`. Versjonsvakten kjører før `create_all` og stopper backend ved gammelt skjema med en fast norsk melding. Ingen Alembic.
- **API (Pydantic i `api/skjema.py` er kontrakten):**
  - `POST /api/datasets` (multipart, feltet `fil`) svarer `201 {datasett_id, rapport}`, `422 {rapport}` (avvist), `500 {rapport}` (`kjoring`, `uventet`, `tidsavbrudd`) eller `409 {rapport}` (`opptatt`, meldingen «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.»).
  - En forespørsel som ikke kan tolkes (manglende `fil`, ikke multipart, `HTTPException` under 500), gir **400** `{rapport}` med `ugyldig_forespoersel` og «Forespørselen må inneholde en CSV-fil i feltet «fil».». Dette avviker bevisst fra tabellen i arkitekturen. Andre ruter gir 422 `{detail}` på norsk.
  - `GET /api/datasets` gir en liste sortert nyeste først på `opplastet` og deretter `id`.
  - `GET /api/datasets/{id}` gir `{id, filnavn, opplastet, skilletegn, siste_maaned, rapport, sammendrag}`.
  - `GET …/products` gir produktene sortert på `rang`.
  - `GET …/products/{produkt_id:path}` støtter URL-koding av `/` og mellomrom. Her er `prognose[]`, `scenariototal: null` og `backtest: {sesongnaiv: null, ets: null}` foreløpig tomme.
  - GET-feil gir 404 `{detail}` på norsk.
  - Månedslister er sortert stigende. API-et serialiserer lagrede verdier uendret og regner ingenting.
- **Oppstart:** `oppstart.py` kjører versjonsvakten, `create_all` og `seed_if_empty` i den rekkefølgen. `seed_if_empty` leser `testdata/syntetisk.csv` og laster den inn med filnavnet `syntetisk.csv`. Stien til seedfila kan sendes inn i testene.
- **Tester:**
  - Kjernen testes med pytest uten DB.
  - Skallet testes etter AD-14: `lag_app(db_sti)` mot en midlertidig fil, `lifespan_context` og `httpx.ASGITransport`. F11 testes ved å lage appen på nytt mot samme fil.
  - Nye tester legges i egne filer, ikke i `test_generator.py`.
- **Konvensjoner:** norsk snake_case uten alias, og æ, ø og å skrives `ae`, `oe` og `aa`. Stier, frister og grenser er konstanter i `konstanter.py`.

## Cross-Story Dependencies

- **3.1 → 3.2 → 3.3:** leseren gir rader med radnummer til valideringen. Valideringen gir godkjente rader til utfyllingen, nivåene og rangen. 3.3 lager den første versjonen av `pipeline.py`.
- **3.3 → 3.4:** innlastingen kjører pipelinen. 3.4 øker `SKJEMAVERSJON` fra Epic 1, så en databasefil fra Story 1.1 må stoppe.
- **3.4 → 3.5:** låsen og fristen legges rundt `last_inn_datasett`.
- **3.4 → 3.6:** lese-endepunktene leser det 3.4 har lagret.
- **3.5 → 3.7:** seedingen bruker den samme låsen og den samme innlastingsveien.
- **Epic 2 → 3.3 og 3.7:** `syntetisk.csv` brukes som fasit for `per_nivaa` og som seed. Testene endrer den aldri.
- **Epic 1 → 3.7:** Playwright-testene fra Story 1.2 skal fortsatt starte, nå med seed.
- **Epic 4 og 5:** utvider `pipeline.py`, tabellene (`prognose`, `backtest_*`), `sammendrag`, `rang` og produktdetaljen innenfor de samme endepunktene. Det skal ikke lages noen ny innlastingsvei, og FR-7 og FR-19 gjøres ferdige der.
- **Epic 6:** frontend gjenbruker meldingene i rapporten uendret og velger visning bare ut fra lagrede felt.
