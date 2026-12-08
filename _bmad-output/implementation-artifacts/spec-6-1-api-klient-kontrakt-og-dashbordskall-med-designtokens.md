---
title: 'Story 6.1: API-klient, kontrakt og dashbordskall med designtokens'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: 'f80dcb2232b38798ac011da9569fdced54536731'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Frontend har bare en plassholderside og standardtemaet fra shadcn. Det finnes ingen API-klient, ingen zod-kontrakt mot backend, ingen felles formatering av tall og datoer og ingen faste tekster. Storyene 6.2–6.8 trenger alt dette.

**Approach:** Legg grunnmuren slik AD-9, AD-12 og UX-DR1–6, 24, 27, 28 og 30 beskriver den. Det betyr zod-skjema og klient i `lib/api/`, spørringer med TanStack Query, `lib/format.ts`, `lib/tekster.ts`, designtokens i `globals.css` og et dashbordskall i `app/page.tsx` med landemerker og tomme plasser for panelene. Skallet henter ingen data ennå.

## Boundaries & Constraints

**Always:**
- Nye pakker: bare `zod` og `@tanstack/react-query`, som AD-12 og arkitekturen bestiller (zod 4.6.x og TanStack Query 5.108.x), pinnet med `~` (`tests/oppsett.test.ts:26-38`). Recharts kommer først i 6.5.
- **UX-DR5 (beslutning fra Mathias 2026-12-08, R1):** shadcn `input` og `select` legges ikke til i 6.1, fordi ingen av dem brukes her. 6.1 setter tokenet `--input` til #767C85, og det er tokenet shadcn bruker som kant (`border-input`). Storyen som tar komponenten i bruk, legger den til og sjekker kanten: `select` i 6.2 (datasettvelgeren) og `input` i 6.4 (søk).
- `skjema.ts` bruker `z.strictObject`, slik at et felt som er lagt til eller har fått nytt navn i backend, får kontrakttesten til å feile. Literal-verdiene er kopiert fra `backend/src/prognos/domene/typer.py`.
- Klientens utfall er en diskriminert union: `ok` (data), `rapport` (status + `Valideringsrapport`), `ingen_kontakt`, `tidsavbrudd` (klientens grense på 120 s) og `feil` (status + `detail` fra et gyldig `{detail}`-svar, for eksempel 404). Hvordan `feil` vises, avgjøres i 6.3 og 6.5.
- Grensen er `KLIENTFRIST_MS = 120_000` i `klient.ts`. Den er en `AbortController` med `setTimeout`, så testene kan bruke falske timere.
- **Kontrakttesten (beslutning fra Mathias 2026-12-08):** `npm test` skal ikke kreve at backend allerede kjører. Kontrakttesten er en del av `npm test` og starter backend selv mot en midlertidig database. Den starter `uv run python -m prognos --db <tmp> --port 8001` fra `backend/` med seed, venter på `/api/health` og stopper hele prosesstreet etterpå (`taskkill /T /F` på Windows). Port 8001 brukes, så en backend som kjører på 8000, ikke er i veien.
- Tekster: alle radene i *Faste tekster* og *Øvrige faste tekster* i EXPERIENCE.md (L73–137) ordrett, i tillegg til «PROGNOS – dashbord», «udefinert» og «ingen backtest». Unntakene er tekstene backend eier: avvisningsmalene, advarselslinjen om nullutfylling og 409-teksten.
- Kun lys modus. `.dark` og `@custom-variant dark` fjernes. Skyggeutilitetene nulles (`--shadow-*: initial`), og radius `lg` og `xl` settes til 4 px.

**Never:** Ingen datahenting i skallet, ingen route handlers og ingen Server Actions. Ingen beregning eller sortering i frontend. Ingen endring i backend eller i `next.config.ts`. Ingen miljøvariabler eller absolutte URL-er under `lib/`. Topplinjens innhold, rapporten og panelene hører til 6.2–6.7. Mal for `aria-label` på grafen ved nivå *ingen* finnes ikke i EXPERIENCE.md og avgjøres i 6.5.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Gyldig data | 200 + svar som passer skjemaet | `ok` med parsede data | N/A |
| Rapport | 201/400/409/413/422/500 med gyldig `{rapport}` | `rapport` med status | N/A |
| Detaljfeil | 404 med `{detail: str}` | `feil` med status og melding | N/A |
| Ingen kontakt | `fetch` kaster, ikke-JSON, skjemafeil, 502/503/504 | `ingen_kontakt` | aldri unntak ut av klienten |
| Tidsavbrudd | ingen svar etter 120 s | `tidsavbrudd` | forespørselen avbrytes |
| Produkt-ID | `P/1`, `P 1`, `Kjøttboller` | stien har `encodeURIComponent(produkt_id)` | N/A |
| WAPE null | `null` | «–» | aldri «0» |

</frozen-after-approval>

## Code Map

- `frontend/package.json` -- legg til `zod` og `@tanstack/react-query`. `next` står fortsatt eksakt på 16.4.6.
- `frontend/tests/oppsett.test.ts:26-38,88-97` -- pinneregelen og forbudet mot `process.env`, `http://` og `https://` under `app/`, `components/` og `lib/`. Må fortsatt være grønn.
- `frontend/vitest.config.ts` -- miljø `node`, `tests/**/*.test.ts`. Uendret.
- `frontend/app/globals.css` -- standardtemaet fra shadcn (oklch, `.dark`). Byttes til tokenene i DESIGN.md L10–79 (18 farger, 6 typografiroller, radius, layoutmål).
- `frontend/components/ui/button.tsx:7,19` -- `focus-visible:ring-ring/50` og `ring-3` fjernes. Fokusringen settes globalt i `globals.css` (DESIGN L85–89).
- `frontend/app/layout.tsx` -- `lang="nb"` finnes. Ingen providere her.
- `frontend/app/page.tsx` + `frontend/e2e/forside.spec.ts` -- plassholderen og testen erstattes.
- `backend/src/prognos/api/skjema.py`, `domene/typer.py:10-21,77-92`, `api/feil.py` -- kilden for zod-kopien. Bare GET-rutene svarer med `{detail}`.
- `backend/src/prognos/__main__.py:14-31` -- `--db` og `--port`. Seed skjer ved tom database (`oppstart.py:66`), og seed-datasettet dekker `backtest_nivaa` `ingen`, `sesongnaiv` og `begge`.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/package.json` -- `npm install zod@~4.6 @tanstack/react-query@~5.108`. Sjekk at versjonene får `~` -- AD-12.
- [x] `frontend/lib/api/skjema.ts` -- zod-kopi for helse, opplasting (`OpplastingSvar`, `RapportSvar`), `DatasettElement[]`, `DatasettSvar`, `ProduktElement[]`, `ProduktDetaljSvar` og `{detail}`. Typene eksporteres med `z.infer` -- AD-9.
- [x] `frontend/lib/api/klient.ts` -- `hentHelse`, `lastOpp(fil)`, `hentDatasett`, `hentDatasettDetalj(id)`, `hentProdukter(id)` og `hentProdukt(id, produkt_id)`. Hver av dem tar valgfri `fetch` for testene og bare relative `/api/...` -- AD-12.
- [x] `frontend/lib/api/sporringer.ts` -- `noekler` (de fire faste) og hooks med `staleTime: Infinity`. Utfall som ikke er `ok`, kastes som en typet feil med utfallet, slik at komponentene får det i `error`.
- [x] `frontend/lib/format.ts` -- `formaterAntall`, `formaterWape` (null → «–»), `formaterDekning`, `formaterMaaned` («2026-11» → «nov. 2026») og `formaterTidspunkt` (ISO med `Z` og mikrosekunder → «13.11.2026 kl. 09.42», bygd med `formatToParts` i `Europe/Oslo`).
- [x] `frontend/lib/tekster.ts` -- faste strenger som konstanter og malene som funksjoner: `oppsummering(n,k)`, `fordeling`, `prognoseOverskrift`, `dommerTekst` (oppslag per `Dommer`), `wapeOversikt(x,y,n,m)`, der x og y kommer ferdig formatert fra `format.ts`, og m = 0 gir egen tekst. Også `antallFeil`, `kunneIkkeHente`, `ingenTreff`, `viserAv`, `visAdvarsler` og `grafAriaLabel`.
- [x] `frontend/app/globals.css` + `button.tsx` -- tokens, `@theme inline`-mapping, typografi som `--text-<rolle>` med line-height og font-weight, `tabular-nums` på `body`, global `:focus-visible` og `--input` = #767C85.
- [x] `frontend/app/page.tsx` -- `'use client'` med `QueryClientProvider` (`useState`), `<header>` (min-høyde 56 px, ordmerket «PROGNOS»), `<main>` med `<h1 className="sr-only">` og tomme, merkede plasser (`data-omraade`) for rapport, produktliste, graf, scenario, backtest, detaljer og WAPE i grid etter DESIGN L217–247.
- [x] `frontend/tests/format.test.ts`, `klient.test.ts`, `tekster.test.ts`, `tema.test.ts` (leser `globals.css` og sammenligner med en uavhengig liste med 18 hex-verdier, og sjekker at `.dark`, `ring-ring/50` og `shadow-` ikke finnes) og `kontrakt.test.ts` -- se AC.
- [x] `frontend/e2e/forside.spec.ts` -- header, main og den skjulte h1-en.
- [x] `README.md:85-95` -- `npm test` krever ikke at backend kjører. Den starter selv en backend på 8001 mot en midlertidig database, og krever `uv`.

**Acceptance Criteria:**
- Gitt `format.ts`, når Vitest kjører, så gir 1110 «1 110» (U+00A0), 0,074 «7,4 %», 0,24 «24,0 %», 0,8333 «83 %», null «–», «2026-11» «nov. 2026», «2026-05» «mai 2026», `2026-11-13T08:42:00.123456Z` «13.11.2026 kl. 09.42» og `2026-07-13T07:42:00Z` «13.07.2026 kl. 09.42» (sommertid). Forventningene er skrevet som konstanter i testen.
- Gitt `klient.ts`, når hver rad i matrisen spilles av med en falsk `fetch`, så blir utfallet riktig, og 120 s med falske timere gir `tidsavbrudd`.
- Gitt `tekster.ts`, når malene kalles, så gir n = 1 «1 produkt godkjent», k = 0 ingen «flagget»-del, og m = 0 sin egen tekst. Ingen tekst inneholder «!».
- Gitt en ny backend med seed, når kontrakttesten kaller alle seks endepunktene (også POST med `syntetisk.csv` som gir 201, og en avvist fil som gir 422), så parses svarene med zod uten feil. Det gjelder også produkter med `backtest_nivaa` `ingen`, `sesongnaiv` og `begge`.
- Gitt dashbordet, når Playwright åpner `/`, så finnes `<header>`, `<main>` og en skjult h1 med «PROGNOS – dashbord».
- R2: hvert AC er sett rødt med en konkret mutasjon, og mutasjonene føres i Implementation Notes: feil skilletegn eller tidssone i `format.ts`, 503 klassifisert som `feil`, `encodeURIComponent` fjernet, et felt fjernet fra et zod-objekt, en hex-verdi endret, og h1 fjernet.

## Implementation Notes

**Tolkninger:**
- `rapport`-utfallet har feltet `datasett_id` (tallet ved 201, ellers `null`). Matrisen fører 201 under `rapport`, men 6.2 trenger id-en til det nye datasettet. 201 med et svar som ikke passer `OpplastingSvar`, blir `ingen_kontakt` (skjemafeil).
- En kropp som verken passer skjemaet, `{rapport}` eller `{detail}`, gir `ingen_kontakt` også ved 4xx/5xx.
- `button.tsx`: i tillegg til `ring-3` og `ring-ring/50` er `outline-none` fjernet (ellers overstyrer den den globale fokusringen), og alle `dark:`-klasser er fjernet. Uten `@custom-variant dark` faller Tailwind 4 tilbake til `prefers-color-scheme: dark`, så de ville ellers slått inn når Windows står i mørk modus. Ringene i `aria-invalid` og `destructive` er også fjernet (box-shadow).
- `globals.css`: shadcn-tokenene DESIGN.md ikke nevner (card, popover, secondary, muted, accent med foreground), beholdes med shadcn-verdiene. `sidebar-*`, `chart-1`–`chart-5` og `--radius` er fjernet, fordi ingenting bruker dem (R1). Layoutmålene ligger som `--spacing-*` med DESIGN-navnene.
- `sporringer.ts` eksporterer også `*Sporring`-fabrikkene (`queryOptions`), slik at `prefetchQuery` i 6.4 kan bruke de samme nøklene. Hooks uten id (eller med tom `produkt_id`) bruker `skipToken` som `queryFn`, så heller ikke `refetch()` henter noe (rettet etter review). TanStack-standarden `retry: 3` er ikke endret (ikke bestilt). 6.3 må vurdere den, siden *Ingen kontakt* ellers vises først etter omtrent 7 s.
- Prosenttegnet kommer med hardt mellomrom (U+00A0) fra `Intl`, også i «7,4 %».
- Pinning: `zod ~4.6.7` og `@tanstack/react-query ~5.108.7` (installert versjon, samme form som de andre pakkene).

**R2, mutasjoner som er sett røde (kjørt og tilbakestilt):**
- `format.ts`: `timeZone: "Europe/Oslo"` → `"UTC"` gir 3 røde. «kl. 09.42» → «kl. 09:42» gir 3 røde. `nb-NO` → `en-US` i antall gir 6 røde.
- `klient.ts`: 503 tatt ut av settet (blir `feil`) gir 1 rød. `encodeURIComponent` fjernet gir 3 røde. Fristen `KLIENTFRIST_MS + 1` gir 1 rød.
- `tekster.ts`: entall ved `n === 0` gir 2 røde. `k < 0` gir 1 rød. `m === -1` gir 1 rød. «Lukk!» gir 1 rød (utropstegn).
- `skjema.ts`: `rang` fjernet fra `ProduktElement` gir rød kontrakttest («Unrecognized key: "rang"»). `dekning` som streng gir 1 rød.
- `globals.css`: `--input` byttet til #D9DCE0 gir 1 rød.
- Etter review: `klient.ts` tilbake til gammel 201-logikk (201 uten gyldig `OpplastingSvar` faller til `svar.ok`) gir 1 rød (`201 med rapport uten datasett_id gir ingen_kontakt`).
- Etter review: `Advarsel.maaneder` som `z.array(z.int())` gir rød kontrakttest (hullmåned gjennom `lastOpp`, 1 rød). `spawn("uv-finnes-ikke")` gir straks «Kunne ikke starte backend med uv: … ENOENT» i stedet for å vente i 180 s. En annen server som svarer på 8001 før oppstart gir «Port 8001 svarer allerede på /api/health …», og ingen test kjører mot den.
- Etter review: «Prøv igjen» → «Prøv på nytt» gir 1 rød (ordrett kopi). Utropstegn i m = 0-teksten gir 2 røde. En ny `components/ui/proeve.tsx` med `outline-none`, `dark:` og `shadow-` gir 3 røde i `tema.test.ts`.
- `page.tsx`: h1 fjernet gir rød Playwright-test (forventet 1, fikk 0).

**Målt 2026-12-08 (PowerShell, `PYTHONIOENCODING` fjernet):** `npm test` 10,4 s, 117 tester, kontrakttesten med backendoppstart, seed og én opplasting er nesten hele tiden. `npx playwright test` 6 grønne. `npx tsc --noEmit` uten feil. `uv run pytest` 477 grønne, 1 hoppet over, 161 s (164 s totalt), under utgangspunktet 165 s. Etter kontrakttesten lytter ingenting på 8001 og den midlertidige databasen er slettet.

## Spec Change Log

## Review Triage Log

Runde 1 (blind = Blind Hunter, kant = Edge Case Hunter, vg = Verification Gap).

| # | Lag | Funn | Dom | Bevis | Rute |
|---|---|---|---|---|---|
| 1 | blind, kant | 201 med `{rapport}` uten `datasett_id` gir `ok` fra `lastOpp`, ikke `ingen_kontakt` som Implementation Notes sier | low | `kall` faller i `svar.ok`-grenen, og `RapportSvar` passer. Backend sender aldri dette i dag, men rettelsen er én gren. | patch |
| 2 | blind | `lastOpp` har `ok` i typen | low | Sant, men egen utfallstype er mer overflate enn feilen er verdt. | avvist |
| 3 | blind | Ingen test for 201 med feil kropp | low | Samme rotårsak som 1. | patch (med 1) |
| 4 | blind | Kontrakttesten kjører aldri 201 gjennom `lastOpp` | low | Bare `raa` + `parse` for 201. Ekte 201 er ikke prøvd mot klassifiseringen. | patch (med 21) |
| 5 | blind, kant | Port 8001 opptatt gir test mot gammel backend | medium | `beforeAll` godtar første `/api/health` som svarer. En foreldreløs backend fra et avbrutt løp gir grønt mot feil database. | patch |
| 6 | blind, kant | Opprydding: WAL-filer, mappa blir liggende, feil svelges | low | Backend bruker ikke WAL (ingen `journal_mode` i `backend/src`). Mappa `prognos-kontrakt` blir liggende. Rettelsen er ett kall. | patch |
| 7 | blind, kant | `datasettId` avhenger av testrekkefølgen | low | Kjørt alene treffer testene `/api/datasets/undefined`. Flytting til `beforeAll` er direkte. | patch |
| 8 | blind | Bufferbiter dekodes hver for seg | low | `utskrift += d` deler UTF-8-tegn over biter. Tegnsettregelen i AGENTS.md. | patch |
| 9 | blind, kant, vg | `invalidateQueries(['datasett'])` treffer også `['datasett', id]` | low | Ingen invalidering i 6.1. Nøkkelformen er bestilt i AD-12. 6.2 må bruke `exact: true`. | defer |
| 10 | blind, kant | `retry: 3` gir *Ingen kontakt* etter ~7 s og prøver 404 på nytt | medium | Ingen komponent bruker hookene i 6.1. Intent: «Hvordan `feil` vises, avgjøres i 6.3 og 6.5». | defer |
| 11 | blind | `rounded-2xl`+ faller til Tailwind-standard | low | Ingen fil bruker dem (grep). Speccen bestiller bare `lg` og `xl` (R1). | avvist |
| 12 | blind | Fokus-/skyggevakten sjekker bare `button.tsx` | low | `select` og `input` kommer i 6.2 og 6.4 med `outline-none`/`ring-3`. Å la vakten lese alle filer i `components/ui/` er en direkte endring. | patch |
| 13 | blind | `shimmer` i `shadcn/tailwind.css` bruker `@variant dark` | low | Ingen bruker `shimmer`. Rettelsen krever ny konfig uten bestilling. | avvist |
| 14 | blind | Faste tekster er ikke testet mot en uavhengig kopi | low | Kontrollert for hånd nå: alle stemmer med EXPERIENCE.md L73–137. Uten test kan en senere skrivefeil gå gjennom. | patch |
| 15 | blind | Action item i sprint-status satt til `done` for tidlig | false | Tiltaket er regelen i AGENTS.md, og den er skrevet (samme diff). Det er ikke denne reviewens kjøring. | avvist |
| 16 | blind | Nytt innslag i `deferred-work.md` mangler `decided` | low | Beslutningen står under `evidence`. Direkte retting. | patch |
| 17 | blind | `--spacing-min-viewport` er ubestilt (R1) | false | `min-viewport` står i DESIGN.md. | avvist |
| 18 | blind, kant | `formaterMaaned`/`formaterTidspunkt` kaster ved ugyldig input | low | Backend lager alltid `ÅÅÅÅ-MM`, og zod sjekker `opplastet` som ISO. Vakten ville lagt til grener. | avvist |
| 19 | kant | `produkt_id` = `""` gir henting av `/products/` | low | Kallerne sender `null`. Betingelsen `!!produkt_id` er direkte. | patch |
| 20 | kant | `refetch()` på deaktivert hook henter `/api/datasets/-1` | low | `refetch` ser bort fra `enabled`. `skipToken` er TanStacks egen løsning. | patch |
| 21 | vg | `Advarsel` er aldri parset ikke-tom mot ekte backend | medium | Alle rapportene i testene har `advarsler: []`. Feil feltnavn ville vist *Ingen kontakt* ved hull i data. | patch |
| 22 | kant | `uv` mangler gir ubehandlet `error`-hendelse | low | `spawn` uten `error`-lytter. Lytteren er én linje. | patch |
| 23 | kant | «!»-sjekken kaller malene bare med 1 | low | m = 0-teksten blir aldri sjekket. | patch (med 14) |
| 24 | vg | `sporringer.ts` har ingen test | medium | Grep finner ingen import i testene. Første bruker er 6.2/6.3. | defer |
| 25 | vg | `timeZone: "UTC"` i `formaterMaaned` blir ikke rødt i Oslo | low | Midnatt UTC er samme dag i UTC+1/+2. Brukerne er i Norge, og en test i annen tidssone krever nytt testoppsett. | avvist |
| 26 | vg | `%2F` gjennom proxyen er ikke prøvd | false | Bestilt som Playwright-test i 6.4. Ikke et hull i 6.1. | avvist |

## Design Notes

`npm test` blir tregere fordi seed kjører pipelinen. Tiden måles og føres i Implementation Notes. Tiltak 2 fra Epic 5 gjelder backend-pakken. Den endres ikke her, men tiden måles likevel én gang.

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- alle Vitest-testene er grønne, også kontrakttesten.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd backend; uv run pytest` -- grønn, tiden er notert (165 s er utgangspunktet).
