# Epic 3 Context: CSV-import, validering og lagring

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Kari skal kunne laste opp en CSV gjennom API-et og få en fullstendig valideringsrapport. Rapporten viser enten alle feilene med radnummer, eller en godkjenning med utfylte måneder, historikknivå og flagget *kort historikk*. Et godkjent datasett lagres i SQLite og kan hentes uendret etter omstart. Det syntetiske datasettet lastes inn automatisk når databasen er tom. Epicen lager den eneste innlastingsveien og alle de seks endepunktene. Epic 4 og 5 fyller senere inn prognose- og backtest-feltene i den samme pipelinen og det samme API-et, uten å lage en ny vei inn. Status nå: 3.1–3.6 er `done`, og bare 3.7 (seed ved første oppstart og UTF-8 i stderr) gjenstår.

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
  - I tillegg til regexene: `antall` har høyst 9 sifre (kode `antall_ugyldig`), og året i `maaned` er 1900 eller senere (kode `maaned_format`). Brudd gir vanlige radfeil i samme feilliste.
- **Filstørrelse:** `MAKS_FILSTOERRELSE = 10 * 1024 * 1024` i `konstanter.py`. Backend leser høyst grensen + 1 byte. En større fil gir **413** `{rapport}` med status `avvist`, koden `fil_for_stor`, tom `rader` og tellerne 0, og meldingen «Fila er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen.». Rapporten bygges i skallet før låsen og pipelinen, og ingenting lagres. Grensen gjelder bare det ruten leser inn i minnet. Starlette spooler likevel hele multipart-kroppen til en midlertidig fil (på disk over 1 MB). Det er godtatt, og det skal ikke lages middleware for å stoppe kroppen tidligere.
- **Utfylling (F14):** manglende måneder fra produktets første måned til og med siste måned i datasettet fylles med 0 og merkes `utfylt`. Hvert produkt med utfylte måneder gir én advarsel.
- **Historikknivå (F5):** lengden telles etter utfylling med begge endepunktene. Under 12 måneder gir `ingen`, 12–23 gir `sesongnaiv` og 24 eller mer gir `ets`. `ingen` og `sesongnaiv` flagges med *kort historikk*. Rapporten viser antall produkter per nivå. Grensetestene er 11/12, 17/18, 23/24 og 29/30.
- **Lagring (FR-6, F11, NFR-3):** API-svarene er like før og etter omstart. Gjenåpning kjører ikke pipelinen. Samme fil lastet opp to ganger gir to datasett, og ingenting overskrives.
- **Alt eller ingenting (FR-7):** validering og lagring skjer i én forespørsel. En avvist fil, en for stor fil, en feilet kjøring og et tidsavbrudd lagrer ingenting.
- **Seed (FR-25):** første oppstart med tom database gir ett datasett. Oppstart med data legger ikke til noe. Feilet seeding stopper backend med en norsk melding. README nevner automatisk innlasting.
- **Rang uten WAPE (FR-19, første del):** flaggede produkter først, deretter uflaggede. Innenfor hver gruppe sorteres de på `produkt_id` stigende med Pythons `str`-sammenligning. `liste_wape` er `null`, `flagg_ets_taper` er usant og `dommer` er `null`. `sammendrag` har `m = n = 0` og alle `total_*` = `null`.
- **Norsk (NFR-4):** alle meldinger i rapporten og alle `{detail}` er på norsk og skrives ordrett. Backend eier meldingene, og frontend viser dem uendret.
- **Tegnsettregel for Epic 3** (retro Epic 2):
  - (a) Meldinger med æ, ø og å testes ordrett mot tekst som er skrevet i testen, ikke mot en konstant som er importert fra koden.
  - (b) Prosessmeldinger testes i samme prosess. Trengs en underprosess, brukes `-X utf8` og `encoding="utf-8"`. Unntaket er stderr-testen i 3.7, som bevisst kjører uten `-X utf8`.
  - (c) `tegnkoding`-testen bruker cp1252-bytes som er ugyldige i UTF-8. BOM-testen bruker æ, ø eller å.
  - (d) All fil-I/O har eksplisitt `encoding=` eller bruker bytes.
- **UTF-8 i stderr (3.7):** `python -m prognos` og `testdata/generator.py` kaller `sys.stderr.reconfigure(encoding="utf-8")` ved oppstart, fordi Windows ellers skriver cp1252 til fil eller pipe. Testen kjører som underprosess uten `-X utf8` og skal ha vært rød uten `reconfigure`.
- **Prosjektregler:** R1 (ingen konfig, avhengighet eller flagg uten bestilling), R2 (hver akseptkriterietest skal ha vært sett rød), R3 (kommandoer verifiseres i PowerShell med `Remove-Item Env:PYTHONIOENCODING` først). Ingen miljøvariabler. Genererte testdatafiler endres aldri for hånd.

## Technical Decisions

- **Kjerne og skall:**
  - `domene/` er ren og deterministisk. Den importerer aldri `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db`, og en importtest håndhever det. Produktene behandles sortert på `produkt_id`.
  - `domene/pipeline.py` returnerer enten en `Valideringsrapport` med status `avvist`, eller et `Kjoreresultat` med status `godkjent`.
- **CSV-leseren:** `csv.reader` på tekst dekodet som `utf-8-sig`, aldri `pandas.read_csv`. Radnummeret er `reader.line_num`. Tomme linjer hoppes over, men telles. Skilletegnet er det som gir flest påkrevde kolonner. Uavgjort eller null treff gir `skilletegn`.
- **Rekkefølgen på feilene:** først feil i fila som helhet (`tegnkoding`, `skilletegn`, `mangler_kolonne`, `ingen_datarader`), deretter radfeil etter radnummer og innenfor en rad etter kolonnerekkefølgen. Hver ekstra duplikatrad gir én feil som viser til den første raden.
- **`Valideringsrapport` (Pydantic):**
  - Feltene er `status`, `feil[{kode, melding, rader[]}]`, `advarsler[{produkt_id, maaneder[], melding}]`, `antall_produkter`, `per_nivaa{ingen, sesongnaiv, ets}` og `antall_kort_historikk`.
  - Kjernen bygger `godkjent` og `avvist`. Skallet bygger `feilet` (`kjoring`, `tidsavbrudd`, `opptatt`, `ugyldig_forespoersel`, `uventet`) og, som bevisst avvik fra arkitekturen, `avvist` med `fil_for_stor`.
  - Rapporten lagres som JSON og returneres uendret.
- **Grensene i `domene/nivaa.py`:** eneste kilde for 12, 18, 24 og 30. Setter `historikknivaa` / `prognosemodell` / `backtest_nivaa`: under 12 `ingen`/`null`/`ingen`, 12–17 `sesongnaiv`/`sesongnaiv`/`ingen`, 18–23 `sesongnaiv`/`sesongnaiv`/`sesongnaiv`, 24–29 `ets`/`ets`/`sesongnaiv`, 30+ `ets`/`ets`/`begge`.
- **Én innlastingsvei:**
  - `db/innlasting.py::last_inn_datasett(innhold, filnavn)` er den eneste veien inn, både for opplasting og seed. Pipelinen kjøres med `run_in_threadpool`, og alt skrives i **én** `AsyncSession`-transaksjon.
  - Serverfristen er `SERVERFRIST_S = 110` og kan sendes inn som parameter. Når den går ut, forkastes resultatet, og svaret er 500 `{rapport}` med `feilet`, `tidsavbrudd` og «Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret.».
  - NaN, inf og uventede unntak gir `feilet`, og unntaket logges med stakk til stdout.
- **Samtidighet:**
  - En prosessvid `asyncio.Lock` tas før pipelinen. Er den tatt, er svaret straks 409 `{rapport}` med `feilet`, `opptatt` og «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.». Denne teksten erstatter «En annen opplasting pågår allerede …» i UX-spesifikasjonen og arkitekturen, fordi 409 også kommer etter Karis eget tidsavbrudd.
  - Låsen holdes til pipelinetråden er ferdig, også etter tidsavbrudd. Størrelsessjekken skjer før låsen.
  - Seed tar den samme låsen (en opplasting som holder låsen, får seedingen til å vente). Lesing og `/api/health` tar den aldri.
- **Skjema:** `datasett` (`id`, `filnavn`, `opplastet` som naiv UTC serialisert med `Z`, `skilletegn`, `siste_maaned`, `rapport` JSON, `sammendrag` JSON), `salg` (`antall`, `utfylt`) og `produkt` (`historikklengde`, `historikknivaa`, `prognosemodell`, `backtest_nivaa`, `dommer`, `flagg_kort_historikk`, `flagg_ets_taper`, `liste_wape`, `rang`). Primærnøklene starter med (`datasett_id`, `produkt_id`). Skjemaendringer øker `SKJEMAVERSJON`. Versjonsvakten kjører før `create_all` og stopper backend ved gammelt skjema med fast norsk melding. Ingen Alembic.
- **API (Pydantic i `api/skjema.py` er kontrakten):**
  - `POST /api/datasets` (multipart, feltet `fil`): `201 {datasett_id, rapport}`, `422 {rapport}` (avvist innhold), `413 {rapport}` (`fil_for_stor`), `409 {rapport}` (`opptatt`), `500 {rapport}` (`kjoring`, `uventet`, `tidsavbrudd`).
  - En forespørsel som ikke kan tolkes (manglende `fil`, ikke multipart), gir **400** `{rapport}` med `ugyldig_forespoersel` og «Forespørselen må inneholde en CSV-fil i feltet «fil».». 400 og 413 avviker bevisst fra arkitekturens statustabell, og beslutningsloggen gjelder.
  - `GET /api/datasets`: `[{id, filnavn, opplastet}]`, nyeste først på `opplastet` og deretter `id`.
  - `GET /api/datasets/{id}`: `{id, filnavn, opplastet, skilletegn, siste_maaned, rapport, sammendrag}`, der `rapport` er lik verdien fra opplastingen.
  - `GET …/products`: `[{produkt_id, historikknivaa, backtest_nivaa, liste_wape, flagg_kort_historikk, flagg_ets_taper, rang}]` sortert på `rang`.
  - `GET …/products/{produkt_id:path}`: produktfeltene, `historikk[{maaned, antall, utfylt}]` stigende, og foreløpig `prognose: []`, `scenariototal: null`, `backtest: {sesongnaiv: null, ets: null}`. `/` og mellomrom i `produkt_id` hentes URL-kodet.
  - Ukjent datasett eller produkt gir 404 `{detail}` på norsk. API-et serialiserer lagrede verdier uendret og regner ingenting.
- **Next-proxyen:** `experimental.proxyClientMaxBodySize: 11 * 1024 * 1024` i `next.config.ts`, slik at 413-meldingen når frem gjennom frontend. Filer over 11 MB stoppes av proxyen og gir `ugyldig_forespoersel`. Derfor sjekker frontend størrelsen før opplasting i Story 6.2.
- **Oppstart:** `oppstart.py` kjører versjonsvakten, `create_all` og `seed_if_empty` i den rekkefølgen. `seed_if_empty` leser `testdata/syntetisk.csv` og laster den inn med filnavnet `syntetisk.csv`. Stien kan sendes inn i testene.
- **Tester:** kjernen med pytest uten DB. Skallet etter AD-14: `lag_app(db_sti)` mot en midlertidig fil og `httpx.ASGITransport`. F11 testes ved å lage appen på nytt mot samme fil. Lesing testes med en spion som viser at pipelinen ikke kjøres.
- **Konvensjoner:** norsk snake_case uten alias, æ/ø/å som `ae`/`oe`/`aa`. Stier, frister og grenser er konstanter i `konstanter.py`.

## Cross-Story Dependencies

- **3.1 → 3.2 → 3.3:** leseren gir rader til valideringen, som gir godkjente rader til utfyllingen, nivåene og rangen. 3.3 lager den første versjonen av `pipeline.py`.
- **3.4 → 3.5:** låsen, fristen og størrelsesgrensen ligger rundt `last_inn_datasett` og ruten.
- **3.4 → 3.6:** lese-endepunktene leser det 3.4 har lagret, og tar ikke låsen fra 3.5.
- **3.5 → 3.7:** seedingen bruker den samme låsen og den samme innlastingsveien.
- **Epic 2 → 3.3 og 3.7:** `syntetisk.csv` brukes som fasit for `per_nivaa` og som seed.
- **Epic 1 → 3.7:** Playwright-testene fra Story 1.2 skal fortsatt starte, nå med seed.
- **Epic 4 og 5:** utvider `pipeline.py`, tabellene (`prognose`, `backtest_*`), `sammendrag`, `rang` og produktdetaljen innenfor de samme endepunktene. Ingen ny innlastingsvei. FR-7 og FR-19 gjøres ferdige der.
- **Epic 6:** frontend viser rapportmeldingene uendret (også 409-, 413- og tidsavbruddsteksten), velger visning bare ut fra lagrede felt, og Story 6.2 sjekker filstørrelsen i nettleseren (konstant lik `MAKS_FILSTOERRELSE` = 10 485 760 byte) med samme melding, uten å sende noen forespørsel.
- **3.6 → Story 6.4:** produktdetaljen hentes gjennom Next-proxyen med `produkt_id` kodet med `encodeURIComponent` (`P%2F1`, `P%201`, `Kj%C3%B8ttboller`), og svaret skal ha nøyaktig samme `produkt_id`. Ruten `{produkt_id:path}` fra 3.6 er backend-siden av dette, og Playwright-testen i 6.4 dekker proxyen.
- **Åpne dokumentoppdateringer:** arkitekturspinen (AD-8, AD-9) og EXPERIENCE.md (409-teksten) er ikke oppdatert ennå. Det skal gjøres gjennom riktig BMAD-workflow, og til da gjelder beslutningsloggen.
