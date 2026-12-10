# KI-logg

Logg over hvordan KI er brukt i prosjektet, og hvilke valg gruppen har tatt selv.

## 2026-11-14 — PRD for PROGNOS v1

**Økt:** Laget PRD med `/bmad-prd` (Claude Code), fast path og full gjennomgang i ferdigstillingen. Grunnlaget var PRODUCT_BRIEF.md, faglærers tilbakemelding, beslutningsloggen i research-plan.md og arkitekturutkastet.

**Hva KI-en gjorde:**
- Skrev utkastet til PRD-en: 4 brukerreiser med Kari, FR-1–FR-25, NFR-ene, F1–F14 koblet til kravene og en sporbarhetstabell.
- Kjørte tre gjennomganger som subagenter: avstemming mot brief og tilbakemelding, avstemming mot beslutningslogg og arkitekturutkast, og en kvalitetsgjennomgang mot PRD-rubrikken. Den samlet funnene til 8 høye (H1–H8) og rundt 25 middels og lave.
- Rettet funnene, språkvasket PRD-en og addendum, og førte nye beslutninger inn i beslutningsloggen.

**Valg jeg tok:**
- F1–F14 som akseptansekriterier i stedet for F1–F12, fordi F13 og F14 også er v1-krav.
- H1: Produkter med 12–17 måneders historikk får ingen backtest.
- H2: WAPE vises som «–» når faktisk salg er 0, og produktet står rett etter de flaggede.
- H3: Intervalldekningen regnes per modell og over de samme produktene som WAPE, og F8 gjelder ETS.
- Godkjente rettingene av H4–H8. H6 ble utsatt til arkitekturen.
- Total WAPE regnes over de samme produktene for ETS og baseline, altså bare produkter med backtest for begge modellene.
- Godkjente presiseringene i PRD §11.2.

**Forslag fra KI-en som jeg endret eller presiserte:**
- KI-en foreslo å utsette spørsmålet om total WAPE til arkitekturen. Jeg avgjorde det i PRD-en med en gang og førte det i beslutningsloggen.
- KI-en foreslo rekkefølgen i produktlisten (flaggede øverst). Jeg godkjente den og ba om at den ble ført i beslutningsloggen.
- Jeg ba KI-en sjekke F12 mot NFR-1. Etter det ble NFR-1 presisert: kravet om ingen nettverkstilgang gjelder mens appen kjører, ikke under installasjonen.
- Jeg fjernet «(steg 4) og epics og stories» fra formålet i §0.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/996-2026-11-14-19-57-25-prd.md](../.logs/mathias-ellingsen/996-2026-11-14-19-57-25-prd.md)
- Rapportene fra gjennomgangen ligger i [_bmad-output/planning-artifacts/prds/prd-G96-ellingsen-2026-11-14/](../_bmad-output/planning-artifacts/prds/prd-G96-ellingsen-2026-11-14/):
  - `review-rubric.md`
  - `reconcile-brief-tilbakemelding.md`
  - `reconcile-beslutningslogg-arkitektur.md`
  - `.memlog.md`

## 2026-11-14 — Spike for backtest-oppsettet

**Økt:** Ba Claude Code lage og kjøre et testskript som bekrefter backtest-oppsettet i beslutningsloggen. Svarer på åpent spørsmål 1 i PRD §10.

**Hva KI-en gjorde:**
- Skrev [spikes/backtest_spike.py](../spikes/backtest_spike.py): 3 syntetiske produkter med 36 måneder (sesong, trend, støy), AutoETS og SeasonalNaive fra statsforecast, rullerende backtest med 6 opprinnelser og horisont 1, WAPE og P10–P90-dekning med 80 % intervall og nullgrense.
- Kjørte skriptet med `uv run`. Med seed 42 holdt F7 (WAPE 0,074 mot 0,112), men F8 holdt ikke (dekning 61,1 %).
- Kjørte på eget initiativ 20 seeds for å se om resultatet var tilfeldig. F7 og F8 holdt begge i 18 av 20. La deretter til `--seeds` i skriptet, slik at resultatet kan kjøres på nytt.
- Skrev resultatene i [docs/research/teknisk.md](research/teknisk.md), og oppdaterte PRD §10 og beslutningsloggen.

**Valg jeg tok:**
- Spiken committes som en del av researchen.
- Backtest-spørsmålet i PRD §10 regnes som besvart, og beslutningsloggen for backtesten endres ikke.
- Seeden for det syntetiske datasettet er 42. Den er valgt før datasettet er generert og endres ikke etter at resultatene er sett. Ført i beslutningsloggen.

**Forslag fra KI-en som jeg endret eller presiserte:**
- KI-en lot spiken være ukommittert fordi jeg kalte den et eksperiment. Jeg bestemte at den skal committes.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/995-2026-11-14-20-11-22-backtest-spike.md](../.logs/mathias-ellingsen/995-2026-11-14-20-11-22-backtest-spike.md)

## 2026-11-14 — UX-spesifikasjon for dashbordet

**Økt:** Laget UX-spesifikasjon med `/bmad-ux` (Claude Code) i rask modus, basert på `prd.md` og `addendum.md`. Primærbruker er Kari, og reisene er UJ-1 til UJ-4. Resultatet er `DESIGN.md` (utseende), `EXPERIENCE.md` (atferd) og to HTML-mockups.

**Hva KI-en gjorde:**
- Trakk ut det UX-relevante fra PRD og addendum med en subagent, og pekte på hull PRD-en ikke dekker: form-faktor, lastetilstand, søk, tilgjengelighet og visuell retning.
- Skrev utkast til `DESIGN.md` og `EXPERIENCE.md` med 19 `[ASSUMPTION]`-merker, som jeg gikk gjennom.
- Kjørte to gjennomganger som subagenter: en rubrikk-gjennomgang (adequate; 0 kritiske, 3 høye, 15 middels, 23 lave) og en tilgjengelighetsgjennomgang mot WCAG 2.1 AA (godkjent med endringer; 0 kritiske, 5 høye, 9 middels, 8 lave). Funnene ble samlet i en valideringsrapport med 63 funn etter sammenslåing (0/7/21/35).
- De 7 høye funnene var:
  - dommerlinjen i backtest-tabellen håndterte ikke lik WAPE
  - inndatakanter med kontrast 1,38:1
  - for svak fokusring fra shadcn
  - ingen modell for høyde og scrolling
  - grafen var både bilde og fokuserbar
  - fokus forsvant etter lastetilstanden
  - reflow var bare dekket for 200 % zoom
- Rendret to mockups (dashbordet med P-109 valgt, og avvist fil med lastetilstand). Arbeidet med dem avdekket blant annet et eksempel med feil tall: fordelingen per historikknivå stemte ikke med antall flaggede.
- Tok inn alle høye og middels funn, oppdaterte mockupene og kontrollerte tallene i dem med skript. Kjørte til slutt en språkgjennomgang av struktur og prosa.

**Valg jeg tok:**
- Form-faktor: desktop og laptop, ned til 1280 px bredde. Ikke nettbrett eller mobil i v1.
- Lastetilstand: en enkel spinner med tekst, og resten av siden deaktivert. Ikke trinnvis fremdrift, fordi det krever ekstra backend-logikk.
- Søk: et enkelt søkefelt som filtrerer produktlisten på `produkt_id`, med sorteringen beholdt. Dette er et tillegg utover PRD-en, og jeg legger det inn som nytt FR.
- Tilgjengelighet: WCAG 2.1 AA (kontrast, tastatur, etiketter, flagg med ikon og tekst). Ingen mørk modus i v1.
- Visuell retning: nøktern og Excel-nær, nøytrale grå nyanser og én blå aksentfarge, høyrejusterte tall med faste sifferbredder og norsk tallformat.
- Grafen er et bilde som ikke kan fokuseres. Under den ligger «Vis historikk som tabell» som tekstalternativ.
- Hele siden scroller, og produktlisten er sticky. Valideringsrapporten er foldet sammen til oppsummeringslinjen.
- Lasteteksten er alltid den generelle: «Kjører validering og prognose – dette kan ta opptil ett minutt».
- De lave funnene fra gjennomgangene ble bevisst ikke tatt inn. Jeg ba bare om de høye og middels. Noen få lave ble likevel rettet underveis.

**Forslag fra KI-en som jeg endret eller presiserte:**
- Antakelse 2: KI-en foreslo at ingen produkter skulle være valgt etter innlasting, slik UJ-1 beskriver. Jeg endret det til at første rad i produktlisten velges automatisk. UJ-1 i PRD-en må oppdateres.
- Antakelse 3: KI-en foreslo WAPE i hele prosent, som i PRD-eksemplene. Jeg endret det til én desimal (for eksempel 7,4 %).
- Jeg ønsket opprinnelig at lasteteksten skulle vise antall produkter. Gjennomgangen viste at frontend ikke kjenner antallet før svaret kommer, fordi alt sendes i én forespørsel (FR-7). Jeg valgte derfor den generelle teksten.
- KI-en anbefalte løsningene for graf og scrolling. Jeg valgte de anbefalte alternativene.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/994-2026-11-14-21-07-06-ux-spesifikasjon.md](../.logs/mathias-ellingsen/994-2026-11-14-21-07-06-ux-spesifikasjon.md)
- UX-filene ligger i [_bmad-output/planning-artifacts/ux-designs/ux-G96-ellingsen-2026-11-14/](../_bmad-output/planning-artifacts/ux-designs/ux-G96-ellingsen-2026-11-14/):
  - `DESIGN.md` og `EXPERIENCE.md`
  - `mockups/key-dashbord.html` og `mockups/key-avvist.html`
  - `review-rubric.md`, `review-tilgjengelighet.md` og `validation-report.md`/`.html`
  - `.memlog.md`

## 2026-11-17 — PRD oppdatert med endringer fra UX-økten

**Økt:** Oppdaterte PRD-en med `/bmad-prd` (Claude Code), med Update-intent og lett gjennomgang. Grunnlaget var de to åpne PRD-punktene fra UX-økten.

**Hva KI-en gjorde:**
- La inn det nye kravet FR-26 *Søk i produktlisten* i §4.5, og oppdaterte UJ-1 steg 4 slik at første produkt velges automatisk.
- La FR-26 inn i fire rader i sporbarhetstabellen §9.1, og førte de to beslutningene inn i beslutningsloggen i research-plan.md.
- Sjekket FR-26 mot FR-19 og EXPERIENCE.md. Ingen funn.

**Valg jeg tok:**
- FR-26 får egen ID og ikke en omnummerering, slik at de eksisterende ID-ene står fast.
- Kravet har testbare regler: «inneholder», uavhengig av store og små bokstaver, FR-19-rekkefølgen beholdes, og valgt produkt blir stående. Teller, Esc og forsinkelse blir i UX-dokumentet.
- §0 og NFR-6 er oppdatert til FR-1 til FR-26, slik at søkekravet også dekkes av testkravet.

**Forslag fra KI-en som jeg endret eller presiserte:**
- Ingen. KI-en påpekte at «ikke endre noe annet» ville gjøre §0 og NFR-6 utdatert, og jeg valgte å oppdatere dem.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/996-2026-11-14-19-57-25-prd.md](../.logs/mathias-ellingsen/996-2026-11-14-19-57-25-prd.md)
- [prd.md](../_bmad-output/planning-artifacts/prds/prd-G96-ellingsen-2026-11-14/prd.md) og [research-plan.md](research/research-plan.md)

## 2026-11-17 — Arkitektur for PROGNOS v1

**Økt:** Laget arkitekturen med `/bmad-architecture` (Claude Code), coaching path. Grunnlaget var PRD, addendum, UX-spesifikasjonen, beslutningsloggen, teknisk.md, issues.md og arkitekturutkastet. Rammene var SQLite, ingen Docker og statsforecast som eneste ML-bibliotek.

**Hva KI-en gjorde:**
- La fram alternativene for de bærende valgene i to runder, med en anbefaling for hvert.
- Sjekket versjonene mot PyPI og npm og leste kildekoden til Next.js. Fant at statsforecast 2.1.1 krever `pandas<3`, og at rewrite-proxyen i Next.js bryter forespørsler etter 30 s.
- Skrev ARCHITECTURE-SPINE.md med AD-1 til AD-15. Den løser H6 (total WAPE, verdier per opprinnelse, oppsummering og lagret rapport) og de 5 punktene der utkastet var utdatert.
- Kjørte fem uavhengige gjennomganger som subagenter: avstemming mot PRD, avstemming mot UX og logg, rubrikk, teknologiverifisering og et adversarialt angrep. Rettet funnene.
- Kjørte to små eksperimenter med statsforecast. Det ene avkreftet et påstått kritisk funn (NaN ved 12 måneder). Det andre viste at AutoETS takler null-serier og konstante serier.
- Skrev en forklaring for sensor og språkvasket den med `bmad-review`.

**Valg jeg tok:**
- Functional core, imperative shell med pipeline, og alt lagres i én transaksjon.
- WAPE, dekning, totaler og rekkefølge regnes én gang ved opplasting og lagres. API og frontend regner aldri på nytt.
- P10/P50/P90 rundes til heltall før metrikkene regnes ut, slik at tallene Kari ser, kan regnes etter (NFR-5).
- `create_all` med versjonsvakt i stedet for Alembic.
- Seks endepunkter, der rapporten og WAPE-oversikten kommer fra `GET /api/datasets/{id}`.
- Pydantic er kontrakten, og zod speiles for hånd.
- Modellkjøringen går i trådpool, med én opplasting om gangen.
- Norsk snake_case helt ut i frontend.
- Kildene oppstrøms oppdateres: ny rad i beslutningsloggen, PRD §11.3, addendum og en merknad om at utkastet er erstattet.

**Funn fra gjennomgangen som ble rettet:**
- **Avhengigheter:** `sqlalchemy[asyncio]` og `python-multipart` manglet. Uten dem ville backend ikke startet.
- **Tidsavbrudd:** Klienten ga opp etter 120 s, men serveren kunne likevel lagre. Nå forkaster serveren resultatet etter 110 s, slik at «Ingenting er lagret» stemmer.
- **Feilsvar:** FastAPIs egne feilsvar var engelske og hadde en annen form. Alle svar fra opplastingen har nå samme form med norsk melding, og klienten har faste regler for *Kjøring feilet* og *Ingen kontakt*.
- **Lagrede felt:** Scenariototal, `backtest_nivaa` og historikklengde manglet blant de lagrede feltene. «Lik WAPE» sammenlignes nå på heltall.
- **Tom mengde:** Når ingen produkter har backtest for begge modellene, er `m` og `n` 0 i stedet for `null`.
- **Regler for statsforecast:** dato, frekvens og opprinnelse, og hvordan produkter med ulik lengde kjøres i samme kall.
- **CSV-lesing:** radnummer, mellomrom og heltall, valg av skilletegn når en kolonne mangler, rekkefølgen på feil, og to nye feilmaler. Malene og teksten for 409 er ført inn i EXPERIENCE.md.
- **Skjema og tester:** Versjonsvakten kjører før `create_all`, testene bruker en egen database uten miljøvariabler, og generatoren lager byte-identiske filer på alle operativsystemer.
- **Next.js:** `next dev` sjekker versjoner mot npm. Dette er skrudd av der det går, og avgrenset i NFR-1.
- **Avvist funn:** Det kritiske funnet om NaN fra SeasonalNaive ved 12 måneder ble avkreftet med et eksperiment og ikke tatt inn.

**Forslag fra KI-en som jeg endret eller presiserte:**
- Leveransen: jeg ba om en forklaring for sensor i tillegg til spine-dokumentet. Jeg ba også om at utkastet ikke skulle skrives om, men få en merknad om at det er erstattet, slik at historikken kan spores.
- Etterpå ba jeg om at de nye feilmalene og teksten for «opplasting pågår» ble ført inn i EXPERIENCE.md med en gang, i stedet for å stå som åpent punkt.

**Kilder:**
- [ARCHITECTURE-SPINE.md](../_bmad-output/planning-artifacts/architecture/architecture-G96-ellingsen-2026-11-17/ARCHITECTURE-SPINE.md), [forklaring-for-sensor.md](../_bmad-output/planning-artifacts/architecture/architecture-G96-ellingsen-2026-11-17/forklaring-for-sensor.md) og `reviews/` i samme mappe

## 2026-11-17 — Epics og stories for PROGNOS v1

**Økt:** Laget epics og stories med `/bmad-create-epics-and-stories` (Claude Code). Grunnlaget var PRD med addendum, ARCHITECTURE-SPINE.md og UX-spesifikasjonen (DESIGN.md og EXPERIENCE.md). Arbeidet gikk i fire steg: kravuttrekk, epic-struktur, stories én epic om gangen og sluttvalidering. Jeg godkjente hvert steg og hver epic.

**Hva KI-en gjorde:**
- Hentet ut 26 FR, 9 NFR, AD-1 til AD-15 med konvensjonene, og 30 UX-designkrav (UX-DR1–UX-DR30) som egne krav.
- Foreslo seks epics i rekkefølgen jeg ga:
  1. prosjektskjelett og helsesjekk
  2. syntetisk datasett med seed 42
  3. CSV-import, validering og lagring
  4. prognose og scenarioer
  5. backtest
  6. dashbord
- Skrev 28 stories: Epic 1 (3), Epic 2 (2), Epic 3 (7), Epic 4 (3), Epic 5 (5) og Epic 6 (8).
- Hver story har feltene **Dekker** (FR, F, AD og eventuelt NFR og UX-DR) og **Tester i storyen**, i tillegg til akseptansekriterier på formen Given/When/Then. Testene skrives i samme story som koden.
- Hver tabell opprettes i den første storyen som trenger den, med ny `SKJEMAVERSJON` hver gang.
- Kjørte en maskinell dekningskontroll av alle FR, NFR, F, AD og UX-DR, og en sjekk av alle henvisningene mellom storyene.

**Valg jeg tok:**
- UX-DR-ene beholdes som egne krav for sporbarhet, men samles i stories etter skjermdel (topplinje, produktliste, graf, tabeller, WAPE-oversikt og tilgjengelighet), med hver UX-DR som akseptansekriterium. Det blir ikke én story per UX-DR.
- FR-7, FR-19, FR-22 og FR-24 deles over flere epics. Hver story som dekker en del av et slikt krav, sier hvilken del det er (*delvis: …*), og storyen som gjør kravet ferdig, er merket **(fullfører)**:
  - FR-7 (automatisk kjøring): Epic 3 → 4 → 5
  - FR-19 (rekkefølgen i produktlisten): Epic 3 → 5 → 6
  - FR-22 (WAPE-oversikten): Epic 5 → 6
  - FR-24 (innholdet i det syntetiske datasettet): Epic 2 → 4
- Godkjente at FR-19 også får en del i Epic 3. API-kontrakten krever `rang` fra første versjon, og uten WAPE er regelen enkel: flaggede produkter først, deretter etter `produkt_id`.
- Låste rekkefølgen i Epic 6 tidlig, fordi Epic 4 viser til storyen der merknaden om scenariototaler vises.

**Forslag fra KI-en som jeg endret eller presiserte:**
- **Story 3.4 delt.** KI-en hadde lagt lagring, lås og serverfrist i samme story. Jeg ba om at 409 (låsen) og serverfristen ble skilt ut i en egen story, som nå er 3.5. Storyene etter den fikk nytt nummer, og henvisningen i Story 1.3 ble rettet.
- **Story 6.2 delt.** Jeg ba om at de røde rapportvariantene (feilet kjøring, 409, tidsavbrudd og ingen kontakt) ble skilt ut i en egen story, som nå er 6.3. Storyene etter den fikk nytt nummer, og henvisningene i Epic 4 (merknaden fra FR-12) og Epic 5 (NFR-1) ble rettet.
- **NFR-1 rettet.** KI-en merket først NFR-1 som fullført i Story 5.5. Kravet om at UJ-1 fungerer uten nett trenger dashbordet, så kontrollen ble flyttet til den siste storyen i Epic 6.

**Funn fra sluttvalideringen som ble rettet:**
1. **Seedingen og låsen.** Story 3.5 krevde at seedingen tok samme lås, men seedingen lages først i 3.7. Kriteriet og testen er flyttet til 3.7.
2. **Antall endepunkter.** Story 5.4 snakket om «fem» lese-endepunkter, men det finnes fire. Teksten er rettet.
3. **Lastetilstand ved bytte av datasett.** Story 6.2 krevde `Skeleton` i produktlisten og WAPE-linjen, som først lages i senere stories. Kravet er fordelt på storyene for rapporten (6.2), produktlisten (6.4) og WAPE-oversikten (6.7).
4. **Produktvalg og graf.** Testen for produktlisten forutsatte at graf og tabeller fantes. Story 6.4 tester nå at valget endres og at produktdetaljen hentes. Story 6.6 fullfører FR-19 og FR-26 med testen om at graf og tabeller oppdateres.
5. **Testdata for *ETS taper*.** Testene i Epic 6 forutsatte at det syntetiske datasettet har et produkt der ETS taper. Det er ikke garantert, og dataene skal ikke justeres for det (SM-C1). Story 5.3 lagrer nå en konstruert fil, `backend/tests/data/ets_taper.csv`, og testene i Epic 6 laster opp den.

Etter rettingene ble kontrollen kjørt på nytt. Alt var dekket, ingen story avhenger av en senere story, og epics.md ble satt til final.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/992-2026-11-17-20-40-46-epics-og-stories.md](../.logs/mathias-ellingsen/992-2026-11-17-20-40-46-epics-og-stories.md)
- [epics.md](../_bmad-output/planning-artifacts/epics.md)

## 2026-11-17 — Story 1.1: Backend-skjelett med automatisk database og helsesjekk

**Økt:** Implementerte Story 1.1 med `/bmad-build` (Claude Code). KI-en skrev en spesifikasjon som jeg godkjente. Deretter implementerte en subagent den, og tre uavhengige reviewere gikk gjennom koden. Etterpå kjørte jeg testene og helsesjekken selv.

**Hva som ble bygget:**
- `backend/` som uv-prosjekt med versjonene fra arkitekturens *Stack*-tabell låst.
- `lag_app(db_sti)` som eneste app-fabrikk, og `python -m prognos --db STI --port N` (AD-14).
- En versjonsvakt før `create_all`. Databasefila og tabellen `skjemaversjon` opprettes automatisk, og et gammelt skjema stopper backend med den faste meldingen (AD-13).
- `GET /api/health` som svarer `{"status": "ok"}`, og norsk `{detail}` på HTTP-feil (AD-9).
- En importtest som sjekker at `domene/` ikke importerer `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db` (AD-1).
- 19 pytest-tester, alle grønne.

**Gjennomgang:** De tre reviewerne ga 20 funn. 9 ble rettet: blant annet at en egen feiltekst fra en rute beholdes, at en sti med `#` eller `?` fungerer, flere tester for versjonsvakten og SQLite-sidefiler i `.gitignore`. 11 ble avvist med begrunnelse, fordi de var ikke-nåbare, feilet allerede høylytt eller gjaldt tekst som er fastsatt i arkitekturen. Hele triagen står i spesifikasjonen.

**Åpne punkter:**
- Valideringsfeil (422) og uventede unntak gir fortsatt FastAPIs engelske svar. Det må håndteres i Epic 3, når `POST /api/datasets` kommer (AD-9).
- `fastapi 0.163.2` i `uv.lock` ble publisert samme dag. Vi følger med på om det kommer en rask patch.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/990-2026-11-17-21-02-32-story-1-1-backend-skjelett.md](../.logs/mathias-ellingsen/990-2026-11-17-21-02-32-story-1-1-backend-skjelett.md)
- [Spesifikasjon for Story 1.1](../_bmad-output/implementation-artifacts/spec-1-1-backend-skjelett-med-automatisk-database-og-helsesjekk.md)

## 2026-11-18 — Story 1.2: Frontend-skjelett med proxy til backend

**Økt:** Implementerte Story 1.2 med `/bmad-build` (Claude Code). Arbeidet fortsatte fra en spesifikasjon jeg godkjente 2026-11-17. En subagent implementerte, KI-en kontrollerte diffen mot spesifikasjonen, og tre uavhengige reviewere gikk gjennom koden. Etterpå sjekket jeg proxyen og testene selv.

**Hva som ble bygget:**
- `frontend/` med Next 16.4.6 (App Router, TypeScript, Tailwind v4) og `shadcn init`. Bare systemfonter, `lang="nb"` og en norsk plassholder med ordmerket «PROGNOS».
- `next.config.ts` sender `/api/*` videre til `http://127.0.0.1:8000` og har `proxyTimeout: 130000` og `agentUpgrade: false` (AD-11). Frontend kaller bare relative `/api/*`, og ingen kode leser `process.env`.
- 15 Vitest-tester for oppsettet: eksakt next-versjon, `~`-låsing av de andre pakkene, rewrite, at Playwright aldri gjenbruker en kjørende server, og at appkoden er fri for Google-fonter, `process.env` og eksterne URL-er.
- 4 Playwright-tester mot ekte backend på en midlertidig databasefil (AD-14): helse gjennom proxyen, at backendens 404 sendes uendret videre, forsiden, og at utviklerens `backend/data/prognos.db` ikke røres.

**Rettet før review (KI-ens egen kontroll):**
- `next dev` lagde `frontend/AGENTS.md` på nytt hver gang den oppdaget en KI-agent, selv om malfilene skulle slettes. Det er slått av med `agentRules: false`.
- Kanttilfellet «port 8000 opptatt» hadde ingen test. Det er nå testet, og også prøvd i praksis: Playwright stopper med «already used».
- 404-testen sjekket bare formen på svaret. Nå sammenligner den proxy-svaret byte for byte med backendens.

**Gjennomgang:** Reviewerne ga 20 funn.
- **Rettet (6):**
  - `cacheComponents` og `partialPrefetching` var lagt til i `next.config.ts` uten bestilling. Malen har tom konfig. Begge er fjernet, fordi de endrer renderingsmodellen Epic 6 arver.
  - Kontrollen av at utviklerdatabasen ikke røres brukte `git status`, som aldri kan slå ut fordi `*.db` er gitignored. Den er erstattet med en e2e-test som sammenligner tidsstempler.
  - Playwright starter frontend med `--port 3000`, så `next dev` ikke flytter seg til 3001 i stillhet.
  - Skanningen etter forbudte strenger dekker nå alle filer og rotkonfigene.
  - En test sjekker `~`-låsingen.
  - 404-testen sammenligner også `content-type`.
- **Avvist (13):** De var feil, var allerede dekket, var bestemt i spesifikasjonen eller var lite sannsynlige med en dyr fiks. Eksempler: `localhost` mot `::1` (testene nådde `localhost:3000`), `button.tsx` (output fra `shadcn init`, som spesifikasjonen ber om) og at gamle temp-databaser blir liggende (godtatt i Design Notes).
- **Utsatt (1):** se åpne punkter.

Hele triagen står i spesifikasjonen.

**Åpne punkter:**
- `npm test` feiler med «Cannot read properties of undefined (reading 'config')» når arbeidsmappa har liten stasjonsbokstav (`c:\…`). Feilen ligger i Vitest/Vite, ikke i koden vår. Rundgangene er testet:
  - PowerShell virker alltid, og det er standardterminalen i VS Code.
  - cmd virker med `cd /d C:\…`.
  - Git Bash virker med `cd /C/…`.

  Story 1.3 skal beskrive dette i README. En fiks i skriptet finnes, men den er ikke enkel. Punktet er også ført i `deferred-work.md`.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/988-2026-11-18-13-30-39-story-1-2-frontend-skjelett.md](../.logs/mathias-ellingsen/988-2026-11-18-13-30-39-story-1-2-frontend-skjelett.md)
- [Spesifikasjon for Story 1.2](../_bmad-output/implementation-artifacts/spec-1-2-frontend-skjelett-med-proxy-til-backend.md)

## 2026-11-18 — Story 1.3: README, repohygiene og kontroll av oppstarten

**Økt:** Implementerte Story 1.3 med `/bmad-build` (Claude Code). Endringen var liten og hadde ingen åpne spørsmål, så KI-en valgte den korte ruten: spesifikasjon, implementering, én uavhengig reviewer og triage i samme økt. På forhånd bestemte jeg hvordan feilen i Vitest ved liten stasjonsbokstav fra Story 1.2 skulle håndteres: ingen fiks i et eget skript, bare en merknad i README.

**Hva som ble bygget:**
- `README.md` på norsk. Den har forutsetningene med versjoner (Python 3.12, uv 0.13.x, Node.js ≥ 22.12) og lenker for å installere dem, og installasjon med `uv sync --frozen`, `npm ci` og `npx playwright install chromium`. Den har også start av backend og frontend og alle tre testkommandoene. Den sier at v1 ikke trenger Docker, miljøvariabler, nøkler eller betalte tjenester, og at bare installasjonen trenger nett.
- En merknad om terminal på Windows: PowerShell anbefales, og rundgangene for cmd (`cd /d C:\…`) og Git Bash (`cd /C/…`) er med.
- `.env.example`, som sier at v1 ikke trenger miljøvariabler (NFR-9).
- `backend/tests/test_repo.py`. Den sjekker at kommandoene og versjonene står ordrett i README, at `.env.example` finnes, og at `git ls-files` ikke viser `.db`-, `.db-wal`-, `.sqlite`- eller `.env`-filer.

**Rettet før review (KI-ens egen kontroll):** I første utkast havnet teksten til `.env.example` i `README.md` ved en feil. KI-en oppdaget det selv og rettet det før testene ble kjørt.

**Gjennomgang:** Revieweren ga 12 funn.
- **Rettet (3):**
  - Testen for databasefiler fanger nå også `-journal`, `-wal`, `-shm` og `.sqlite`, slik `.gitignore` gjør.
  - Testen for `.env` godtar `.env.*.example`, som `.gitignore` tillater.
  - README har lenker for å installere uv og Node, siden sensor skal klare seg uten hjelp.
- **Avvist (8):** De var feil, rammet sjelden, eller lå utenfor storyen. Eksempler: at testen feiler uten git (testen hoppes over når `.git` mangler) og at `engines` mangler i `package.json`.
- **Utsatt (1):** kontrollen uten nett, som jeg måtte gjøre selv.

Hele triagen står i spesifikasjonen.

**Kontroll av oppstarten (F12, NFR-1):**
- **Med nett:** KI-en flyttet den gamle databasefila til side og startet etter README. `prognos.db` ble laget på nytt, og helsesjekken svarte OK både gjennom frontend og direkte mot backend.
- **Uten nett:** Jeg koblet fra nettverket etter installasjonen. Backend og frontend startet, helsesjekken svarte OK gjennom proxyen, siden viste «PROGNOS», og alle testene var grønne (32 i backend og 15 i frontend).

**Åpne punkter:** Ingen. Epic 1 har nå alle tre stories på `done`.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/987-2026-11-18-13-43-05-story-1-3-readme-repohygiene.md](../.logs/mathias-ellingsen/987-2026-11-18-13-43-05-story-1-3-readme-repohygiene.md)
- [Spesifikasjon for Story 1.3](../_bmad-output/implementation-artifacts/spec-1-3-readme-repohygiene-og-kontroll-av-oppstarten.md)

## 2026-11-18 — Retrospektiv for Epic 1

**Økt:** Kjørte `/bmad-retrospective` (Claude Code) på Epic 1. Jeg ba om en kort retro med vekt på hva gjennomgangene fanget som KI-en ellers ville gått videre med, og hvilke regler vi tar med videre. KI-en leste triage-loggene i speccene, sesjonsloggene og git-historikken, og kjørte alle testene på nytt.

**Hva gjennomgangene fanget:** De tre storyene fikk 52 reviewfunn til sammen, og 18 ble rettet. Tre typer feil gikk igjen:
- **Innstillinger ingen ba om:** KI-en la `cacheComponents` og `partialPrefetching` inn i `next.config.ts`, men malen har tom konfig. I tillegg skrev `next dev` `AGENTS.md` på nytt av seg selv.
- **En test som aldri kunne feile:** at utviklerdatabasen ikke ble rørt, ble sjekket med `git status`, men `*.db` er gitignored. Den ble erstattet av `e2e/database.spec.ts`. Flere andre tester var smalere enn kravet de skulle sjekke.
- **Liten stasjonsbokstav:** `npm test` feiler fra `c:\…`. README forklarer nå hvordan man kommer rundt det.

Retroen fant også at Verification-delen i speccen for Story 1.2 fortsatt anbefalte `git status`-sjekken. Det er rettet.

**Resultat:** Dommen er *accepted-with-open-items*. Alle akseptkriteriene er oppfylt, og testene er grønne: pytest 32/32, Vitest 15/15 og Playwright 4/4. Epic 1 står på `done`. Jeg bestemte at tre regler skal gjelde videre, og de står nå i `CLAUDE.md`:
- **R1:** ingen innstillinger uten bestilling.
- **R2:** en test teller først når den er sett feile.
- **R3:** kommandoer verifiseres i PowerShell.

Jeg la også inn at `bmad-build` alltid bruker subagenter til å kompilere konteksten og til uavhengig kodegjennomgang.

**Åpne punkter:** Kjøre backtest-spiken på nytt når generatoren i Epic 2 finnes.

**Kilder:**
- [Retro-dokument](../_bmad-output/implementation-artifacts/epic-1-retro-2026-11-18.md)
- Sesjonslogg: [.logs/mathias-ellingsen/986-2026-11-18-13-53-50-retro-epic-1.md](../.logs/mathias-ellingsen/986-2026-11-18-13-53-50-retro-epic-1.md)

## 2026-11-18 — Story 2.1: Generator for syntetisk salgshistorikk med fasit

**Økt:** Bygget Story 2.1 med `/bmad-build` (Claude Code). KI-en kompilerte konteksten for Epic 2 med en subagent og skrev speccen. Etter at jeg godkjente den, implementerte en subagent, og tre uavhengige reviewere gikk gjennom diffen.

**Hva KI-en gjorde:**
- Skrev `testdata/generator.py`. Den bruker bare standardbiblioteket og numpy, har `--seed` (standard 42) og `--mappe`, og skriver `testdata/syntetisk.csv` og `testdata/fasit.json`.
- Modellen er `(nivå + trend·t) · sesongfaktor + støy`. Svaret klemmes til ≥ 0 og rundes til heltall.
- Parameterne trekkes fra faste intervaller per kategori og settes aldri produkt for produkt (SM-C1).
- Laget 21 pytest-tester i `backend/tests/testdata/`. Hver av dem er sett feile med en endring i generatoren før den ble regnet som bevis (R2).

**Valg jeg tok:**
- Produktene heter `P-101` til `P-124`, samme format som i PRD-en og mockupene.
  - P-101–P-115 har trend.
  - P-116–P-117 er flate med mye støy.
  - P-118–P-120 har sesong uten trend.
  - P-121–P-124 har 8, 15, 20 og 26 måneders historikk.
- Beholdt speccen samlet, selv om den var litt over den anbefalte lengden.
- Sjekket testene og generatoren selv før storyen ble satt til `done`.

**Hva gjennomgangen fanget:** 15 funn, og 5 ble rettet.
- **Det viktigste funnet:** ingen test sjekket at tallene i CSV-en faktisk følger trend, sesong og støy i fasiten. Hadde sesongen havnet i feil måned, ville alle testene likevel vært grønne. Nå regner en egen test modellen tilbake fra fasiten.
- **Sammensetningen ble ikke sjekket:** antallet sesongprodukter, flate produkter uten sesong og korte produkter med trend.
- **Avvist (10):** usannsynlige feilsituasjoner, som negativ seed, `python -OO` og dynamiske importer.

Hele triagen står i spesifikasjonen.

**Resultat:** 53 tester grønne i PowerShell. En ny kjøring av generatoren gir byte-identiske filer. Den globale regelen `* text=auto eol=lf` i `.gitattributes` er kontrollert: Git lagrer og sjekker ut testdatafilene uendret, også med `core.autocrlf=true`. De egne `-text`-reglene kommer i Story 2.2.

**Åpne punkter:** Kjøre backtest-spiken på nytt mot det syntetiske datasettet (fra retroen for Epic 1).

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/984-2026-11-18-14-19-29-story-2-1-generator-syntetisk.md](../.logs/mathias-ellingsen/984-2026-11-18-14-19-29-story-2-1-generator-syntetisk.md)
- [Spesifikasjon for Story 2.1](../_bmad-output/implementation-artifacts/spec-2-1-generator-for-syntetisk-salgshistorikk-med-fasit.md)

## 2026-11-18 — Retrotiltak 5: backtest-spiken på nytt mot det syntetiske datasettet

**Økt:** Kjørte backtest-spiken på nytt mot `testdata/syntetisk.csv` med Claude Code. Dette er tiltak 5 fra retroen for Epic 1.

**Hva KI-en gjorde:**
- La til `--csv` i `spikes/backtest_spike.py`. Den gamle spike-modusen er beholdt, så seksjonen fra 2026-11-14 kan fortsatt kjøres på nytt.
- Fulgte oppsettet i beslutningsloggen:
  - 6 opprinnelser, horisont 1 og 80 % intervall.
  - ETS for 30+ mnd, bare baseline for 18–29 mnd og ingen backtest under 18 mnd.
  - Nullgrense og avrunding halvt opp til heltall før WAPE og dekning.
  - Totaler bare over produkter med backtest for begge modellene.
- Sjekket at F7 og F8 kan slå ut (R2). En kopi der hver serie er de første 12 månedene gjentatt, fikk begge til å feile. Kopien lå bare i en midlertidig mappe.

**Valg jeg tok:** Datasettet, seeden, generatoren og intervallnivået ble ikke rørt (SM-C1).

**Resultat:**
- **F7 holder:** total WAPE er 0,106 for ETS og 0,140 for sesongnaiv, over 20 produkter.
- **F8 holder:** ETS-dekningen er 80,8 % (97 av 120).
- ETS taper for 6 av 20 produkter.
- Mistanken fra 2026-11-14 om for smale ETS-intervaller bekreftes ikke.
- Ført inn i [teknisk.md](research/teknisk.md). Retrotiltaket er lukket i `sprint-status.yaml`.

**Åpne punkter:** Ingen.

**Kilder:**
- [teknisk.md: Spike på nytt mot det syntetiske datasettet](research/teknisk.md)
- Sesjonslogg: [.logs/mathias-ellingsen/995-2026-11-14-20-11-22-backtest-spike.md](../.logs/mathias-ellingsen/995-2026-11-14-20-11-22-backtest-spike.md)

## 2026-12-02 — Story 2.2: Støyfritt kontrollprodukt og stort datasett for svartid

**Økt:** Bygget Story 2.2 med `/bmad-build` (Claude Code) 2026-11-18, med speccen, implementasjonen og tre uavhengige reviewere. Speccen ble satt til `done`. Da jeg kjørte `uv run pytest` i PowerShell selv, fikk jeg 3 røde tester. Rettingen ble gjort med `/bmad-build` 2026-12-02.

**Hva KI-en gjorde:**
- Utvidet `testdata/generator.py`:
  - Kontrollproduktet `P-125` har ingen støy og 36 måneder. `testdata/uten_stoy.csv` er ny.
  - `fasit.json` har 6 forventede horisontverdier (2026-11 til 2027-04) under `uten_stoy`.
  - De nye valgene `--produkter`, `--maaneder` og `--ut` lager et stort datasett, med 200 × 36 som standard.
- `syntetisk.csv` er byte-identisk med før.
- `.gitattributes` har fått `-text` for `testdata/*.csv` og `testdata/*.json`, så Git ikke endrer bytes på Windows (NFR-9).
- Testene er utvidet, og hver ny test er sett rød (R2). Reviewen ga 17 funn. 4 ble rettet og 13 avvist.

**Hva jeg fant ved egen kontroll:** Speccen var satt til `done` med tre røde tester i `test_ugyldige_valg_gir_exit_2_uten_filer`, tilfellene med «minst 1» (`TypeError: argument of type 'NoneType' is not iterable`).
- **Årsak:** Når stderr er en pipe, skriver generatoren «må være minst 1» med Windows' ANSI-tegnsett (cp1252). Testen dekoder som UTF-8, så dekodingen feiler og `stderr` blir `None`.
- **Hvorfor KI-en ikke så det:** Skallet i Claude Code arver `PYTHONIOENCODING=utf-8`. Der skriver generatoren UTF-8, og alle testene var grønne. R3 ble fulgt på papiret, men i et skall som ikke er likt mitt.
- **Retting:**
  - Testen starter generatoren med `python -X utf8`, og en ny påstand sier tydelig fra hvis stderr ikke kan dekodes.
  - Tilfellene og påstandene er uendret.
  - Begge endringene er sett røde.
  - 72 tester er grønne i PowerShell, både i Claudes skall uten variabelen og i mitt eget.
- **Ny regel:** R3 i `AGENTS.md` sier nå at `PYTHONIOENCODING` skal fjernes før testene kjøres fra Claude Code.

**Valg jeg tok:**
- Rettingen er i testen og ikke i generatoren.
- Generatoren skriver fortsatt ANSI når stderr sendes til en fil. Det er utsatt i `deferred-work.md`, fordi ingen story har bestilt det (R1).

**Åpne punkter:** Ingen for storyen. Det utsatte punktet står i `deferred-work.md`.

**Kilder:**
- [Spesifikasjon for Story 2.2](../_bmad-output/implementation-artifacts/spec-2-2-stoeyfritt-kontrollprodukt-og-stort-datasett-for-svartid.md)
- [Spesifikasjon for rettingen](../_bmad-output/implementation-artifacts/spec-2-2-utf8-dekoding-av-stderr-i-generatortesten.md)
- Sesjonslogg: [.logs/mathias-ellingsen/983-2026-11-18-14-45-52-story-2-2-kontrollprodukt-og-stort-datasett.md](../.logs/mathias-ellingsen/983-2026-11-18-14-45-52-story-2-2-kontrollprodukt-og-stort-datasett.md)

## 2026-12-02 — Retrospektiv for Epic 2

**Økt:** Kjørte `/bmad-retrospective` (Claude Code) på Epic 2. Jeg ba om vekt på to ting: om reglene R1–R3 fra Epic 1 ble fulgt, og hva Epic 3 må passe på med æ, ø og å i feilmeldinger, CSV-lesing og stderr. KI-en leste speccene, triageloggene, sesjonsloggene og git-historikken, og kjørte generatoren og testene på nytt i PowerShell uten `PYTHONIOENCODING`.

**Hva retroen fant:**
- **R1 og R2 ble fulgt.** Ingen linjer ble lagt til uten bestilling, og hver test har en dokumentert mutasjon som gjorde den rød. «Uavhengige konstanter» i fasittestene er tolket som en egen formel og egne intervallgrenser i testen. Det er godtatt som avvik.
- **R3 slapp en feil gjennom.** Testene ble kjørt i PowerShell, men i skallet til Claude Code, som arver `PYTHONIOENCODING=utf-8`. Der var de grønne. I min egen PowerShell feilet 3. Jeg fant feilen i min egen gjennomgang. R3 er utvidet.
- **Æ, ø og å:** både generatoren og backend skriver «å» som cp1252 (`0xE5`) når stderr går til en fil eller pipe. KI-en gjenskapte det i økten. En `tegnkoding`-test med bare ASCII-data kan aldri bli rød, fordi ASCII også er gyldig UTF-8.

**Resultat:** Dommen er *accepted-with-open-items*. Alle akseptkriteriene er oppfylt, 72 tester er grønne, og ny generering gir byte-identiske filer. Jeg bestemte at det utsatte tegnsettpunktet for generatoren blir stående. I stedet får Epic 3 en tegnsettregel i speccene: meldinger testes ordrett, stoppmeldinger testes i samme prosess (eller med `-X utf8`), og `tegnkoding`-testen bruker ugyldige cp1252-bytes. Senere samme dag bestemte jeg at Story 3.7 skal ha et eksplisitt krav om at backend og generatoren skriver stderr i UTF-8 (`sys.stderr.reconfigure`). Testene leser fortsatt stderr som UTF-8. Beslutningen står i beslutningsloggen, og kravet står i Story 3.7 i `epics.md`.

**Åpne punkter:** Tegnsettregelen for Epic 3. Kravet om UTF-8 i stderr gjennomføres i Story 3.7.

**Kilder:**
- [Retro-dokument](../_bmad-output/implementation-artifacts/epic-2-retro-2026-12-02.md)
- Sesjonslogg: [.logs/mathias-ellingsen/982-2026-12-02-14-47-50-retro-epic-2.md](../.logs/mathias-ellingsen/982-2026-12-02-14-47-50-retro-epic-2.md)

## 2026-12-02 — Story 3.1: CSV-leser med gjenkjenning av skilletegn

**Økt:** Bygget Story 3.1 med `/bmad-build` (Claude Code), med speccen, implementasjonen og tre uavhengige reviewere. Konteksten for Epic 3 ble først kompilert til `epic-3-context.md`. Jeg ba om at tiltak 1 fra retroen for Epic 2 skulle inn i speccen: tegnsettregelen, og en `tegnkoding`-test med cp1252-bytes som ikke er gyldig UTF-8.

**Hva KI-en gjorde:**
- Skrev `domene/csv.py` med `les_csv(bytes) -> LestFil`.
  - Den dekoder med `utf-8-sig` og leser med `csv.reader`.
  - Skilletegnet er det av komma og semikolon som gir flest påkrevde kolonner.
  - Feil i fila som helhet (`tegnkoding`, `skilletegn`, `mangler_kolonne`, `ingen_datarader`) kastes som `FilAvvist`, med meldingene ordrett fra EXPERIENCE.md.
- Skrev typene `Feil`, `LestRad` og `LestFil` i `domene/typer.py`, og `DomeneFeil` og `FilAvvist` i `domene/feil.py`. Leseren validerer ikke radene. Det gjør Story 3.2.
- Fulgte tegnsettregelen:
  - Meldingene står ordrett som tekst i testene.
  - Ingenting kjøres i underprosess.
  - `tegnkoding`-testen bruker `"Kjøttboller".encode("cp1252")` (`0xF8`).
  - BOM-testen har æ, ø og å.
- Hver test er sett rød med en mutasjon (R2).
- Reviewen ga 18 funn. 7 ble rettet og 11 avvist, og ingenting ble utsatt. Den viktigste rettelsen: regelen for tomme linjer fjernet også `,` og `;` inne i cellene. Det gjorde at en datarad som `;;` i en kommafil ble hoppet over stille, i strid med AD-15. Nå hoppes en datarad bare over når alle cellene er tomme.

**Valg jeg tok:**
- Beholdt hele speccen (omtrent 2 100 tokens) selv om den var over grensen på 1 600, fordi tegnsettregelen og den ordrette meldingslisten er krav.
- En tom fil (0 byte, bare BOM eller bare tomme linjer) gir `mangler_kolonne` for alle tre kolonnene og så `ingen_datarader`, ikke `skilletegn`, fordi det er lettere å forstå for Kari. En overskrift uten treff gir fortsatt `skilletegn` (AD-15).
- Godkjente KI-ens andre valg: overskriften er første linje som ikke er tom, `mangler_kolonne` og `ingen_datarader` kan komme sammen, og ved like kolonnenavn gjelder det første.

**Hva jeg fant ved egen kontroll:** En test var rød hos meg midt i implementeringen. Det var ikke en feil i koden. Testen ble skrevet om etter gjennomgangen, og jeg kjørte den mens den var i endring. Da jeg kjørte testene selv etterpå, fikk jeg 101 passed i PowerShell.

**Åpne punkter:** Tegnsettregelen skal også inn i speccene for 3.2, 3.4, 3.5 og 3.7.

**Kilder:**
- [Spesifikasjon for Story 3.1](../_bmad-output/implementation-artifacts/spec-3-1-csv-leser-med-gjenkjenning-av-skilletegn.md)
- [Kontekst for Epic 3](../_bmad-output/implementation-artifacts/epic-3-context.md)
- Sesjonslogg: [.logs/mathias-ellingsen/981-2026-12-02-15-06-40-story-3-1-csv-leser.md](../.logs/mathias-ellingsen/981-2026-12-02-15-06-40-story-3-1-csv-leser.md)

## 2026-12-02 — Story 3.2: Validering av rader med fullstendig feilliste

**Økt:** Bygget Story 3.2 med `/bmad-build` (Claude Code), med spec, implementasjon og tre uavhengige reviewere. Jeg ba om at tiltak 1 fra retroen for Epic 2 (tegnsettregelen) skulle inn i speccen. Ved godkjenningen la jeg til to krav: tester for `12,5` som `antall` i både en komma- og en semikolonfil, og en rad i beslutningsloggen for beslutning B.

**Hva KI-en gjorde:**
- Skrev `domene/validering.py`. `valider(bytes) -> LestFil` sjekker hver rad for `tom_celle`, `antall_felt`, `maaned_format`, `antall_ugyldig` og `duplikat`, og kaster `FilAvvist` med alle feilene. `avvist_rapport` bygger en `avvist`-rapport.
- La til Pydantic-modellen `Valideringsrapport` (AD-8) og radkodene i `domene/typer.py`.
- Skilte ut `les_csv_med_filfeil` i `domene/csv.py` for beslutning B. `les_csv` virker som før.
- Formatet sjekkes bare med regex (`re.fullmatch` med `re.ASCII`), så sifre fra andre skriftsystemer i `maaned` avvises. Duplikater sammenlignes som tekst, så `"001"` og `"1"` er ulike produkter.
- Fulgte tegnsettregelen. Meldingene står ordrett i testene, ingenting kjøres i underprosess, og duplikattestene bruker `Kjøttboller`.
- `12,5` gir `antall_ugyldig` i en semikolonfil og `antall_felt` i en kommafil, med hver sin test.

**Sorteringen av feilene etter R2:** Speccen sa at feilene skulle sorteres stabilt på radnummer og kode. Ved mutasjonstesten fjernet KI-en sorteringen, og ingen test ble rød. Grunnen er at radene allerede gås gjennom i rekkefølge, og at sjekkene i hver rad legges til i rekkefølgen fra AD-15, med duplikat sist. Sorteringen var altså kode som aldri kunne slå ut, og R2 kan ikke bevise den. Den kunne også kaste `ValueError` hvis en feil i fila som helhet havnet i lista. Reviewen bekreftet dette, og sorteringen og `RADKODER` ble fjernet. Rekkefølgen er nå bestemt av hvordan lista bygges, og en kommentar i koden sier det. Testene for fast rekkefølge (flere feil i én rad, UJ-2 og fila med flere feil) sammenligner med lister skrevet ordrett. De blir røde hvis rekkefølgen på sjekkene byttes. Det samme gjaldt flagget `sjekk_duplikat`, som også ble fjernet.

**Valg jeg tok:**
- **Beslutning B:** når en påkrevd kolonne mangler, listes `mangler_kolonne` først og så radfeilene for kolonnene som finnes, slik at Kari ser alt på én gang. Beslutningen er ført i beslutningsloggen.
- Beholdt hele speccen (omtrent 2 100 tokens). Den har ett mål.

**Review:** 15 funn. 8 ble rettet: død kode fjernet, og fem nye tester (tom `produkt_id` i duplikatsjekken, `skilletegn` gjennom `valider`, manglende `produkt_id`-kolonne, `LestFil` og `mangler` mot verdier skrevet i testen). 6 ble avvist med begrunnelse, og 1 ble utsatt.

**Hva jeg fant ved egen kontroll:** Jeg kjørte testene selv i PowerShell og fikk 127 passed.

**Åpne punkter:**
- Regexene i AD-15 godtar `antall` med vilkårlig mange sifre og året `0000`, og store tall kan flyte over i SQLite. Punktet er utsatt i `deferred-work.md` og må avgjøres i 3.3 eller 3.4.
- Tegnsettregelen skal fortsatt inn i speccene for 3.4, 3.5 og 3.7.

**Kilder:**
- [Spesifikasjon for Story 3.2](../_bmad-output/implementation-artifacts/spec-3-2-validering-av-rader-med-fullstendig-feilliste.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/980-2026-12-02-15-23-20-story-3-2-validering-av-rader.md](../.logs/mathias-ellingsen/980-2026-12-02-15-23-20-story-3-2-validering-av-rader.md)

## 2026-12-02 — Story 3.3: Utfylling, historikknivå og godkjent rapport

**Økt:** Bygget Story 3.3 med `/bmad-build` (Claude Code): spec, implementasjon og tre uavhengige reviewere. Speccen var på omtrent 2000 tokens, og jeg valgte å beholde den hel, fordi storyen har ett mål. Ved godkjenningen la jeg til et krav: en test gjennom pipelinen som viser at historikklengden teller med begge endepunktene (PRD §11.2). 2025-11 til 2026-10 gir 12 måneder og `sesongnaiv`, og 2025-12 til 2026-10 gir 11 og `ingen`.

**Hva KI-en gjorde:**
- Skrev fire nye moduler i `domene/`:
  - `utfylling.py` fyller manglende måneder med 0 frem til siste måned i datasettet. Hvert produkt med utfylte måneder gir én advarsel, med «måned» eller «måneder».
  - `nivaa.py` er eneste kilde for grensene 12, 18, 24 og 30 og setter nivå, prognosemodell og backtest-nivå etter AD-6.
  - `rangering.py` setter rang med flaggede først, så etter `produkt_id` som tekst (`"P-10"` før `"P-9"`).
  - `pipeline.py::kjoer` returnerer en `avvist`-rapport eller et `Kjoreresultat` med status `godkjent`.
- La til `Salg`, `Produkt`, `Kjoreresultat`, `Sammendrag` og nivåtypene i `domene/typer.py`.
- Regner månedene som ett heltall (`aar * 12 + maaned - 1`), så både lengden og utfyllingen er enkel aritmetikk uten `datetime`.
- Skrev fasiten for `syntetisk.csv` som literaler: 24 produkter, `per_nivaa` {1, 2, 21} og 3 med kort historikk.

**Valg KI-en tok, som jeg godtok:** `sammendrag` beholder formen `{total_wape: {sesongnaiv, ets}, …}`, og bare verdiene per modell er `null` når ingen produkter kan sammenlignes. Grensene ligger i `nivaa.py`, ikke i `konstanter.py`, fordi AD-6 krever én modul.

**Review:** 16 funn. 4 ble rettet: en test for et produkt som bare er flagget fordi ETS taper, `match=` i WAPE-testen, og docstringene for `kjoer`, `Produkt` og `Sammendrag`. 12 ble avvist med begrunnelse, de fleste fordi tilstanden ikke kan nås fra pipelinen.

**Funn som førte til en beslutning:** Edge Case Hunter viste at `antall` med over 4300 sifre gjør at `int()` i `fyll_ut` kaster `ValueError`, så pipelinen krasjer i stedet for å avvise fila. Dette hørte til det utsatte punktet fra 3.2 om at regexene i AD-15 ikke har noen grense. Jeg bestemte at `antall` har høyst 9 sifre og at året må være 1900 eller senere. Begge gir en vanlig radfeil med radnummer og norsk melding. Beslutningen er ført i beslutningsloggen og implementeres i Story 3.4.

**Hva jeg fant ved egen kontroll:** Jeg kjørte testene selv i PowerShell og fikk 154 passed.

**Åpne punkter:**
- Grensen på 9 sifre og år fra 1900 skal implementeres i Story 3.4.
- Tegnsettregelen skal fortsatt inn i speccene for 3.4, 3.5 og 3.7.

**Kilder:**
- [Spesifikasjon for Story 3.3](../_bmad-output/implementation-artifacts/spec-3-3-utfylling-historikknivaa-og-godkjent-rapport.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/979-2026-12-02-15-39-23-story-3-3-utfylling-og-historikknivaa.md](../.logs/mathias-ellingsen/979-2026-12-02-15-39-23-story-3-3-utfylling-og-historikknivaa.md)
## 2026-12-03 — Story 3.4: Opplasting gjennom API-et med lagring i én transaksjon

**Økt:** Bygget Story 3.4 med `/bmad-build` (Claude Code). Speccen var godkjent i en tidligere økt, så arbeidet startet med implementasjonen. En subagent implementerte, og tre uavhengige reviewere gikk gjennom diffen. Ved godkjenningen la jeg til to krav:
- Alle feilsvar skal være på norsk slik AD-9 sier: `{rapport}` på opplastingen og `{detail}` på de andre rutene.
- En test per tilfelle (`kjoring` og `uventet`) skal vise at `datasett`, `salg` og `produkt` er tomme etter svaret.

**Hva KI-en gjorde:**
- La inn de to radreglene fra beslutningen 2026-12-02 i `domene/validering.py`: høyst 9 sifre i `antall` og år fra 1900 i `maaned`. 5000 sifre gir nå en radfeil i stedet for krasj i `fyll_ut`.
- La til tabellene `datasett`, `salg` og `produkt` og økte `SKJEMAVERSJON` til 2.
- Skrev `db/innlasting.py::last_inn_datasett`. Den kjører pipelinen i trådpool og skriver alt i én transaksjon. `KjoringFeil` og NaN/inf gir `kjoring`, andre unntak gir `uventet`, og begge logges med stakk til stdout.
- La til `POST /api/datasets` med 201, 422 og 500, og norske håndterere for `RequestValidationError` og uventede unntak i `api/feil.py`.
- Testet at bare `db/innlasting.py` lager modellobjekter, med et AST-søk i `backend/src`.
- Viste at hver ny AC-test kunne bli rød, med 16 mutasjoner (R2).

**Valg KI-en tok, som jeg godtok:**
- En `HTTPException` fra Starlette på opplastingen (for eksempel «Missing boundary in multipart.») gir også `{rapport}` med `ugyldig_forespoersel`, ellers ville engelsk tekst sluppet ut.
- 422 på andre ruter har meldingen «Forespørselen har ugyldige verdier.».
- `kjoring` logges også med stakk.

**Review:** 17 funn. 5 ble rettet:
- alle kolonnene i `produkt` leses tilbake fra SQLite og sammenlignes med literaler
- en test for `utfylt = 1` gjennom opplastingen
- NaN-vakten er testet på alle fire totalene
- `caplog`-sjekk for `kjoring` og for håndtereren av uventede unntak
- stien er definert ett sted

12 ble avvist med begrunnelse, blant annet fordi Starlette bare kaster 400 ved multipart-feil, og fordi loggingen viste seg å gå til stdout også ved vanlig oppstart.

**Avvik fra arkitekturen:** `POST /api/datasets` gir 400 og ikke 422 når fila mangler, fordi manglende fil er en klientfeil og 422 allerede betyr `avvist`. Avviket er ført i beslutningsloggen, og AD-9 skal oppdateres gjennom riktig BMAD-workflow.

**Funn som førte til en beslutning:** Reviewen viste at opplastingen leser hele fila uten noen grense. Jeg bestemte at filer over 10 MB skal avvises med en norsk melding i `{rapport}`. KI-en fant at proxyen i Next har en standardgrense på nøyaktig 10 MB og avkorter større kropper uten feil. Grensen i proxyen må derfor settes høyere, ellers ville Kari fått `ugyldig_forespoersel` i stedet for meldingen om filstørrelse. Beslutningen er ført i beslutningsloggen, og kravet står i Story 3.5 i `epics.md`.

**Hva jeg fant ved egen kontroll:** Jeg kjørte testene selv og fikk 195 passed. Etter at jeg startet backend, ble det opprettet en ny database med skjemaversjon 2.

**Åpne punkter:**
- AD-9 i ARCHITECTURE-SPINE.md skal oppdateres med 400 gjennom `bmad-correct-course` eller `bmad-architecture`.
- Grensen på 10 MB implementeres i Story 3.5.

**Kilder:**
- [Spesifikasjon for Story 3.4](../_bmad-output/implementation-artifacts/spec-3-4-opplasting-gjennom-api-et-med-lagring-i-en-transaksjon.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/978-2026-12-03-09-22-31-story-3-4-opplasting.md](../.logs/mathias-ellingsen/978-2026-12-03-09-22-31-story-3-4-opplasting.md)

## 2026-12-03 — Story 3.5: Én opplasting om gangen og serverfrist

**Økt:** Bygget Story 3.5 med `/bmad-build` (Claude Code). En subagent kompilerte konteksten for Epic 3 på nytt, en annen implementerte, og tre uavhengige reviewere gikk gjennom diffen. Jeg ba på forhånd om at tegnsettregelen fra retroen for Epic 2 og grensen på 10 MB med `proxyClientMaxBodySize` ble tatt med. I planleggingen avgjorde jeg tre spørsmål:
- En fil over 10 MB gir status `avvist`, HTTP 413 og den nye koden `fil_for_stor`.
- Serverfristen har en egen melding: «Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret.»
- Proxygrensen er 11 MB, og Story 6.2 skal sjekke filstørrelsen i frontend før opplasting.

Ved godkjenningen la jeg til to krav med egne tester: helse og GET skal svare mens en opplasting kjører, og låsen skal slippes etter alle fem utfallene.

**Hva KI-en gjorde:**
- La en `asyncio.Lock` i `app.state` og en frist som kan sendes inn til `lag_app`, slik at testene kan bruke 0,2 s uten miljøvariabler.
- Skrev om `last_inn_datasett`: den svarer straks `opptatt` hvis låsen er tatt, og venter på pipelinen med `asyncio.wait`. Ved tidsavbrudd forkastes resultatet. Låsen holdes til tråden er ferdig, og et sent unntak logges med stakk.
- Ruten leser høyst 10 MB + 1 byte og gir 413 før låsen tas.
- Satte `proxyClientMaxBodySize` i `next.config.ts` og la til Playwright-tester gjennom proxyen: nøyaktig 10 MB gir 201, og én byte mer gir 413 med meldingen ordrett.
- Viste at hver ny AC-test kunne bli rød, med mutasjoner av koden og av proxygrensen (R2).

**Valg KI-en tok, som jeg godtok:**
- Låsen ligger i `app.state` og ikke i en modulvariabel, fordi pytest-asyncio gir hver test sin egen event-loop.
- `asyncio.wait` i stedet for `wait_for` med `shield`, fordi den aldri avbryter oppgaven, og fordi en `TimeoutError` fra pipelinen ikke kan forveksles med fristen.

**Review:** 18 funn fra tre lag. 4 ble rettet:
- en test der ruten avbrytes mens pipelinen kjører
- en Playwright-test for nøyaktig 10 MB gjennom proxyen
- avviket fra AD-8 er ført i beslutningsloggen
- testlinjen i Story 6.2 sjekker også at valgt datasett beholdes

Resten ble avvist med begrunnelse i speccen.

**Funn som førte til en beslutning:**
- Blind Hunter viste at Kari etter et tidsavbrudd får «En annen opplasting pågår allerede», selv om det bare er hennes egen forkastede kjøring som går. Jeg endret 409-meldingen til «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.». Testen ble endret først og var rød mot den gamle koden.
- Reviewen viste at Starlette spooler hele kroppen til disk før ruten leser den. Jeg godtok det, fordi backend bare lytter på 127.0.0.1.
- Begge tekstene for tidsavbrudd beholdes: backend-meldingen ved serverfristen og EXPERIENCE-teksten bare når klientens grense på 120 s slår inn. Story 6.3 er rettet slik at de skilles.

Alle tre beslutningene er ført i beslutningsloggen eller i `epics.md`.

**Hva jeg fant ved egen kontroll:** Jeg kjørte testene selv, og de var grønne.

**Åpne punkter:**
- AD-8 og AD-9 i ARCHITECTURE-SPINE.md oppdateres samlet med `bmad-correct-course` etter Epic 3. Det gjelder 400 fra Story 3.4, og 413 og `avvist` fra skallet i Story 3.5.
- 409-teksten i EXPERIENCE.md må oppdateres gjennom riktig workflow.

**Kilder:**
- [Spesifikasjon for Story 3.5](../_bmad-output/implementation-artifacts/spec-3-5-en-opplasting-om-gangen-og-serverfrist.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/977-2026-12-03-10-12-24-story-3-5-laas-frist-og-filstoerrelse.md](../.logs/mathias-ellingsen/977-2026-12-03-10-12-24-story-3-5-laas-frist-og-filstoerrelse.md)

## 2026-12-03 — Story 3.6: Lese-endepunkter og gjenåpning etter omstart

**Økt:** Bygget Story 3.6 med `/bmad-build` (Claude Code). En subagent kompilerte konteksten for Epic 3 på nytt, fordi `epics.md` var endret etter den. En annen subagent implementerte, og tre uavhengige reviewere gikk gjennom diffen. Speccen ble på om lag 2000 tokens, og jeg valgte å beholde den hel fordi storyen har ett mål. Ved godkjenningen krevde jeg at speccen dekket fire ting, hver med egen test:
- `produkt_id` med spesialtegn som `/` virker i URL-en
- ukjent datasett eller produkt gir norsk 404
- F11 testes ved å starte appen på nytt mot samme databasefil
- produktlisten er sortert på `rang`

Jeg ba også om en kort merknad i README om at backend-testene må kjøres fra `backend/`.

**Hva KI-en gjorde:**
- La lesefunksjonene i en ny `db/lesing.py`. De bruker bare `select`, kjører aldri pipelinen og tar aldri låsen.
- La svarmodellene etter AD-9 i `api/skjema.py`. `opplastet` sendes som ISO 8601 med `Z`. Detaljen har foreløpig `prognose: []`, `scenariototal: null` og `backtest` med `null` for begge modellene, til Epic 4 og 5 fyller dem.
- La fire GET-ruter i `api/datasett.py`, med 404 «Fant ikke datasettet.» og «Fant ikke produktet.».
- Skrev testene i to nye filer, `test_lesing.py` og `test_gjenaapning.py`. Hver ny test ble sett rød mot en mutasjon (R2).
- Endret en eksisterende test som ventet 405 på `GET /api/datasets`, fordi ruten nå finnes. Den bruker `DELETE` i stedet.
- Prøvde i PowerShell hva som skjer fra rotmappa før README-merknaden ble skrevet (R3).

**Valg KI-en tok, som jeg godtok:**
- En `id` som ikke er et heltall, gir som før 422 `{detail}` fra den felles håndtereren.
- Frontend viser sin egen tekst ved 404, så backend-tekstene er korte og faste.

**Review:** 16 funn fra tre lag, samlet i 12 punkter. 3 ble rettet:
- En `id` utenfor SQLites heltallsområde ga 500 i stedet for 404. Det ble reprodusert før rettingen.
- `opplastet` manglet brøkdelen når mikrosekundene var 0. Nå har den alltid seks siffer.
- Produktdetaljen var bare verdisjekket for P-121, der en hardkodet `null` ville gitt riktig svar. Nå testes også P-101, og verdier satt med `sqlite3` (`dommer`, `flagg_ets_taper`, `liste_wape`) må komme uendret ut.

Resten ble avvist med begrunnelse i speccen. Ingenting ble utsatt.

**Funn som førte til en beslutning:** Testene sender `%2F` rett til backend, ikke gjennom Next-proxyen. Jeg la inn et akseptkriterium og en Playwright-test i Story 6.4 i `epics.md`: `produkt_id` med `%2F`, mellomrom og æøå skal virke gjennom proxyen.

**Hva jeg fant ved egen kontroll:** Jeg kjørte testene selv: 252 passed.

**Åpne punkter:** Ingen nye. AD-8 og AD-9 i ARCHITECTURE-SPINE.md og 409-teksten i EXPERIENCE.md venter fortsatt på `bmad-correct-course` etter Epic 3.

**Kilder:**
- [Spesifikasjon for Story 3.6](../_bmad-output/implementation-artifacts/spec-3-6-lese-endepunkter-og-gjenaapning-etter-omstart.md)
- Sesjonslogg: [.logs/mathias-ellingsen/976-2026-12-03-10-40-34-story-3-6-lese-endepunkter.md](../.logs/mathias-ellingsen/976-2026-12-03-10-40-34-story-3-6-lese-endepunkter.md)

## 2026-12-05 — Story 3.7: Syntetisk datasett ved første oppstart

**Økt:** Bygget Story 3.7 med `/bmad-build` (Claude Code) 2026-12-03 og satte den til `done` 2026-12-05. En subagent kompilerte konteksten for Epic 3 på nytt, fordi `epics.md` var endret etter den. En annen subagent implementerte, og tre uavhengige reviewere gikk gjennom diffen. Ved godkjenningen av speccen gjorde jeg tre valg:
- seedingen har to stoppmeldinger, én for manglende fil og én for et datasett som blir avvist eller feiler
- speccen beholdes hel, selv om den er over 1600 tokens
- en egen test skal vise at en ny oppstart mot en database med data ikke laster inn datasettet på nytt, med antall rader og `id`-er lest med `sqlite3` før og etter

**Hva KI-en gjorde:**
- La `seed_if_empty` og `SeedFeil` i `oppstart.py`. Rekkefølgen er versjonsvakt, `create_all` og så seed. Seedingen går gjennom `last_inn_datasett` med `vent=True` på den samme låsen som opplastingen.
- La til `SEED_STI` i `konstanter.py` og `seed_sti` i `lag_app`. Tester som trenger tom database, sender `seed_sti=None`.
- La `sys.stderr.reconfigure(encoding="utf-8")` først i `main()` i både `python -m prognos` og `testdata/generator.py`, slik beslutningsloggen bestilte 2026-12-02.
- Skrev `tests/api/test_seed.py` med 9 tester og `tests/test_stderr.py`, som kjører begge programmene uten `-X utf8` og uten `PYTHONIOENCODING`/`PYTHONUTF8`. Hver ny test ble sett rød mot en mutasjon (R2), 12 mutasjoner i alt.
- La én setning om automatisk innlasting i README, med en test som sjekker den.
- Kjørte testene i PowerShell uten `PYTHONIOENCODING` (R3).

**Valg KI-en tok, som jeg godtok:**
- Sjekken for tom database ligger før låsen. Uvicorn tar ikke imot forespørsler før oppstarten er ferdig, så det kan ikke gi to datasett.
- `app.state.seed_sti` ble lagt til, slik at testen for `__main__` kan se hvilken seedfil appen får. Det sto ikke i Code Map og ble derfor tatt med i reviewen (R1).

**Review:** 13 punkter fra tre lag. 2 ble rettet:
- En seedsti som er en mappe, ga rå `PermissionError` på Windows. Nå fanges `OSError`, og en ny test var rød med den gamle fangsten.
- Seedingen brukte standardfristen i stedet for fristen appen får. Nå sender lifespan `app.state.serverfrist_s`.

1 ble utsatt, og 10 ble avvist med begrunnelse i speccen.

**Funn som førte til en beslutning:** Loggmeldingene fra backend går til stdout, som fortsatt skrives i cp1252 når den går til en pipe på Windows. Beslutningen fra 2026-12-02 gjaldt bare stderr. Jeg bestemte at backend også skal skrive stdout i UTF-8, og bestilte det som en del av oppryddingen etter Epic 3. Beslutningen er ført i beslutningsloggen.

**Hva jeg fant ved egen kontroll:** Jeg kjørte testene selv (264 passed) og så at backend laster inn det syntetiske datasettet ved oppstart.

**Annet:** Tiltaket `epic-2-retro-item-6` om tegnsettregelen er satt til `done`, fordi alle de fem speccene (3.1, 3.2, 3.4, 3.5 og 3.7) nå følger regelen.

**Åpne punkter:**
- UTF-8 i stdout bygges i oppryddingen etter Epic 3, med egen spec.
- AD-8 og AD-9 i ARCHITECTURE-SPINE.md og 409-teksten i EXPERIENCE.md venter fortsatt på `bmad-correct-course` etter Epic 3.

**Kilder:**
- [Spesifikasjon for Story 3.7](../_bmad-output/implementation-artifacts/spec-3-7-syntetisk-datasett-ved-foerste-oppstart.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/975-2026-12-03-10-58-29-story-3-7-seed-og-utf8-stderr.md](../.logs/mathias-ellingsen/975-2026-12-03-10-58-29-story-3-7-seed-og-utf8-stderr.md)

## 2026-12-05 — Retrospektiv for Epic 3

**Økt:** Kjørte `/bmad-retrospective` (Claude Code) på Epic 3. Jeg ba om en kort retro med vekt på avvikene fra arkitekturen (400, 413 og 409-teksten), lærdommen om å kjøre testene fra backend-mappa og kravet om UTF-8 i stdout. Epic 3 skulle ikke settes til `done` ennå. KI-en leste speccene, beslutningsloggen, `deferred-work.md`, sesjonsloggene og `issues.md`, og kjørte testene i PowerShell uten `PYTHONIOENCODING`.

**Hva retroen fant:**
- **Tre avvik fra arkitekturen**, alle bestemt av meg og ført i beslutningsloggen: 400 for `ugyldig_forespoersel` og 413 for `fil_for_stor` (ingen av dem står i AD-9, og etter AD-8 bygger bare kjernen `avvist`), og ny 409-tekst som erstatter teksten i EXPERIENCE.md. Planleggingsdokumentene er ikke oppdatert ennå.
- **409-teksten** ble endret etter at reviewen hadde avvist funnet fordi teksten sto i den låste delen av speccen. Lærdommen er at reviewen bør legge slike funn fram for meg i stedet for å avvise dem.
- **Testene fra rotmappa:** uten miljø stopper `uv run pytest`. Med miljøet aktivert kjører den uten innstillingene i `backend/pyproject.toml`, og mange tester feiler uten at det er feil i koden. README har fått en merknad, men `AGENTS.md` sier ikke noe om det.
- **UTF-8 i stdout:** Epic 2 bestilte bare stderr, så stdout kom tilbake som et nytt funn i Story 3.7. Når et tegnsettkrav bestilles, bør det gjelde alle strømmene.

**Resultat:** Dommen er *accepted-with-open-items*. Alle sju storyene er `done`, og 264 tester er grønne. Tre tiltak: én `bmad-correct-course` for AD-8, AD-9 og EXPERIENCE.md, en egen spec for UTF-8 i stdout, og et forslag om å skrive inn i `AGENTS.md` at backend-testene kjøres fra `backend/`. Epic 3 står fortsatt som `in-progress`.

**Åpne punkter:** De tre tiltakene. Når Epic 3 skal settes til `done`.

**Kilder:**
- [Retro-dokument](../_bmad-output/implementation-artifacts/epic-3-retro-2026-12-05.md)
- Sesjonslogg: [.logs/mathias-ellingsen/974-2026-12-05-15-26-22-retro-epic-3.md](../.logs/mathias-ellingsen/974-2026-12-05-15-26-22-retro-epic-3.md)

## 2026-12-05 — UTF-8 i stdout i backend (opprydding etter Epic 3)

**Økt:** Kjørte `/bmad-build` (Claude Code) på tiltak 2 fra retroen for Epic 3: backend skal skrive stdout i UTF-8, slik beslutningsloggen 2026-12-05 sier. Testen skal kjøre uten `-X utf8` og uten `PYTHONIOENCODING`, og den skal være sett feile først (R2).

**Hva KI-en gjorde:** Skrev testen først og kjørte den før kodeendringen. Den feilet med byte `0xE5` for «å». Deretter la den inn `sys.stdout.reconfigure(encoding="utf-8")` i `__main__.main`, og da ble testen grønn. Reviewen ga 9 funn, og ett ble rettet: kommentaren i koden forklarer nå at loggoppsettet skriver til den samme stdout-strømmen. Resten ble avvist med begrunnelse i speccen.

**Resultat:** Jeg kjørte selv testene, 265 bestått. Tiltaket er `done` i `sprint-status.yaml`, og punktene i `deferred-work.md` og `issues.md` er lukket.

**Åpne punkter:** Ingen fra denne økten.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-epic-3-utf8-i-stdout-i-backend.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/972-2026-12-05-16-06-34-utf8-i-stdout-i-backend.md](../.logs/mathias-ellingsen/972-2026-12-05-16-06-34-utf8-i-stdout-i-backend.md)

## 2026-12-05 — Story 4.1: Prognose per produkt med nullgrense og heltallsavrunding

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 4.1. Før storyen ba jeg om en regel i `AGENTS.md`: krav om tegnsett gjelder alle strømmene en prosess skriver til, både stdout og stderr. Jeg ba også om en sjekk av om `testdata/generator.py` skriver til stdout. Det gjør den bare ved `--help`, og den teksten er ren ASCII. Jeg godkjente speccen med seks krav. Viktigst var at testene skal sammenligne med faste tall bestemt på forhånd, ikke med modellens egen output (R2). Etterpå gikk jeg gjennom endringen med `/bmad-walkthrough`.

**Hva KI-en gjorde:** Laget `domene/avrunding.py` (`rund_ikke_negativ`) og `domene/modeller.py` (`lag_prognose`), med ett statsforecast-kall per modell. Etter kallet sjekkes resultatet i fast rekkefølge: endelighet, så avrunding, så P10 ≤ P50 ≤ P90, så horisont. Tre uavhengige reviewere ga 14 funn:
- **Rettet:** 5. Det viktigste var at ingen test sjekket at ETS bruker sesonglengde 12, så en ETS uten sesong ville passert alle testene.
- **Utsatt:** 1, feilkoden for unntak fra statsforecast.
- **Avvist:** 8, med begrunnelse i speccen.

**Forhåndssjekk av ETS:** ETS kan ikke regnes for hånd, så testene i 4.1 binder bare kallet og reglene for resultatet, ikke kvaliteten. Jeg spurte derfor hvordan vi vet at ETS-prognosene er gode. KI-en kjørte prognosen på det støyfrie produktet P-125 i `testdata/uten_stoy.csv` og sammenlignet P50 med `fasit.json`. Det største avviket var 0,24 % (2027-01: 131 mot 130,68), langt under grensen på 5 %. 5 %-testen hører til Story 4.2 og blir der. Forbehold:
- Bare ett produkt uten støy er sjekket. Støyete og korte serier er ikke vurdert.
- Om 80 %-intervallet har riktig bredde, vurderes først med dekningen i backtesten i Epic 5.
- Alt er syntetiske data.

**Avgjørelser fra walkthrough-en:**
- **Hull i serien:** `lag_prognose` gir `KjoringFeil` hvis serien til et produkt har hull, en måned to ganger eller ikke slutter i siste måned. Før stod det bare i docstringen.
- **NaN og inf:** `rund_ikke_negativ` gir selv `KjoringFeil` ved NaN eller inf, i stedet for et stort negativt tall uten feil. Det er en presisering av AD-5 i beslutningsloggen.
- **Feilkode:** Et unntak fra statsforecast skal gi koden `kjoring` med stakken logget. Det bygges i Story 4.3, og det står i beslutningsloggen og i Story 4.3 i `epics.md`.
- **Reproduserbarhet:** Små avvik mellom maskiner godtas. De kan bare merkes når en ETS-verdi ligger nær en ,5-grense. Forbeholdet står i `docs/research/teknisk.md`.
- **Prognosemaaned:** Typen beholdes som den er.

De sju nye testene for avgjørelsene var røde før kodeendringen (R2).

**Resultat:** KI-en kjørte 304 tester grønt i PowerShell uten `PYTHONIOENCODING`, og jeg kjørte testene selv fra `backend/` med alle grønne. Story 4.1 er `done` i `sprint-status.yaml`.

**Åpne punkter:** `kjoring` for unntak fra statsforecast bygges i Story 4.3. AD-5 i ARCHITECTURE-SPINE.md må oppdateres gjennom riktig BMAD-workflow.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-4-1-prognose-per-produkt-med-nullgrense-og-heltallsavrunding.md)
- [Beslutningsloggen](research/research-plan.md)
- [Teknisk research: reproduserbarhet](research/teknisk.md)
- Sesjonslogg: [.logs/mathias-ellingsen/970-2026-12-05-16-57-00-story-4-1-prognose-per-produkt.md](../.logs/mathias-ellingsen/970-2026-12-05-16-57-00-story-4-1-prognose-per-produkt.md)

## 2026-12-05 — Story 4.2: Scenarioer, scenariototaler og kontroll mot fasiten

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 4.2. Epic-konteksten var eldre enn `epics.md`, så en subagent kompilerte den på nytt. Speccen ble på omtrent 1850 tokens, over grensen på 1600. Jeg valgte å beholde hele, fordi 5 %-testen etter walkthrough-en av 4.1 skal være i 4.2. Speccen hadde ingen åpne spørsmål, og jeg godkjente den uten endringer. Jeg kjørte ingen walkthrough av denne storyen.

**Hva KI-en gjorde:** Laget `domene/scenario.py` med `lag_scenarioer` og `lag_alle_scenarioer`. Pessimistisk = P10, Forventet = P50 og Optimistisk = P90 i hver måned. Scenariototalen er summen av de avrundede heltallene, og `ingen`-produkter får `None` i alle tre totalene. En vakt gir `KjoringFeil` ved feil antall måneder eller brudd på P10 ≤ P50 ≤ P90. Testene:
- **NFR-5:** en håndskrevet prognose i `backend/tests/fasit/` med håndregnede totaler (46, 73 og 105).
- **FR-24:** 5 %-testen på `uten_stoy.csv` mot `fasit.json`. Største avvik for ETS-P50 var 0,24 %. Med sesongnaiv ville avviket vært 17–19 %, så testen kan slå ut.
- **R2:** hver av 8 kodemutasjoner ga minst én rød test.

Tre uavhengige reviewere ga 14 funn:
- **Rettet:** 1. Integrasjonstesten på `syntetisk.csv` sjekket ikke totalene, så ombyttede totaler ville passert.
- **Avvist:** 13, med begrunnelse i speccen. De fleste var vakter mot input som `lag_prognose` aldri gir.

**Resultat:** KI-en kjørte 318 tester grønt i PowerShell uten `PYTHONIOENCODING`, og jeg kjørte testene selv fra `backend/` med 318 bestått. Story 4.2 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen fra denne økten. Koblingen til pipelinen, databasen og API-et kommer i Story 4.3.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-4-2-scenarioer-scenariototaler-og-kontroll-mot-fasiten.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/969-2026-12-05-17-21-50-story-4-2-scenarioer.md](../.logs/mathias-ellingsen/969-2026-12-05-17-21-50-story-4-2-scenarioer.md)

## 2026-12-05 — Story 4.3: Prognose og scenarioer i opplastingen og i API-et

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 4.3 og minnet om kravet i `epics.md`: et unntak fra modellkallet gir koden `kjoring`, og hele stakken logges. Speccen ble på omtrent 2600 tokens. Jeg valgte å beholde den samlet, fordi skjema, lagring og API hører til samme mål. Ved godkjenningen ba jeg om egne tester for F11 (prognose og scenariototaler er like etter omstart) og for produkter med under 12 måneders historikk (`prognose: []`, `null` i scenariototalene og ingen feil).

**Hva KI-en gjorde:**
- **Pipelinen:** `pipeline.kjoer` kjører prognose og scenarioer etter klassifiseringen.
- **Databasen:** `SKJEMAVERSJON` er 3. Den nye tabellen `prognose` har heltallene P10, P50 og P90, og `produkt` har fått `scenario_p10`, `scenario_p50` og `scenario_p90`, som kan være NULL. Alt skrives i samme transaksjon som før.
- **API-et:** produktdetaljen viser de lagrede heltallene uendret.
- **Unntak fra statsforecast:** både modelloppsettet og `forecast`-kallet er pakket inn, så et unntak blir `KjoringFeil` med det opprinnelige unntaket som årsak.
- **Spiontesten:** en spion på `StatsForecast.forecast` som kaster, gir 500 med `kjoring`, stakken i loggen og ingen rader i noen tabell. Den var rød med `uventet` før innpakningen (R2).

Også de andre AC-testene var sett røde, blant annet F11 med prognosen bare i minnet og `ingen` med `None` lagret som 0. Tre uavhengige reviewere ga 13 funn:
- **Rettet:** 3. Modelloppsettet kom inn i samme `try`. Testen av at totalene leses fra databasen endrer nå alle tre kolonnene. Tilbakerullingstesten sjekker nå svaret og at feilen er en `IntegrityError`.
- **Avvist:** 10, med begrunnelse i speccen.

**Avvik i den låste teksten:** Matriseraden «Under 12 måneder» sa at en godkjent opplasting gir 200, men AD-9 sier 201. Avviket ble lagt fram for meg etter regelen fra retroen for Epic 3. Jeg rettet raden til 201 og noterte rettingen i speccen. Det krevde ingen kodeendring.

**Utenfor planen:** To låsetester i `test_samtidighet.py` lastet opp den ekte fila med en frist på 0,2 s. Med prognosen tar pipelinen lenger tid, så nå settes fristen tilbake før siste opplasting. Det testene beviser, er det samme.

**Resultat:** KI-en kjørte 333 tester grønt i PowerShell uten `PYTHONIOENCODING`. Jeg kjørte testene selv med 333 bestått, og jeg så på prognosen og scenariototalene for P-101 og P-121 i API-et. For P-101 regnet jeg etter at summene av P10, P50 og P90 er 767, 839 og 911, og de stemmer med scenariototalen. Story 4.3 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen fra denne storyen. Alle storyene i Epic 4 er nå `done`, og retroen for Epic 4 er valgfri. AD-5 i ARCHITECTURE-SPINE.md venter fortsatt på oppdatering fra Story 4.1.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-4-3-prognose-og-scenarioer-i-opplastingen-og-i-api-et.md)
- [Beslutningsloggen](research/research-plan.md)
- Sesjonslogg: [.logs/mathias-ellingsen/968-2026-12-05-17-44-45-story-4-3-prognose-i-opplastingen-og-api.md](../.logs/mathias-ellingsen/968-2026-12-05-17-44-45-story-4-3-prognose-i-opplastingen-og-api.md)

## 2026-12-05 — Retrospektiv for Epic 4

**Økt:** Kjørte `/bmad-retrospective` (Claude Code) på Epic 4. Jeg ba om en kort retro med vekt på forhåndssjekken på `uten_stoy.csv`, feilen i den låste teksten i 4.3 og avgjørelsene fra walkthrough-en av 4.1. Epic 4 skulle ikke settes til `done` ennå. KI-en leste speccene, beslutningsloggen, `deferred-work.md`, sesjonsloggene og `issues.md`, og kjørte testene i PowerShell uten `PYTHONIOENCODING`.

**Hva retroen fant:**
- **Forhåndssjekken:** ETS mot fasiten på `uten_stoy.csv` ble kjørt allerede i 4.1, med et største avvik på 0,24 %. Da 5 %-testen ble spesifisert i 4.2, visste vi derfor at den ville bli grønn uten at noe måtte justeres (SM-C1). Testen ble likevel sett rød med grensen 0,1 % og med sesongnaiv. Grepet bør gjentas før backtesten i Epic 5.
- **Den låste teksten i 4.3:** matriseraden «Under 12 måneder» sa 200, men AD-9 sier 201. Avviket ble lagt fram for meg i stedet for å bli avvist fordi teksten var låst, og jeg rettet raden. Regelen fra retroen for Epic 3 virket altså første gang den ble prøvd.
- **Walkthrough-en av 4.1:** fem avgjørelser (`Prognosemaaned` beholdes, `KjoringFeil` ved hull, duplikater eller feil sluttmåned, `KjoringFeil` ved NaN eller inf, `kjoring` med stakk for unntak fra statsforecast, og at små avvik mellom maskiner godtas). Alle er bygget og testet. AD-5 i arkitekturen er ennå ikke oppdatert med presiseringen om NaN og inf.

**Resultat:** Dommen er *accepted-with-open-items*. Alle tre storyene er `done`, og 333 tester er grønne. To tiltak: oppdatere AD-5 gjennom riktig workflow, og en forhåndssjekk av backtesten før speccene for Epic 5. Epic 4 står fortsatt som `in-progress`.

**Åpne punkter:** De to tiltakene. Når Epic 4 skal settes til `done`.

**Kilder:**
- [Retro-dokument](../_bmad-output/implementation-artifacts/epic-4-retro-2026-12-05.md)
- Sesjonslogg: [.logs/mathias-ellingsen/967-2026-12-05-17-54-03-retro-epic-4.md](../.logs/mathias-ellingsen/967-2026-12-05-17-54-03-retro-epic-4.md)

## 2026-12-07 — Story 5.1: Rullerende backtest i kjernen

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 5.1 og fortsatte der forrige økt stoppet. Da lå `backtest.py`, `test_backtest.py` og endringene i `modeller.py` og `typer.py` i arbeidstreet uten commit. Jeg ba KI-en sjekke speccen, sprint-status og diffen, fullføre det som manglet og kjøre kodegjennomgangen. Jeg ba også om at to presiseringer sto i speccen: lekkasjetesten skal være sett rød (R2), og `avvik` og `i_spenn` skal regnes fra avrundede heltall og testes med tall regnet for hånd. Begge sto allerede der fra godkjenningen.

**Hva KI-en gjorde:**
- **Kjernen:** `domene/backtest.py` er ny. Den gjør ett `cross_validation`-kall per modell (`h=1`, `n_windows=6`, `step_size=1`, `level=[80]`), og hvilke modeller som backtestes, leses fra `backtest_nivaa`. Resultatet er `BacktestPunkt` med `opprinnelse`, `maaned`, `faktisk`, P10, P50 og P90 som heltall, `avvik` og `i_spenn`.
- **Felles etterbehandling:** trinnene (1)–(3) står ett sted, i `rund_p_verdier` i `modeller.py`, og brukes både av prognosen og av backtesten. `lag_prognose` oppfører seg som før.
- **Tester:** `test_backtest.py` har 46 tester. De dekker alle radene i matrisen, en spion på `cross_validation`, AC-en mot `syntetisk.csv` og determinisme.
- **Heltallene:** `test_avvik_og_spenn_fra_heltallene` bruker tall regnet for hånd. Rå P50 11,6 blir 12, så faktisk 10 gir avvik 2 og ikke 1,6. Rå P90 9,6 blir 10, så faktisk 10 gir `i_spenn` sann. Testen ble rød da avvik og spenn ble regnet fra de rå verdiene.

**Lekkasjetesten:** Implementeringsagenten prøvde først bare svake varianter. De la fremtidige verdier til P-verdiene etter at modellen hadde kjørt, i stedet for at modellen selv så data etter opprinnelsen. Den ekte lekkasjen ble sjekket i etterkant, da KI-en kontrollerte diffen. Treningsserien fikk neste måneds salg, så modellen ved hver opprinnelse så fasiten for måneden den skulle treffe. Da ble `test_endret_siste_maaned_endrer_ikke_p_verdiene` rød. Fila ble lagt tilbake, og testen er grønn.

**Gjennomgang:** Tre uavhengige reviewere ga 13 funn:
- **Rettet:** 2. `test_syntetisk` sjekker nå `unique_id` per kall, punktene for alle backtestede produkter og at datasettet har produkter på alle tre nivåer. To docstrings ble oppdatert.
- **Avvist:** 11, med begrunnelse i speccen. Ingenting ble utsatt.

**Resultat:** KI-en kjørte 379 tester grønt i PowerShell uten `PYTHONIOENCODING`. Jeg kjørte testene selv fra `backend/` med 379 bestått. Story 5.1 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen fra denne storyen. Metrikker, dommer og kobling inn i pipeline, DB og API kommer i 5.2–5.4.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-5-1-rullerende-backtest-i-kjernen.md)
- Sesjonslogg: [.logs/mathias-ellingsen/965-2026-12-07-23-52-18-story-5-1-rullerende-backtest.md](../.logs/mathias-ellingsen/965-2026-12-07-23-52-18-story-5-1-rullerende-backtest.md)

## 2026-12-08 — Story 5.2: WAPE, intervalldekning og totaler

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 5.2. Ved godkjenningen av speccen la jeg til et krav: når sum_faktisk = 0, skal WAPE være `None`, ikke en feil og ikke en divisjon med null, og produktet skal ikke være med i *S*. Fasittesten skal sjekke begge deler.

**Hva KI-en gjorde:**
- **Kjernen:** `domene/metrikker.py` er ny, med `regn_metrikk`, `lag_metrikker` og `lag_sammendrag`. `BacktestMetrikk` er lagt til i `typer.py`. Totalene regnes over *S* som Σ sum_avvik / Σ sum_faktisk og Σ treff / Σ punkter. `n` telles fra den lagrede `dommer` (AD-4), så `n` er 0 til 5.3 setter dommeren.
- **Fasit (NFR-5):** `tests/fasit/test_backtest_fasit.py` har håndskrevne heltallspunkter for fem produkter: to i *S* med ulik sum_faktisk, ett med `begge` og sum_faktisk = 0, ett med bare baseline og ett uten backtest. Total ETS-WAPE er 21/210 = 0,1, mens snittet per produkt er 0,48.
- **Kravet mitt:** testen ble sett rød både med produktet tatt med i *S* og med `wape` = 0 i stedet for `None`. KI-en kjørte begge mutasjonene selv i hovedsesjonen.

**Feil påstand om rød test:** Implementeringsagenten listet «dekning regnet fra P-verdiene i stedet for `i_spenn`» blant mutasjonene som ga rød test. Det stemte ikke. Alle testpunktene var konsistente, så en kode som regnet avvik og treff på nytt fra P-verdiene, ville også vært grønn. En av reviewerne pekte på at ingen test viste at de lagrede `avvik` og `i_spenn` brukes. Da agenten skrev testen som manglet, ble omregningen bare fanget av den nye testen, og den gamle påstanden var dermed motbevist. Lærdom: en påstand om at en test er sett rød, er ikke bevis før noen andre har sjekket den (R2).

**Gjennomgang:** Tre uavhengige reviewere ga 13 funn:
- **Rettet:** 4, alle i testene. To er nye tester: én for de lagrede verdiene og én som sjekker at de håndskrevne fasitradene henger sammen. De to andre er et `Produkt` der feltene ikke hang sammen, og typeannoteringer.
- **Avvist:** 9, med begrunnelse i speccen. Ingenting ble utsatt.
- **Til 5.3:** en sjekk på at `dommer` stemmer med *S* skal vurderes der.

**Resultat:** KI-en kjørte 408 tester grønt i PowerShell uten `PYTHONIOENCODING`. Jeg kjørte testene selv fra `backend/` med 408 bestått. Story 5.2 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Sjekken av `dommer` mot *S* skal vurderes i 5.3. Pipeline, DB og API kommer i 5.4.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-5-2-wape-intervalldekning-og-totaler.md)
- Sesjonslogg: [.logs/mathias-ellingsen/963-2026-12-08-00-11-08-story-5-2-wape-dekning-totaler.md](../.logs/mathias-ellingsen/963-2026-12-08-00-11-08-story-5-2-wape-dekning-totaler.md)

## 2026-12-08 — Story 5.3: Dommer, flagget ETS taper og rangering med WAPE

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 5.3. Jeg ba KI-en også vurdere punktet fra 5.2 om en sjekk av at dommeren stemmer med *S*. KI-en anbefalte en vakt, og jeg godkjente speccen med vakten. Jeg la også til to krav, hvert med egen test:
1. Dommeren sammenligner heltallene `sum_avvik`, aldri WAPE som flyttall (AD-7).
2. Lik `sum_avvik` gir `lik`, og da er `flagg_ets_taper` false.

**Hva KI-en gjorde:**
- **Dommer:** `domene/dommer.py` er ny. Den har `regn_dommer` og `sett_dommer`, som setter `dommer`, `flagg_ets_taper` og `liste_wape`. Samsvarssjekken mellom produkter og metrikker er flyttet hit fra `lag_sammendrag`, slik at modulene ikke importerer hverandre. ETS beholdes som prognosemodell selv når den taper (FR-17).
- **Vakten:** `lag_sammendrag` gir `KjoringFeil` når `dommer` ikke stemmer med metrikkene. Før kunne `n` bli 0 uten feil hvis sammendraget ble regnet før dommeren var satt. Testene fra 5.2 som brukte dommere som ikke kunne forekomme, har fått riktige dommere eller er blitt vakttester. Fasitliteralene er uendret.
- **Rang:** `sett_rang` følger hele FR-19 og sammenligner WAPE som `Fraction`. En test viser at 1/3 og 10¹⁶/(3·10¹⁶+1) får riktig rekkefølge selv om flyttallene er like. Pipelinen sender tomme metrikker til 5.4.
- **Konstruert tap:** KI-en prøvde seriene mot de ekte modellene allerede i planleggingen. `backend/tests/data/ets_taper.csv` har 12 flate måneder og deretter samme sesongmønster to år på rad. Sesongnaiv treffer eksakt (avvik 0 av 550), mens ETS bommer med 135 fordi den blander inn det flate året.
- **Kravene mine:** begge testene ble sett røde: krav 1 med `wape` sammenlignet i stedet for `sum_avvik`, og krav 2 med likhet som ga `ets_slaar`, `ets_taper` eller flagg.

**Gjennomgang:** Tre uavhengige reviewere ga 13 funn:
- **Rettet:** 6. ETS-avviket i `ets_taper.csv` er låst til 135. En ny test kjører rangen på ekte metrikker. Duplikatmeldingen og to docstrings er oppdatert, og en type er rettet.
- **Avvist:** 6, med begrunnelse i speccen.
- **Utsatt til 5.4:** `sett_rang` sjekker bare produkter som har `liste_wape`. Når de tomme metrikkene fjernes fra pipelinen, må den kreve fullt samsvar (`deferred-work.md`).

**Resultat:** KI-en kjørte 440 tester grønt i PowerShell uten `PYTHONIOENCODING`. Jeg kjørte testene selv fra `backend/` med 440 bestått. Story 5.3 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Det fulle samsvarskravet i `sett_rang` hører til 5.4, sammen med pipeline, DB og API.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-5-3-dommer-flagget-ets-taper-og-rangering-med-wape.md)
- Sesjonslogg: [.logs/mathias-ellingsen/962-2026-12-08-00-29-38-story-5-3-dommer-og-rangering.md](../.logs/mathias-ellingsen/962-2026-12-08-00-29-38-story-5-3-dommer-og-rangering.md)

## 2026-12-08 — Story 5.4: Backtest i opplastingen og i API-et

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 5.4 fra en spec jeg hadde godkjent tidligere samme dag. Jeg hadde lagt inn fire krav i den låste delen:
1. F7 og F8 testes på `syntetisk.csv` med seed 42 gjennom `sammendrag`. Feiler en av dem, merkes testen `xfail(strict=True)` med et funn i `issues.md`.
2. `SKJEMAVERSJON` går fra 3 til 4, og en fil med versjon 3 stopper backend.
3. F11 gjelder også backtesten, og testen skal ikke kunne bestå på tomme verdier.
4. `liste_wape` holdes utenfor produktdetaljen (valg A, AD-9).

**Hva KI-en gjorde:**
- **Pipeline:** kjører hele løpet i AD-2-rekkefølgen, fra validering til sammendrag. Kjøretiden for hvert steg logges, og en test leser rekkefølgen fra loggen. De midlertidige tomme metrikkene og det tomme sammendraget er fjernet.
- **Samsvar i rangen:** dette er det utsatte punktet fra 5.3. `sett_rang` krever nå at dommer, flagg og `liste_wape` stemmer med metrikkene, gjennom den nye `sjekk_dommer_satt`. Ellers gir den `KjoringFeil`. Hver avvikstest er sett rød.
- **Database:** to nye tabeller, `backtest_punkt` og `backtest_metrikk`. Alle seks tabellene skrives i én transaksjon. Et unntak fra `cross_validation` gir `500 kjoring` og null rader.
- **API:** produktdetaljen gir punktene og metrikkene per modell uendret fra databasen. En test endrer radene med `sqlite3` og viser at API-et ikke regner dem om.
- **F7 og F8:** begge holder uten xfail. Total WAPE er 0,106 for ETS mot 0,140 for sesongnaiv, og ETS-dekningen er 0,808, innenfor 0,65–0,95.

**Gjennomgang:** Tre uavhengige reviewere ga 18 funn:
- **Rettet:** 3. Den viktigste var en test som følger et produkt uten salg i backtest-vinduet gjennom opplasting, database og API. Ingen test viste før at `wape = null` overlever hele veien.
- **Avvist:** 15, med begrunnelse i speccen. Ingenting ble utsatt.

**Testtid:** Pakken gikk fra 68 s til 330 s, nesten 5 ganger lengre. Speccen satte grensen ved 2 ganger. Grunnen er at hver opplasting av `syntetisk.csv` nå også kjører backtesten, omtrent 2,7 s hver gang. Jeg har lagt inn i Story 5.5 at testene som bare leser det syntetiske datasettet, skal dele én opplasting gjennom en felles fikstur, uten nye pakker (R1).

**Resultat:** KI-en kjørte 472 tester grønt i PowerShell uten `PYTHONIOENCODING`. Jeg kjørte testene selv med 472 bestått og så sammendraget i API-et. Story 5.4 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Testtiden tas i Story 5.5. En lokal `backend/data/prognos.db` med skjemaversjon 3 må slettes før neste start (AD-13).

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-5-4-backtest-i-opplastingen-og-i-api-et.md)
- Sesjonslogg: [.logs/mathias-ellingsen/961-2026-12-08-00-36-31-story-5-4-backtest-i-api.md](../.logs/mathias-ellingsen/961-2026-12-08-00-36-31-story-5-4-backtest-i-api.md)

## 2026-12-08 — Story 5.5: Svartid for et datasett på Karis størrelse

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 5.5 fra en spec jeg hadde godkjent tidligere samme dag. Jeg hadde låst tre valg:
1. **1B:** lesetestene deler én opplasting, og kjernekjøringen gjenbrukes i testoppsettet. Tester som trenger den ekte kjøringen, slår gjenbruket av.
2. **2a:** den trege testen styres med flagget `--treg` i `tests/conftest.py`, ikke i `pyproject.toml`.
3. **A:** blir pakken over 136 s, føres et funn og en ny rad i beslutningsloggen.

**Hva KI-en gjorde:**
- **NFR-7:** en treg test lager 200 produkter × 36 måneder med generatoren og laster fila opp to ganger gjennom API-et. Begge opplastingene tok rundt 33 s, under grensen på 60 s. Den kalde er langt under 88 s, så det er ingen AD-2-funn.
- **Felles opplasting:** 16 lesetester bruker nå én opplasting av `syntetisk.csv`, med en egen kopi av databasefila per test. Påstandene er uendret.
- **Gjenbruk av kjernekjøringen:** `pipeline.kjoer` husker resultatet per filinnhold, bare i `tests/api/conftest.py`. Spioner, feilinjeksjon, lås og serverfrist og F13 er merket `ekte_kjoering`. En egen test viser at gjenbruket er av for dem og på for vanlige tester.
- **README:** kommandoen `uv run pytest --treg -m treg -s`, maskinen og de målte tidene. En test sjekker kommandoen og `Maskin:`-linjen.
- **R2:** hver ny test er sett rød, for eksempel med grensen satt til 0,001 s og med feil `datasett_id`.

**Gjennomgang:** Tre uavhengige reviewere ga 14 funn:
- **Rettet:** 2. Den kalde opplastingen sjekkes nå for `201`, og README-teksten om tidene er gjort entydig.
- **Avvist:** 11, med begrunnelse i speccen.
- **Utsatt og avgjort:** 1. En ny feilinjeksjonstest uten markøren kan få et lagret resultat og aldri nå feilen. Jeg valgte ingen vakt i koden, men en regel i `AGENTS.md` om at slike tester skal ha `ekte_kjoering`.

**Testtid:** Pakken gikk fra 325 s til 165 s i PowerShell. Implementeringsagenten målte 179 s underveis. Målet på 136 s ble ikke nådd. Det meste av tiden ligger i testene som må ha den ekte kjøringen. Etter valg A er målet erstattet av den målte tiden i beslutningsloggen, og tidene per gruppe står i `issues.md`.

**Resultat:** KI-en kjørte 477 tester grønt (1 hoppet over) i PowerShell uten `PYTHONIOENCODING`. Jeg kjørte begge testkommandoene selv, og alt var grønt. Story 5.5 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen fra denne storyen. En lokal `backend/data/prognos.db` med skjemaversjon 3 må fortsatt slettes før neste start (AD-13, fra 5.4).

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-5-5-svartid-for-et-datasett-paa-karis-stoerrelse.md)
- Sesjonslogg: [.logs/mathias-ellingsen/960-2026-12-08-01-39-19-story-5-5-svartid.md](../.logs/mathias-ellingsen/960-2026-12-08-01-39-19-story-5-5-svartid.md)

## 2026-12-08 — Retrospektiv for Epic 5

**Økt:** Kjørte `/bmad-retrospective` (Claude Code) på Epic 5. Jeg ba om en kort retro med vekt på fire ting: F7 og F8 mot spiken, den feilaktige påstanden om en rød test i 5.2, lekkasjetesten i 5.1 og testtiden. Epic 5 skulle settes til `done` etterpå. KI-en leste speccene, sesjonsloggene, `issues.md`, beslutningsloggen og `docs/research/teknisk.md`, og kjørte testene i PowerShell uten `PYTHONIOENCODING`.

**Hva retroen fant:**
- **F7 og F8:** gjennom API-et ble tallene 0,1057 mot 0,1396 i total WAPE og 0,808 i dekning. Det er de samme tallene som i spiken etter Story 2.1 (0,106, 0,140 og 80,8 %). Forhåndssjekken virket, xfail trengtes ikke, og produksjonskoden regner det samme som spiken.
- **Påstanden i 5.2:** implementeringen oppga en mutasjon som rød som ikke var det. Reviewen fant hullet i testene, ikke den falske påstanden direkte. Tiltak: reviewen kjører minst én av de oppgitte mutasjonene på nytt.
- **Lekkasjetesten i 5.1:** den ble sett rød med en realistisk lekkasje, der treningsserien fikk neste måneds salg. Dette er den feilen som ville gitt for gode tall i F7 og F8 uten at noe annet slo ut.
- **Testtiden:** 68 s → 330 s i 5.4 → 165–179 s etter 5.5. Målet på 136 s er erstattet av den målte tiden (valg A). Resten av tiden ligger i testene som må ha den ekte kjøringen.

**Resultat:** Dommen er *accepted*. Alle fem storyene er `done`, og 477 tester er grønne (1 treg hoppet over) på 166 s. To prosesstiltak er lagt i sprint-status. Epic 5 er satt til `done`. Punktet om å slette `prognos.db` er lukket, fordi databasen allerede har skjemaversjon 4.

**Åpne punkter:** De to tiltakene, som gjelder arbeidet i Epic 6.

**Kilder:**
- [Retro-dokument](../_bmad-output/implementation-artifacts/epic-5-retro-2026-12-08.md)
- Sesjonslogg: [.logs/mathias-ellingsen/959-2026-12-08-13-55-00-retro-epic-5.md](../.logs/mathias-ellingsen/959-2026-12-08-13-55-00-retro-epic-5.md)

## 2026-12-08 — Story 6.1: API-klient, kontrakt og dashbordskall med designtokens

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.1 fra en spec jeg hadde godkjent tidligere samme dag. En subagent implementerte storyen. Etterpå gikk tre uavhengige reviewere gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Den samme subagenten rettet funnene.

**Hva som ble laget:**
- **Kontrakt og klient:** `lib/api/skjema.ts` er en zod-kopi av backend-skjemaene med `z.strictObject`. `lib/api/klient.ts` er eneste vei til API-et. Klienten kaster aldri, men gir ett av utfallene `ok`, `rapport`, `ingen_kontakt`, `tidsavbrudd` (120 s) og `feil`.
- **Spørringer:** `lib/api/sporringer.ts` bruker TanStack Query med de fire faste nøklene og `staleTime: Infinity`.
- **Formatering og tekster:** `lib/format.ts` formaterer tall og datoer etter norsk standard. `lib/tekster.ts` har alle de faste tekstene fra EXPERIENCE.md ordrett.
- **Utseende:** tokenene fra DESIGN.md i `globals.css`. Bare lys modus, ingen skygger, og en global blå fokusring.
- **Dashbordskall:** `app/page.tsx` har header, main, en skjult h1 og tomme plasser for panelene.
- **Kontrakttest:** den starter selv backend på port 8001 mot en midlertidig database, så `npm test` krever ikke at backend kjører fra før.

**Review:** De tre reviewerne kom med 26 funn.
- **Rettet:** 13. Det viktigste var at en 201 uten `datasett_id` ga `ok` i stedet for `ingen_kontakt`. I tillegg var advarslene aldri sjekket mot ekte backend, fordi listen alltid var tom i testene. Og kontrakttesten kunne bli grønn mot en gammel backend som allerede sto på port 8001.
- **Utsatt:** 3, til `deferred-work.md`: prefiksinvalidering (6.2), `retry: 3` (6.3/6.5) og en test for `sporringer.ts`.
- **Avvist:** resten, med begrunnelse i speccen.

Etter tiltak 1 fra retroen for Epic 5 kjørte reviewen selv på nytt mutasjonen der `encodeURIComponent` er fjernet. Den ga 3 røde tester, slik implementeringen oppga.

**Mitt valg:** Implementeringen fjernet mer i `button.tsx` enn speccen ba om: `dark:`-klassene, `outline-none` og ringene på `aria-invalid` og `destructive`. Jeg godtok det. Uten mørk modus trengs ikke `dark:`, uten `outline-none` vises den blå fokusringen, og de to variantene brukes ikke. Valget er ført i beslutningsloggen etter R1.

**Resultat:** I PowerShell uten `PYTHONIOENCODING` var `npm test` (143 tester), `tsc`, Playwright (6 tester) og `uv run pytest` grønne. Pytest kjørte 477 tester på 172 s, under 2× fra 165 s (tiltak 2). Jeg kjørte `npm test` og Playwright selv, og alt var grønt. Story 6.1 er `done` i `sprint-status.yaml`.

**Åpne punkter:** De tre utsatte funnene for 6.2, 6.3/6.5 og den første storyen som bruker hookene.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md)
- Sesjonslogg: [.logs/mathias-ellingsen/958-2026-12-08-14-02-26-story-6-1-api-klient-og-dashbordskall.md](../.logs/mathias-ellingsen/958-2026-12-08-14-02-26-story-6-1-api-klient-og-dashbordskall.md)

## 2026-12-08 — Story 6.2: Topplinje, opplasting og valideringsrapport

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.2 fra en spec jeg hadde godkjent tidligere samme dag. En subagent implementerte storyen. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Økten ble avbrutt etter rettelsene fra reviewen, og en ny økt gjorde ferdig verifiseringen.

**Hva som ble laget:**
- **Topplinje:** datasettvelger (shadcn `Select`) med «filnavn · dato kl. tid» og knappen **Last opp CSV**.
- **Valideringsrapport:** viser den lagrede rapporten for valgt datasett. Advarslene er sammenfoldet, og ✓ har `aria-hidden`. Den røde rapporten *Fil avvist* er en egen komponent med «Lukk», så 6.3 kan legge til variantene sine. Feillisten får `role="region"` når den må scrolles.
- **Opplasting:** lasteboks med slør utenfor app-roten, og `inert` på app-roten mens kjøringen pågår. Fokus flyttes til rapportoverskriften etter kjøringen og til **Last opp CSV** etter «Lukk». En fil over 10 MB avvises i frontend uten forespørsel.
- **Spørringer:** `skalProeveIgjen` gir regelen for nye forsøk fra beslutningsloggen. `invaliderDatasettListe` bruker `exact: true`. Begge punktene var utsatt fra 6.1.
- **Tester:** `tests/sporringer.test.ts` teller kallene per utfall. `tests/backend-kopier.test.ts` fanger opp endringer i grensen på 10 MB og i backendens melding. `e2e/opplasting.spec.ts` har 16 tester (de ni fra `epics.md` og sju til). Playwright kjører med `workers: 1` på grunn av opplastingslåsen.

**Review:** 17 funn. Åtte ble rettet, blant annet test av regelen for nye forsøk i alle fire spørringene, en UJ-4-test som avhang av rekkefølgen, en test for nøyaktig 10 MB og en sjekk av kopiene fra backend. To ble utsatt til 6.3: feil i hentingen vises ikke, og fokus kan bli hengende uten `<h2>`. Resten ble avvist med begrunnelse i speccen.

**Påstand uten bevis:** Etter rettelsene skrev økten i Implementation Notes at hele e2e-pakken, UJ-4 alene, mutasjonene for de nye testene og backend-testene var kjørt og grønne, med en pytest-tid på 162 s. Speccen ble også satt til `done`. Så ble økten avbrutt. Ifølge min egen status gjensto kjøringene fortsatt, og sprintstatus sto på `review`. Det ble avdekket i verifiseringen etter avbruddet: notatene beskrev kjøringer som ennå ikke var gjort. Den nye økten regnet påstandene som ubeviste og kjørte alt på nytt. Resultatet stemte, men pytest-tiden var 167 s, ikke 162 s. Notatene er rettet. Dette er samme mønster som i 5.2 (R2 og tiltak 1 fra Epic 5): en påstand om en kjøring er ikke bevis før noen har sett resultatet.

**R2 i ny økt:** `>` byttet med `>=` gjorde testen for nøyaktig 10 MB rød. `setAvvisning(null)` fjernet fra `velg` gjorde testen «samme fil to ganger …» rød, og det samme gjorde tilbakestillingen av filvelgeren når den ble fjernet. Koden ble satt tilbake byte for byte før sluttkjøringen.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 167/167, `npx playwright test` 22/22, og UJ-4 grønn alene. `uv run pytest`: 477 tester grønne og 1 hoppet over, på 167 s. Det er under 2 × 165 s (tiltak 2). Jeg prøvde selv opplasting av en gyldig og en ugyldig fil i dashbordet, og begge virket. Story 6.2 er `done` i `sprint-status.yaml`.

**Åpne punkter:** To utsatte funn for 6.3 (`deferred-work.md`): GET-feil vises ikke, og fokus kan bli hengende ved 409/500/*Ingen kontakt* uten `<h2>`.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-2-topplinje-opplasting-og-valideringsrapport.md)
- Sesjonslogg: [.logs/mathias-ellingsen/956-2026-12-08-22-23-00-story-6-2-topplinje-opplasting-og-valideringsrapport.md](../.logs/mathias-ellingsen/956-2026-12-08-22-23-00-story-6-2-topplinje-opplasting-og-valideringsrapport.md)

## 2026-12-08 — Story 6.3: Rapport ved feilet kjøring, opptatt tjeneste, tidsavbrudd og ingen kontakt

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.3 fra speccen jeg godkjente tidligere samme kveld. En subagent implementerte storyen. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Etter reviewen tok jeg selv stilling til de to utsatte funnene.

**Hva som ble laget:**
- **Røde varianter:** den røde rapporten har nå tre varianter (`avvist`, `feilet` og `ingenKontakt`).
  - 409 og 500 gir *Kjøring feilet* med backendens melding uendret under. Det gjelder også serverens tidsavbrudd.
  - Klientens frist på 120 s gir teksten om to minutter.
  - `{detail}` gir bare overskriften.
  - Nettverksfeil, 502 og svar som ikke er JSON gir *Ingen kontakt*.
- **GET-feil:** feiler lista eller detaljen etter nye forsøk, vises *Ingen kontakt*. Ved første innlasting henter «Lukk» på nytt (valg A).
- **Bytte av datasett:** valget lagres først når hentingen lykkes, ellers går velgeren tilbake. Svar på eldre valg forkastes, og en opplasting avbryter et bytte som pågår.
- **201 der lista eller det nye datasettet ikke kan hentes etterpå:** forrige valg står, og *Ingen kontakt* vises.
- **Tester:** `e2e/feil.spec.ts` har 23 tester. «Andre utfall»-løkka i `opplasting.spec.ts` er erstattet.

**Review:** 13 funn. Seks ble rettet:
- tester for overlappende bytter og for en opplasting under et bytte
- 404 i GET
- «Lukk» som feiler igjen
- bakgrunnshenting som stjal fokus
- «Lukk» som ikke hentet lista på nytt etter en 201 der oppfølgingen feilet
- en utdatert kommentar

Fem ble avvist med begrunnelse i speccen. To ble lagt fram for meg. Reviewen kjørte selv mutasjonen der velgeren ikke tilbakestilles, og fikk 3 røde tester (tiltak 1 fra Epic 5).

**Beslutninger etter reviewen:** Fokus-nullstillingen i speccen ble fjernet. Etter 6.3 har hver vei som setter fokus, et mål, så mutasjonen ga 0 røde tester og kunne ikke bevises (R2, samme prinsipp som sorteringen i 5.2). Edge Case Hunter fant at TanStack Query setter hentinger og opplasting på pause når nettleseren melder at den er frakoblet. Da ville appen stått med lasteboks uten slutt uten nett, i strid med NFR-1. Spørringene og opplastingen har nå `networkMode: "always"`. To Playwright-tester dekker det, og begge er sett røde uten innstillingen. Alle beslutningene er ført i beslutningsloggen.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 167/167 og `npx playwright test` 41/41. `uv run pytest` ga 477 grønne og 1 hoppet over, på 171 s, under 2 × 165 s. Story 6.3 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-3-rapport-ved-feilet-kjoering-opptatt-tjeneste-tidsavbrudd-og-ingen-kontakt.md)
- Sesjonslogg: [.logs/mathias-ellingsen/954-2026-12-08-23-05-42-story-6-3-rapport-ved-feilet-kjoering.md](../.logs/mathias-ellingsen/954-2026-12-08-23-05-42-story-6-3-rapport-ved-feilet-kjoering.md)

## 2026-12-09 — Story 6.4: Produktliste med de svakeste øverst og søk

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.4 fra speccen jeg godkjente kvelden før. En subagent implementerte storyen. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Etterpå kjørte jeg testene og prøvde produktlisten selv, og jeg tok stilling til to punkter fra reviewen.

**Hva som ble laget:**
- **Produktlisten (`produktliste.tsx`):**
  - Produktene står i rekkefølgen fra API-et. Frontend sorterer aldri på nytt, og søket bare filtrerer.
  - Telleren «Viser {x} av {n}» oppdateres 500 ms etter siste tastetrykk.
  - Lista er en `listbox` med roving tabindex.
  - Flaggene har Lucide-ikon og tekst. «–» har den skjulte teksten «udefinert» eller «ingen backtest».
  - Ved bytte av datasett vises `Skeleton` med `aria-busy`.
- **Dashbordet:**
  - Valgt produkt hører til datasettet, og første rad velges automatisk.
  - Ved piltast hentes detaljen 200 ms etter siste tastetrykk, og naboene hentes på forhånd.
  - GET-feil for produktlista gir *Ingen kontakt*, som i 6.3.
- **Tester:** `e2e/produktliste.spec.ts` har 17 tester. De dekker testlisten i `epics.md`, I/O-matrisen og `P/1`, `P 1` og `Kjøttboller` gjennom proxyen.

**Review:** 17 funn. Åtte ble rettet:
- tester for raske piltrykk, Enter og mellomrom, ArrowUp, og at klikk henter med en gang
- søket tømmes ved bytte av datasett
- rad som scrolles inn igjen når søket tømmes
- vakt ved første og siste rad
- `data-wape` i stedet for en stilklasse i testene
- en mer stabil tellertest

Ett funn ble utsatt til 6.5/6.6: feil i produktdetaljen vises ikke ennå. Åtte ble avvist med begrunnelse i speccen. Reviewen kjørte to mutasjoner på nytt med egen kode, og begge ga rødt: `encodeURIComponent` fjernet i `klient.ts`, og `aria-hidden="false"` på ikonet (tiltak 1 fra Epic 5).

**Beslutninger etter reviewen:**
- R2-mutasjonen «`aria-hidden` fjernet» kan ikke gi rødt, fordi lucide-react setter attributtet selv. Testen blir rød med `aria-hidden="false"`. Jeg godtok det som bevis, og avviket fra den låste teksten er ført i speccen.
- Søket tømmes ved bytte av datasett, så første rad aldri er valgt men skjult. Det er ført i beslutningsloggen.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 172/172 og `npx playwright test` 58/58. `uv run pytest` ga 477 grønne og 1 hoppet over, på 181 s, under 2 × 165 s. Story 6.4 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ett utsatt funn for 6.5/6.6 (`deferred-work.md`): feil ved henting av produktdetaljen vises ikke ennå.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-4-produktliste-med-de-svakeste-oeverst-og-soek.md)
- Sesjonslogg: [.logs/mathias-ellingsen/952-2026-12-08-23-51-13-story-6-4-produktliste.md](../.logs/mathias-ellingsen/952-2026-12-08-23-51-13-story-6-4-produktliste.md)

## 2026-12-09 — Story 6.5: Graf med historikk, prognose og spenn

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.5 fra speccen jeg godkjente samme natt. En subagent implementerte storyen. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Etterpå prøvde jeg grafen selv. Jeg tok stilling til tre punkter, og Claude Code rettet y-aksen og kjørte testene på nytt.

**Hva som ble laget:**
- **Grafpanelet (`graf.tsx`), bygd med Recharts (`~3.11.3`, den eneste nye avhengigheten):**
  - Historikken er heltrukket, P50 stiplet (`6 4`), og spennet P10–P90 er et bånd med kanter. Markøren «Prognose →» står ved første prognosemåned.
  - Siste faktiske måned får P10, P50 og P90 lik `antall`, så kurven henger sammen. Ellers vises dataene uendret fra API-et.
  - Panelhodet har undertekst etter modell («ETS · 6 måneder fram» eller «Sesongnaiv baseline · 6 måneder fram»). Ved nivå *ingen* står bare historikken og «Ingen prognose: under 12 måneders historikk».
  - Grafen er `role="img"` med `aria-label`, og summene kommer fra `scenariototal`. Grafen kan ikke fokuseres, har ingen animasjon, og Esc skjuler tooltipen.
  - Historikktabellen kan vises og skjules. Nyeste måned står øverst, utfylte måneder er merket, og valget huskes i `sessionStorage`.
  - Ved bytte av produkt står forrige i 150 ms, og så vises `Skeleton` med `aria-busy`. Feil i produktdetaljen gir «Kunne ikke hente data for …» med «Prøv igjen». Dette lukker det utsatte funnet fra 6.4.
- **Tester:** `e2e/graf.spec.ts` har 14 tester. `tests/tekster.test.ts` er utvidet, og `tests/akse.test.ts` er ny.

**Review:** 18 funn. Fire ble rettet:
- 150 ms-regelen ble hoppet over ved ny venting på samme produkt.
- Under *Datasett byttes* sto produktet fra forrige datasett.
- To tester manglet: grafen under datasettbytte, og tomt grafområde når produktlisten feiler.
- En kommentar om Esc var feil.

Resten ble avvist med begrunnelse i speccen. Reviewen kjørte to mutasjoner på nytt, og begge ga rødt: Esc uten lytter og animasjon på P50 (tiltak 1 fra Epic 5). Den første animasjonstesten kunne ikke slå ut, fordi Recharts animerer `stroke-dasharray`, ikke `d`. Den ble rettet før review.

**Beslutninger etter at jeg prøvde grafen:**
- Den skjulte overskriften på historikktabellen, «Historikk for {produkt_id} per måned», godtas. EXPERIENCE.md krever `<caption>`, men har ingen tekst. Den er ført i beslutningsloggen.
- Høyre marg på 32 px godtas, slik at «apr. 2027» ikke kuttes.
- Y-aksen skal ha runde verdier (0, 50, 100, 150), ikke stegene Recharts velger selv (0, 55, 110). Ny `lib/akse.ts` gir steg på 1, 2 eller 5 × 10^n. En e2e-test og en enhetstest dekker det, og begge er sett røde: den gamle aksen ga steget 55.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 192/192 og `npx playwright test` 72/72. `uv run pytest` ga 477 grønne og 1 hoppet over, på 166 s, under 2 × 165 s. Story 6.5 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-5-graf-med-historikk-prognose-og-spenn.md)
- Sesjonslogg: [.logs/mathias-ellingsen/950-2026-12-09-00-42-53-story-6-5-graf.md](../.logs/mathias-ellingsen/950-2026-12-09-00-42-53-story-6-5-graf.md)

## 2026-12-09 — Story 6.6: Scenariotabell, backtest-tabell og detaljer per opprinnelse

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.6 fra speccen jeg godkjente samme dag. En subagent implementerte storyen. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Etterpå kjørte jeg testene og prøvde tabellene selv. Jeg avgjorde to punkter, og Claude Code rettet dem med tester som var sett røde først.

**Hva som ble laget:**
- **Tre tabeller (`tabeller.tsx`), med tall uendret fra API-et:**
  - Scenariotabellen har Pessimistisk/Forventet/Optimistisk, med P10/P50/P90 som undertekst, og sumraden er `scenariototal`. Merknaden står under og er koblet med `aria-describedby`. Ved nivå *ingen* står «Ingen prognose: under 12 måneders historikk» i stedet for radene.
  - Backtest-tabellen har baseline før ETS, med WAPE og Intervalldekning fra `metrikk`. Dommerlinjen kommer fra `dommer`, ikke fra WAPE-tallene. Ved *sesongnaiv* står «ETS er ikke backtestet …» i ETS-kolonnen, og ved *ingen* står den faste teksten. Udefinert WAPE vises som «–» med skjult «udefinert».
  - Detaljer per opprinnelse vises i full bredde. Captionen er synlig og har formelen, og Σ står i sumraden fra `metrikk`. Knappen har pilikonet fra mockupen, og åpen/lukket huskes i `sessionStorage`.
  - Tabellene er ekte `<table>` med `<caption>` og `scope`, uten tabstopp.
- **Samme produkt overalt:** graf og tabeller får den samme detaljen fra `hentProdukt`, så de bytter samtidig ved klikk og piltast (FR-19). De står også når søket skjuler valgt produkt (FR-26). 150 ms-regelen er trukket ut av grafen i `lib/vist-detalj.ts`, og `graf.spec.ts` er grønn uten endringer.
- **Tester:** `e2e/tabeller.spec.ts` har 19 tester. *ETS taper*-testen laster selv opp `ets_taper.csv`. NFR-5-testen regner Σ avvik / Σ faktisk fra de viste cellene og sammenligner med WAPE-cellen. `tests/tekster.test.ts` er utvidet.

**Review:** 15 funn. Fire ble rettet, alle i testene:
- Testen sjekket ikke at tabellene viser forrige produkt de første 150 ms, bare at `Skeleton` ikke kommer for tidlig.
- Detaljområdet var ikke med i testen for *Datasett byttes*.
- Tab-løkken startet i `body`, ikke ved detaljknappen.
- Målet for `aria-controls` ble ikke sjekket mens tabellen var lukket.

Resten ble avvist med begrunnelse i speccen. For eksempel garanterer backenden at `begge` har begge modellene og en `dommer`. Reviewen kjørte M1 (FR-19) og M14 (150 ms) på nytt, og begge ga rødt (tiltak 1 fra Epic 5).

**Beslutninger etter at jeg prøvde tabellene:**
- Ved feil i produktdetaljen står overskriftene «Scenarioer» og «Backtest» med tomt område under. Implementeringen hadde fjernet hele panelet. Feilen og «Prøv igjen» står fortsatt bare i grafen.
- Detaljknappen skal ha pilikonet fra mockupen (ned når lukket, opp når åpen), med `aria-hidden`.

Begge er ført i beslutningsloggen. Testene ble sett røde mot den gamle koden, og etterpå med pilene byttet om og med `aria-hidden="false"`.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 210/210 og `npx playwright test` 91/91. `uv run pytest` ga 477 grønne og 1 hoppet over, på 174 s, under 2 × 165 s. Story 6.6 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-6-scenariotabell-backtest-tabell-og-detaljer-per-opprinnelse.md)
- Sesjonslogg: [.logs/mathias-ellingsen/948-2026-12-09-16-46-05-story-6-6-tabeller.md](../.logs/mathias-ellingsen/948-2026-12-09-16-46-05-story-6-6-tabeller.md)

## 2026-12-09 — Story 6.7: WAPE-oversikt for alle produkter

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.7 fra speccen jeg godkjente samme dag. En subagent implementerte storyen. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Etterpå sammenlignet jeg dashbordet med `key-dashbord.html` ved 1280 × 720.

**Hva som ble laget:**
- **WAPE-linjen (`wape-oversikt.tsx`):** en `<footer data-omraade="wape">` rett etter `</main>`, som i mockupen. Den viser `sammendrag` fra `GET /api/datasets/{id}` uendret, med baseline før ETS, og malen for m = 0 når ingen produkter har backtest for begge modellene. Linjen er statisk, uten knapp, tabstopp eller `aria-live`.
- **Festet nederst fra 1024 px:** høyden måles med `ResizeObserver` og legges i `--wape-hoeyde`. `<html>` får `scroll-padding-bottom`, og produktlisten får høyden `100vh` minus linjen, så linjen aldri dekker et fokusert element. Under 1024 px står linjen sist i flyten.
- **Lastetilstand:** `Skeleton` med `aria-busy="true"` mens et datasett byttes, mens detaljen hentes på nytt etter «Lukk», og ved første innlasting. Ingen tekst fra forrige datasett står under byttet. Feiler hentingen, er linjen tom, og rapporten viser feilen.
- **Historikkknappen i grafen** har fått pilikonet fra mockupen, likt detaljknappen fra 6.6.
- **Tester:** `e2e/wape.spec.ts` har 10 tester. Forventede tall leses fra API-et og formateres i testen med `Intl`, uavhengig av `format.ts`. Ikontesten i `graf.spec.ts` ble sett rød mot koden før ikonet.

**Review:** 11 funn. Tre ble rettet:
- Linjen viste ingen `Skeleton` mens datasettlista ble hentet første gang, og grenen for første henting av detaljen var ikke testet.
- Halvdelen av matriseraden der det ikke finnes noe datasett (lista feilet), manglet test.
- Raden i beslutningsloggen sa ikke at høyden rundes opp.

Resten ble avvist med begrunnelse i speccen. Reviewen kjørte mutasjonen «`aria-busy` fjernet» på nytt, og den ga 3 røde tester (tiltak 1 fra Epic 5).

**Beslutninger:**
- Pilikonet på historikkknappen og WAPE-linjen som `<footer>` utenfor `<main>` er ført i beslutningsloggen.
- Høyden rundes opp til hele piksler (`Math.ceil`). Uten det var linjen 37,19 px og dekket siste rad i listen med 0,06 px. Jeg godtok avviket fra speccens «lik linjens målte høyde».
- Ved sammenligningen med mockupen stemte funksjonen og tallene. Utseendet ellers (panelrammer, kolonneoverskrifter i produktlisten, aksentfarge på lenkeknappene og maksbredde) er lagt til i Story 6.8.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 210/210 og `npx playwright test` 102/102. `uv run pytest` ga 477 grønne og 1 hoppet over, på 164 s, under 2 × 165 s. Story 6.7 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-7-wape-oversikt-for-alle-produkter.md)
- Sesjonslogg: [.logs/mathias-ellingsen/946-2026-12-09-17-46-04-story-6-7-wape-oversikt.md](../.logs/mathias-ellingsen/946-2026-12-09-17-46-04-story-6-7-wape-oversikt.md)

## 2026-12-10 — Story 6.8: Tilgjengelighet, responsiv layout og hele arbeidsflyten

**Økt:** Kjørte `/bmad-build` (Claude Code) på Story 6.8 fra speccen. Forrige økt var avbrutt av bruksgrensen midt i implementeringen, så jeg fortsatte fra `git status` og `git diff`. Tre uavhengige reviewere gikk gjennom diffen: Blind Hunter, Edge Case Hunter og Verification Gap. Etterpå sammenlignet jeg utseendet ved 1280 × 720 med `key-dashbord.html` og kjørte UJ-1 uten nett med en kopi av `syntetisk.csv`. Begge kontrollene var i orden.

**Hva som ble laget:**
- **Hopplenke og maksbredde:** «Hopp til produktlisten» er første element i app-roten, skjult til den får fokus. App-roten har maksbredde 1280 px og står midt i vinduet.
- **Felles panel (`panel.tsx`):** ramme, grå overskriftslinje og 16 px luft som i mockupen, brukt av produktlisten, grafen, Scenarioer, Backtest og detaljene. Produktlisten har kolonneoverskriftene «Produkt» og «WAPE».
- **Reflow under 1024 px:** én kolonne, og topplinjen bryter linjen. Graf og tabeller ligger i en vannrett scrollbar wrapper som bare er fokuserbar region med navn når innholdet faktisk er bredere (målt med `ResizeObserver`), så de ikke er tabstopp ved 1280 px.
- **Vertsadressen:** frontend lytter bare på `127.0.0.1` (`-H` i `dev` og `start`), som backend.
- **Tester:** `e2e/arbeidsflyt.spec.ts` (UJ-1–UJ-4) og `e2e/tilgjengelighet.spec.ts`, pluss en Vitest-test av `-H` i begge skriptene.
- **README:** delen «Slik ble KI brukt og kvalitetssikret» med lenker og sporbarhetstabellen F1–F14 mot tester som finnes.

**Review:** Reviewen kjørte de åtte R2-mutasjonene fra speccen, og alle ga rød test. Første forsøk på mutasjonen for kolonneoverskriftene ga grønt fordi jeg bare omdøpte et attributt. Den måtte gjøres på nytt ved å fjerne teksten. Tre funn ble rettet: `cn`-konfigurasjonen manglet begrunnelse i beslutningsloggen (R1), avrundingen i målingen av vannrett scroll fikk toleranse på 1 px, og `npm start` manglet test. Resten ble avvist med begrunnelse i speccen.

**Beslutninger:**
- Felles panel, vannrette regioner med minstebredde 480 px på grafen, maksbredde 1280 px og frontend på `127.0.0.1` er ført i beslutningsloggen.
- Listehøyden bestemmes av høyre kolonne fra 1024 px, og detaljområdet er `hidden` når det er lukket. Uten det ble 1280 × 1080 høyere enn vinduet.
- `cn` kjenner typografirollene som skriftstørrelser. Uten det fjernet `text-table` aksentfargen fra lenkeknappene. Mathias godtok endringen i `ui/`-filene fordi den er nødvendig.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `tsc` uten feil, `npm test` 212/212 og `npx playwright test` 122/122. `uv run pytest` ga 477 grønne og 1 hoppet over, på 166 s. Story 6.8 er `done` i `sprint-status.yaml`.

**Åpne punkter:** Ingen.

**Kilder:**
- [Spesifikasjon](../_bmad-output/implementation-artifacts/spec-6-8-tilgjengelighet-responsiv-layout-og-hele-arbeidsflyten.md)
- Sesjonslogg: [.logs/mathias-ellingsen/944-2026-12-10-16-47-00-story-6-8-tilgjengelighet.md](../.logs/mathias-ellingsen/944-2026-12-10-16-47-00-story-6-8-tilgjengelighet.md)

## 2026-12-10 — Retrospektiv for Epic 6

**Økt:** Kjørte `/bmad-retrospective` (Claude Code) på Epic 6. Jeg ba om en kort retro med fire temaer: notatene i 6.2 som påsto kjøringer som ikke var gjort, avbruddene og bruksgrensen, at frontend nå bare lytter på `127.0.0.1`, og forskjellen fra mockupen som ble rettet i 6.8. Jeg ba også om en kort oppsummering av hele prosjektet som grunnlag for refleksjonsrapporten. KI-en leste speccene, sesjonsloggene, `issues.md` og denne loggen, og kjørte `tsc` og Vitest i PowerShell uten `PYTHONIOENCODING`.

**Hva retroen fant:**
- **Påstand uten bevis i 6.2:** Implementation Notes sa at e2e-pakken, UJ-4, mutasjonene og backend-testene var kjørt før økten ble avbrutt. De var ikke kjørt. Den nye økten kjørte alt på nytt med samme resultat. Det er samme feiltype som i 5.2.
- **Avbruddene:** to økter ble avbrutt (6.2 og 6.8, den siste av bruksgrensen). Ingen kode gikk tapt, fordi arbeidstreet og git viste hva som fantes. Men den avbrutte økten i 6.2 ble ikke logget.
- **127.0.0.1:** frontend lyttet på alle grensesnitt før 6.8. `-H 127.0.0.1` i `dev` og `start` er testet og sett rød uten flagget.
- **Mockupen:** funksjon og tall stemte etter 6.7, men panelrammer, kolonneoverskrifter, aksentfarge og maksbredde manglet. De ble lagt inn i 6.8 og sammenlignet manuelt av meg.

**Resultat:** Dommen er *accepted*. Alle åtte storyene er `done`, `tsc` er ren og Vitest ga 212/212. Tre prosesstiltak er lagt i sprint-status. Epic 6 er satt til `done`. Retroen avsluttes med en kort oppsummering av hele prosjektet til refleksjonsrapporten.

**Åpne punkter:** De tre tiltakene. Tiltak 2 fra Epic 5 kan settes til `done` når jeg bekrefter det.

**Kilder:**
- [Retro-dokument](../_bmad-output/implementation-artifacts/epic-6-retro-2026-12-10.md)
- Sesjonslogg: [.logs/mathias-ellingsen/943-2026-12-10-16-58-00-retro-epic-6.md](../.logs/mathias-ellingsen/943-2026-12-10-16-58-00-retro-epic-6.md)

## 2026-12-10 — Gjennomgang mot sensorveiledningen (del 1)

**Økt:** Ba Claude Code om å lese `Sensorveiledning-del-1.pdf`, gå gjennom repoet mot de sju kriteriene og lage en plan før noe ble endret. Jeg godkjente planen med presiseringer og ba om at den ble gjennomført, med én commit per tema.

**Hva KI-en fant:**
- **README:** manglet skjermbilde, mappestruktur, omfang for v1 og forklaring av hvorfor arbeidet ikke har branches og pull requests. Tittelen og åpningen sa ikke hva appen gjør.
- **Ruff:** 22 funn med standardreglene i ruff 0.17.7: 9 `UP012`, 5 `I001`, 4 `FLY002`, og ett hver av `SIM114`, `ISC004`, `ASYNC221` og `PLW1510`. Fire av dem lå i `src/`, resten i testene.
- **Død kode:** ingen utkommentert kode, ingen TODO eller `console.log` og ingen løse testfiler. `vulture` ga 13 treff.
- **Rotmappa:** tre filer og mapper (`PRODUCT_BRIEF.md`, `tilbakemelding-product-brief.md`, `.docs/`) som ikke hørte hjemme der etter vanlige regler.

**Hva som ble endret:**
- README har ny tittel (PROGNOS), skjermbilde, «Les dette først», omfang for v1 med lenke til PRD-en, mappestruktur, arbeidsmåte uten pull requests, kodekontroll, og testresultatene. Sesjonsloggene og UX-mappa er lagt inn i «Les dette først».
- Alle 22 ruff-funn er rettet (15 med autofiks, 7 for hånd), og `ruff` ligger i dev-avhengighetene.
- Etter plan-godkjenningen sjekket jeg `vulture`-treffene for hånd. Alle er falske: `_utc` er en `field_serializer` som Pydantic kaller, og feltene i `typer.py` settes i pipelinen og leses av API-et, frontend eller testene (`pessimistisk` og `optimistisk` leses bare av F6-testene, som er meningen). Ingen kode ble fjernet.
- `test.skip` i `tilgjengelighet.spec.ts:592` er betinget (bare når maskinen mangler en IPv4-adresse utenom loopback) og har en begrunnelse.
- Frontend har ingen engelsk tekst som brukeren ser. All tekst står i `lib/tekster.ts` på norsk.

**Valg jeg tok:**
- Filene i rotmappa ble bevisst ikke flyttet. De ble lagt der av eller etter faglærerens oppsett, og faglæreren er sensor. De forklares i README i stedet.
- `spikes/` blir der den er og forklares i README.
- Frontend får ingen ESLint. README sier at TypeScript i strict-modus er kontrollen.
- Grenen `revider-product-brief` beholdes og nevnes i README.
- Bård Pettersen nevnes ikke i README.

**Forslag fra KI-en som var feil:**
- KI-en påsto at npm-pakka `cn` var ubrukt og fjernet den. Det var feil: `frontend/lib/utils.ts` importerer `cn/config`. Greppet lette bare etter `from "cn"` og fanget ikke undersiden. Jeg oppdaget feilen før commit, og endringen ble rullet tilbake. Pakka står i `package.json` som før.

**Resultat:** I PowerShell uten `PYTHONIOENCODING`: `uv run ruff check .` uten funn, `uv run pytest` 477 grønne og 1 hoppet over, `npm test` 212/212 og `npx playwright test` 122/122. Etter at testene ble kjørt, er bare README og dokumenter endret.

**Åpne punkter:** Ingen.

**Kilder:**
- Sesjonslogg: [.logs/mathias-ellingsen/936-2026-12-10-21-12-46-sensorveiledning-readme-og-ryddighet.md](../.logs/mathias-ellingsen/936-2026-12-10-21-12-46-sensorveiledning-readme-og-ryddighet.md)
