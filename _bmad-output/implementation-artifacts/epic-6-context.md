# Epic 6 Context: Dashbord på én side

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Kari skal kunne gjøre hele arbeidsflyten i nettleseren: laste opp en CSV, lese valideringsrapporten, se produktene med de svakeste prognosene øverst, søke, se graf med historikk, prognose og spenn, lese scenarioer og backtest, se WAPE-oversikten og åpne lagrede datasett igjen. Alt skal virke med tastatur og skjermleser og uten nett. Backend er ferdig etter Epic 5 og leverer alle tall, flagg, dommere og rekkefølger ferdig beregnet og lagret. Frontend (Next.js 16.4.6 i `frontend/`) er et rent presentasjonslag: den henter, formaterer og filtrerer, men regner aldri ut prognoser, metrikker, summer eller rekkefølge. Epicen fullfører FR-18–FR-22 og FR-26, F10, NFR-4 og NFR-6, og alle UX-DR1–UX-DR30 er akseptansekriterier i storyen for sin skjermdel.

## Stories

- Story 6.1: API-klient, kontrakt og dashbordskall med designtokens
- Story 6.2: Topplinje, opplasting og valideringsrapport
- Story 6.3: Rapport ved feilet kjøring, opptatt tjeneste, tidsavbrudd og ingen kontakt
- Story 6.4: Produktliste med de svakeste øverst og søk
- Story 6.5: Graf med historikk, prognose og spenn
- Story 6.6: Scenariotabell, backtest-tabell og detaljer per opprinnelse
- Story 6.7: WAPE-oversikt for alle produkter
- Story 6.8: Tilgjengelighet, responsiv layout og hele arbeidsflyten

## Requirements & Constraints

- **Ingen beregning i frontend.** Listen kommer sortert på `rang` og sorteres aldri på nytt. Scenariototaler, WAPE, dekning, dommer, flagg, `liste_wape` og `sammendrag` vises uendret fra API-et. Backtest-tilstand velges bare ut fra `backtest_nivaa`, og grensene 12/18/24/30 finnes ikke i frontend.
- **Søk** filtrerer i klienten med `produkt_id.toLowerCase().includes(sok.toLowerCase())`, beholder rekkefølgen, og valgt produkt blir stående i graf og tabeller selv om det faller utenfor filteret.
- **Rapportvarianter:** godkjent (sammenfoldet oppsummering, fordelingslinje, advarsler ved n > 0), *Fil avvist*, *Kjøring feilet* (`kjoring`, `uventet`, `tidsavbrudd` fra backend, eller klientens 120 s-grense), *Opplasting pågår allerede* (409) og *Ingen kontakt med backend*. Røde varianter beholder forrige valgte datasett i hele dashbordet. «Lukk», ny opplasting eller nytt datasettvalg fjerner feilen.
- **Meldinger i rapporten eies av backend** og vises uendret. 409-teksten er «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.» (beslutningsloggen 2026-12-03 går foran den eldre teksten i EXPERIENCE.md). Backendens tidsavbrudd (110 s) gir backendens melding, ikke klientens tekst om to minutter.
- **Filstørrelse:** frontend sjekker størrelsen før opplasting mot en konstant lik `MAKS_FILSTOERRELSE` = 10 485 760 byte. For stor fil sender ingen forespørsel og viser *Fil avvist* med «Fila er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen.» ordrett. POST kan ellers svare 201, 400, 409, 413, 422 og 500, alle med `{rapport}`.
- **Norsk overalt (NFR-4):** ingen engelske brukertekster utover ETS, WAPE og P10/P50/P90. Ingen utropstegn og ingen anbefalinger. Scenarionavnene er hovedord, P-navnene bare forklaring.
- **Etterprøvbarhet (NFR-5):** detaljtabellen per opprinnelse viser Σ faktisk og Σ avvik fra `metrikk`, slik at WAPE kan regnes etter.
- **Testdekning (NFR-6):** F1–F14 skal hvert ha minst én grønn automatisk test, med sporbarhetstabell i README eller `docs/`. README lister alle testkommandoene. NFR-1 (UJ-1 uten nett, med sensors egen CSV) kontrolleres også manuelt og føres i sesjonsloggen med dato og maskin. NFR-4-sjekken bruker en liste med forbudte engelske ord («Upload», «Loading», «Error», «Forecast») mot synlig tekst.
- **Prosessregler som gjelder her:** R1 (hver ny avhengighet eller konfiglinje må være bestilt i speccen eller verktøyets mal), R2 (AC-tester skal være sett røde, også `encodeURIComponent`-testen), R3 (nye kommandoer kjøres i PowerShell). Tiltak fra Epic 5: mål tiden for backend-pakken etter hver story og før funn ved mer enn 2× fra 165 s.

## Technical Decisions

- **Én klientkomponent** i `app/page.tsx`. Ingen route handlers, ingen Server Actions, ingen Server Components som henter data.
- **`lib/api/klient.ts`** er eneste vei til API-et, bare relative `/api/*`, svar parses med zod. Klassifisering: gyldig `{rapport}` → rapport. Nettverksfeil, ikke-JSON, skjemafeil og 502/503/504 → *Ingen kontakt*. Avbrudd etter 120 s → *Kjøring feilet* med tidsavbruddsteksten. `produkt_id` kodes med `encodeURIComponent` (må tåle `P/1`, `P 1`, `Kjøttboller` gjennom proxyen).
- **`lib/api/skjema.ts`**: håndskrevet zod-kopi av Pydantic-skjemaene for alle seks endepunktene, norsk snake_case uten alias. Kontrakttest i Vitest mot ekte backend med midlertidig database og seed.
- **`lib/api/sporringer.ts`**: TanStack Query med nøklene `['datasett']`, `['datasett', id]`, `['produkter', id]`, `['produkt', id, produkt_id]` (`id` tall, `produkt_id` streng), `staleTime: Infinity`. Godkjent opplasting invaliderer bare `['datasett']`.
- **`lib/format.ts`** er eneste sted som formaterer: antall med `Intl.NumberFormat('nb-NO')` (hardt mellomrom), WAPE i prosent med én desimal, dekning i hele prosent, `null` → «–» (aldri 0), måneder som «nov. 2026» i graf og tabeller og `ÅÅÅÅ-MM` i rapporten, `opplastet` (UTC med `Z`) i `Europe/Oslo` som «13.11.2026 kl. 09.42».
- **`lib/tekster.ts`**: alle faste tekster fra EXPERIENCE.md ordrett, maler som funksjoner (entall/flertall, m = 0, `aria-label` for grafen ved nivå *ingen*).
- **Proxy og nett (AD-11):** rewrite til `http://127.0.0.1:8000`, `proxyTimeout: 130000`, `agentUpgrade: false`, `proxyClientMaxBodySize: 11 MB` ligger alt i `next.config.ts`. Next eksakt 16.4.6, bare systemfonter, ingen CDN, ingen CORS, ingen miljøvariabler.
- **Stack som skal inn (bestilt av arkitekturen):** TanStack Query 5.108.x, zod 4.6.x, Recharts 3.11.x (brukes direkte, ikke shadcn `chart`). shadcn/ui, Lucide, Tailwind 4.3.x, Vitest 5.1.x og Playwright 1.65.x finnes.
- **Øktminne** for åpne tabeller (historikk, detaljer per opprinnelse) med `sessionStorage` i try/catch.
- **Testoppsett:** rene funksjoner (`format.ts`, `klient.ts`, zod) med Vitest. Komponenter med Playwright mot ekte backend med seed, startet av `webServer` med `--db` mot midlertidig fil. Feiltilstander (409, 500, tidsavbrudd, ingen kontakt, feil i produktdetalj) lages med `page.route`. Stopp backend og frontend før `npx playwright test`. Testfila `backend/tests/data/ets_taper.csv` fra Story 5.3 brukes for *ETS taper*.

## UX & Interaction Patterns

- **Uttrykk:** rolig og Excel-nært, bare lys modus. Fargetokens fra DESIGN.md som CSS-variabler, systemfontstakk, typografiroller (title 16/600 … caption 12/400), `tabular-nums` og høyrejusterte tall, radius 2 px og 4 px, ingen skygger eller gradienter. Global fokusring 2 px heltrukken `ring` med 2 px offset. `Input` og `Select` har kanten `{colors.input}`. `min-height` på elementer med tekst.
- **Layout:** topplinje (ikke festet) → rapport rett under → venstre produktliste (300 px, 260 px ved 1024–1279, sticky med egen scroll) → graf (360 px, 300 px under 800 px høyde), scenario- og backtest-tabell, detaljer i full bredde → WAPE-linje festet nederst fra 1024 px med `scroll-padding-bottom`. Under 1024 px én kolonne, liste med `max-height: max(50vh, 240px)`, vannrett scroll bare i navngitte fokuserbare regioner.
- **Kjøring pågår:** app-roten `inert` med hvitt slør, lasteboks utenfor app-roten med fokus og tekst i en `role="status"`-region som alltid finnes. Ingen avbrytknapp. Spinner står stille med `prefers-reduced-motion`.
- **Datasett byttes:** ingen slør, `Skeleton` og `aria-busy="true"` på rapport, liste og WAPE-linje, så autovalg av første produkt. **Produktdetalj lastes:** forrige produkt står i 150 ms, så `Skeleton`. **Kunne ikke hentes:** «Kunne ikke hente data for {produkt_id}» og «Prøv igjen», tabellene tomme.
- **Produktliste:** `<nav aria-label="Produkter">` med `listbox` «Produkter, svakeste først», roving tabindex, *selection follows focus*, Home/End, tilgjengelig navn som «P-109, WAPE 24,0 %, flagg: ETS taper», detaljhenting 200 ms etter siste piltast og `prefetchQuery` for naboene. Flagg har Lucide-ikon (`aria-hidden`) og tekst, aldri rødt.
- **Fokus og annonsering:** etter kjøring går fokus til rapportoverskriften (`<h2>`), etter «Lukk» til **Last opp CSV**, ved *Ingen kontakt* til teksten. Resultat annonseres med fokusflytting, ikke `aria-live` eller `role="alert"`. Fokus havner aldri på `<body>`. Hopplenke «Hopp til produktlisten» først i tab-rekkefølgen.
- **Landemerker og tabeller:** `<html lang="nb">`, `<header>`, `<main>` med skjult `<h1>` «PROGNOS – dashbord», `<h2>` i hvert panel. Ekte `<table>` med `<caption>`, `scope="row"`/`scope="col"`, ikke tabstopp. Grafen er `role="img"` med `aria-label` etter malen, uten tastaturinteraksjon og uten animasjon.
- **Utseende etter mockupen `key-dashbord.html` (1280 × 720):** hvert panel har 1 px ramme i `{colors.border}`, `{rounded.md}` og en grå overskriftslinje i `{colors.surface-subtle}` med kantlinje under (`panel`/`panel-header`, 16 px innvendig luft og 16 px mellomrom). Produktlisten har kolonneoverskriftene «Produkt» og «WAPE» over radene (`.plist-head`). Lenkeknappene «Vis historikk som tabell» og «Vis detaljer per opprinnelse» har aksentfargen `{colors.primary}` (`button-link`). Innholdet har maksbredden 1280 px. Sammenligningen kontrolleres også manuelt og føres i sesjonsloggen.
- **Forbudt:** modaler, bekreftelsesdialoger, toast, uendelig scrolling, grafanimasjoner, trafikklysfarger, KPI-kort og mørk modus.

## Cross-Story Dependencies

- Story 6.1 legger grunnlaget (klient, zod, spørringer, format, tekster, tokens, skall) som alle de andre bygger på.
- Story 6.2 lager den røde rapporten og «Lukk» slik at 6.3 kan gjenbruke dem for de andre feilvariantene. *Datasett byttes* innføres i 6.2 og gjentas for listen i 6.4 og WAPE-linjen i 6.7.
- Story 6.4 eier valgt produkt i dashbordets tilstand. 6.5 og 6.6 leser det, og 6.6 fullfører FR-19 og FR-26 (graf og tabeller følger valget, også utenfor filteret). Laste- og feiltilstanden for produktdetalj innføres i 6.5 og utvides til tabellene i 6.6.
- Story 6.8 samler hele arbeidsflyten (UJ-1–UJ-4), tab-rekkefølge, responsiv layout (1280 × 720, 1280 × 1080 og 320 × 256), NFR-4-sjekken og sporbarheten for F1–F14, og forutsetter at 6.1–6.7 er ferdige. Utseendepunktene etter mockupen (panelrammer, overskriftslinjer, kolonneoverskrifter i listen, aksentfarge på lenkeknapper, maksbredde) endrer panelene som ble bygget i 6.1–6.7, og testene derfra skal fortsatt være grønne.
- Avhenger av Epic 3–5: API-et med `{rapport}`, `rang`, `liste_wape`, `backtest_nivaa`, `dommer`, `scenariototal`, `metrikk` og `sammendrag` er ferdig og skal ikke endres for å passe frontend.
