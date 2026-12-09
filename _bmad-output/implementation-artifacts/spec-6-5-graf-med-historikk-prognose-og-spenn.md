---
title: 'Story 6.5: Graf med historikk, prognose og spenn'
type: 'feature'
created: '2026-12-09'
status: 'done'
baseline_commit: '7eddb4c0c7eca4b08e78b6ce323fd3890b179310'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `data-omraade="graf"` er tomt. Kari ser ikke historikken, prognosen eller spennet for valgt produkt. Feil ved henting av produktdetaljen vises heller ikke (utsatt fra 6.4, `deferred-work.md`).

**Approach:** Et grafpanel med Recharts viser detaljen fra `useProdukt` med panelhode, forklaring, historikktabell og tilstandene *Produktdetalj lastes* og *kunne ikke hentes*. Akseptkriteriene og testlisten for Story 6.5 i `epics.md` gjelder ordrett.

## Boundaries & Constraints

**Always:**
- Data vises uendret fra API-et. Det eneste grafen legger til, er at P10, P50 og P90 for siste faktiske måned settes lik `antall`, slik at båndet og P50 henger sammen med historikken. Summene i `aria-label` kommer fra `scenariototal`.
- Stil fra DESIGN.md: historikk 2 px heltrukket i `chart-history`, P50 2 px stiplet `6 4` i `chart-forecast`, bånd med fyll i `chart-band` og P10/P90-kanter 1 px i `chart-band-edge`, markør i `chart-horizon` med «Prognose →» (→ `aria-hidden`) i `muted-foreground`. Y-aksen fra 0, bare horisontalt rutenett, `isAnimationActive={false}` på alle serier. Høyde 360 px, eller 300 px når vinduet er lavere enn 800 px.
- Grafen er `role="img"` med `aria-label` og kan ikke fokuseres. Tooltipen viser «Faktisk» for historiske måneder og Pessimistisk, Forventet og Optimistisk for prognosemåneder. Esc skjuler den til neste pekerbevegelse.
- Nivå *ingen*: bare historikklinjen og «Ingen prognose: under 12 måneders historikk» midt i grafen, ingen undertekst og ingen forklaring for P50 og spenn. `aria-label` er malen «Historikk for {produkt_id} fra {måned} til {måned}. Ingen prognose: under 12 måneders historikk.» i `tekster.ts` (avgjort av Mathias 2026-12-09, beslutningsloggen).
- Historikktabellen: «Vis historikk som tabell» / «Skjul historikktabell», kolonnene Måned og Faktisk, nyeste øverst, « (fylt inn)» etter tallet når `utfylt`. Åpen/lukket ligger i `sessionStorage` med try/catch og gjelder på tvers av produkter.
- *Produktdetalj lastes*: forrige detalj står i 150 ms, så `Skeleton` med `aria-busy="true"`. *Kunne ikke hentes*: dempet linje midt i grafområdet med `kunneIkkeHente(produkt_id)` og «Prøv igjen», som henter på nytt. Feilen gir ikke *Ingen kontakt* i rapporten.

**Never:** Ingen endring i backend, `klient.ts`, `skjema.ts` eller `next.config.ts`. Scenario- og backtest-tabell, responsiv layout under 1024 px og WAPE-linjen hører til 6.6–6.8. Ingen ny avhengighet utover `recharts@~3.11` (bestilt i arkitekturen, R1). Ingen shadcn `chart`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| ets-produkt | P-101 | linje, stiplet P50, bånd, markør, «ETS · 6 måneder fram» | N/A |
| sesongnaiv | P-122 (15 mnd) | «Sesongnaiv baseline · 6 måneder fram» | N/A |
| nivå ingen | P-121 (8 mnd, 2026-03–2026-10 i `testdata/syntetisk.csv`) | bare historikk + fast tekst, ingen undertekst. `aria-label` er ordrett «Historikk for P-121 fra mars 2026 til okt. 2026. Ingen prognose: under 12 måneders historikk.»: datoene er skrevet inn i testen som konstanter fra `syntetisk.csv`, ikke lest fra API-et eller koden (R2) | N/A |
| Bytte av produkt | detaljen er treg | forrige står ≥ 150 ms, så `Skeleton` + `aria-busy` | N/A |
| Detalj feiler | `page.route` 500 | «Kunne ikke hente data for P-…» + «Prøv igjen» | «Prøv igjen» → ny GET, grafen vises |
| Utfylte måneder | fil med hull | rad med « (fylt inn)», nyeste øverst | N/A |

</frozen-after-approval>

## Code Map

- `frontend/components/dashbord.tsx` -- `useProdukt(valgtId, hentProdukt)` (L132) brukes ikke ennå. Send resultatet og `refetch` til grafpanelet i `data-omraade="graf"` (L307). `visHentefeil` og `lukk` skal ikke ta med produktdetaljen.
- `frontend/components/graf.tsx` (ny) -- panelet: `<section>` med `<h2>` (`prognoseOverskrift`), `PROGNOSE_UNDERTEKST`, grafen, forklaringen, historikktabellen og tilstandene.
- `frontend/lib/api/sporringer.ts` -- `useProdukt`, `skalProeveIgjen` (5xx prøves én gang til, så feilen kommer etter ett nytt forsøk). Ikke endre.
- `frontend/lib/tekster.ts` -- `INGEN_PROGNOSE`, `prognoseOverskrift`, `PROGNOSE_UNDERTEKST`, `grafAriaLabel`, `kunneIkkeHente`, `PROEV_IGJEN`, `VIS_HISTORIKK`, `SKJUL_HISTORIKK` finnes. Legg til forklaringstekstene, tooltip-navnene («Faktisk», «Pessimistisk», «Forventet», «Optimistisk»), «Prognose», «(fylt inn)», tabelloverskriftene og malen for nivå *ingen*, med tester i `tests/tekster.test.ts`.
- `frontend/lib/format.ts` -- `formaterAntall`, `formaterMaaned`. `app/globals.css` -- `--color-chart-*` og `--spacing-chart-height(-compact)` finnes.
- `frontend/components/ui/collapsible.tsx`, `skeleton.tsx`, `button.tsx` (variant `link`) -- gjenbruk.
- `frontend/e2e/produktliste.spec.ts` -- hjelperne `rad`, `liste`, `unikt`, `maaneder`, opplasting via `page.request.post`. `e2e/feil.spec.ts` -- mønsteret for `page.route`.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/package.json` -- `npm install recharts@~3.11` (tilde, som de andre).
- [x] `frontend/lib/tekster.ts` + `frontend/tests/tekster.test.ts` -- nye tekster og malen for nivå *ingen*.
- [x] `frontend/components/graf.tsx` -- panelet.
- [x] `frontend/components/dashbord.tsx` -- koble detaljen til panelet.
- [x] `frontend/e2e/graf.spec.ts` (ny) -- testlisten i epics for 6.5, matrisen, tooltip med Esc, ingen animasjon (`d` på P50-banen er lik like etter visning og 500 ms senere). Forventede tall og summer leses fra API-et i testen, tekstene skrives ordrett.

**Acceptance Criteria:**
- Gitt akseptkriteriene og testlisten for Story 6.5 i `epics.md`, når Playwright kjører dem, så er alle grønne.
- Gitt matrisen over, når hver rad kjøres i Playwright, så er den grønn.
- R2: hvert AC er sett rødt med en konkret mutasjon, ført i Implementation Notes: `strokeDasharray` fjernet, sammenkoblingen i siste faktiske punkt fjernet, summen i `aria-label` fra `prognose` i stedet for `scenariototal`, undertekst valgt feil, «Prøv igjen» uten `refetch`, tabellen eldste øverst, `sessionStorage` fjernet, 150 ms satt til 0, `aria-busy` fjernet, Esc uten virkning, animasjon slått på.

## Design Notes

Grafen viser detaljen for `hentProdukt`, ikke `valgtProdukt`. I de 200 ms etter en piltast står derfor forrige produkt, og så gjelder 150 ms-regelen.

«Prøv igjen» flytter fokus til panelets `<h2>` (`tabIndex={-1}`), siden knappen forsvinner og fokus ellers havner på `<body>`.

Siste faktiske punkt i dataraden: `{maaned, antall, p10: antall, p50: antall, p90: antall}`. Prognosemånedene har bare P-verdiene. Båndet er en `Area` med `dataKey` som gir `[p10, p90]`, uten strek, og kantene er egne `Line`-serier.

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden er notert (funn hvis over 2 × 165 s).

**Manual checks:**
- Skjermbilde av grafen for P-101 og P-121 (Playwright `screenshot`), sammenlignet med `mockups/key-dashbord.html`.

## Implementation Notes

- `recharts` står som `~3.11.3` (installert 3.11.3), med full versjon bak tilde som de andre avhengighetene.
- Recharts 3 har `accessibilityLayer` på som standard (`tabindex="0"`, piltaster, `role="application"`). Grafen setter `accessibilityLayer={false}` og `role="presentation"` på SVG-en. Navnet står på `<div role="img">` rundt. Lagene til Recharts har selv `tabindex="-1"`, og de er ikke tabstopp.
- Recharts 3 skjuler ikke tooltipen ved Esc (rettet i reviewen: mutasjonen uten egen lytter gir rødt på `toHaveCount(0)`, så Recharts gjør det ikke selv). For å vise den ved neste pekerbevegelse setter grafen `active={false}` etter Esc og monterer tooltipen på nytt (`key`) ved neste `mousemove`.
- Nye tekster utover lista i Code Map: `MAANED` («Måned», kolonneoverskrift), `PIL` («→») og `historikkTabellTekst(produkt_id)` = «Historikk for {produkt_id} per måned» som skjult `<caption>` (EXPERIENCE.md krever `<caption>` på tabeller, men gir ingen tekst for historikktabellen). Mathias godkjente teksten 2026-12-09, og den er ført i beslutningsloggen.
- `sessionStorage`-nøkkelen er `prognos.historikktabell` med verdiene `aapen`/`lukket`. Den leses etter montering, slik at server og klient rendrer det samme.
- Undertekst velges etter `prognosemodell` (AC i epics.md), ikke etter `historikknivaa`.
- *Datasett byttes*: mens et bytte venter (`ventende`), sender dashbordet `produkt_id = null` til panelet. Panelet nullstiller da `forrige` og viser `Skeleton` med en gang, også i hodet (uten `<h2>`). Uten datasett, eller når produktlisten har feilet, rendrer panelet ingenting.
- `skjelettFor` nullstilles når ventingen er over. Neste venting på samme produkt starter dermed med at forrige står i 150 ms igjen (funn fra reviewen).

**R2, mutasjoner som er sett røde** (`e2e/graf.spec.ts`, én og én, filen satt tilbake etterpå):

| Mutasjon | Test som ble rød |
|---|---|
| `strokeDasharray` fjernet på P50 | ets-produkt (`stroke-dasharray`) |
| sammenkoblingen i siste faktiske punkt fjernet | ets-produkt (P50 har 6 punkter, ikke 7) |
| summen i `aria-label` fra `prognose` i stedet for `scenariototal` | «`aria-label` bruker `scenariototal` …» (svaret byttes med `page.route`, fordi summene er like i ekte data) |
| undertekst alltid `ets` | sesongnaiv-produkt |
| undertekst også ved nivå *ingen* | nivå ingen |
| «Prøv igjen» uten `refetch` | feil i produktdetaljen (ingen ny GET) |
| tabellen eldste øverst (uten `reverse`) | historikktabellen |
| `sessionStorage` ikke skrevet | historikktabellen (åpen etter innlasting) |
| 150 ms satt til 0 | bytte av produkt (overskriften er ikke lenger P-101) |
| `aria-busy` fjernet | bytte av produkt |
| Esc uten virkning (egen lytter fjernet) | tooltipen (`toHaveCount(0)` etter Esc) |
| animasjon slått på for P50 | ingen animasjon (`stroke-dasharray` endres under animasjonen) |
| animasjon slått på for historikken | ingen animasjon |
| `accessibilityLayer={true}` | «… grafen kan ikke fokuseres» |
| `laster={produkt.isPending}` i `dashbord.tsx` (uten `listeLaster`) | «*Datasett byttes*: grafen viser `Skeleton` …» |
| vakten `produkt_id === null && !laster` fjernet i `graf.tsx` | «grafområdet er tomt når produktlisten ikke kan hentes» (`toBeEmpty` var grønn med mutasjonen, fordi den bare sjekker tekst; testen teller nå barneelementer) |
| y-aksen tilbake til `domain={[0, "auto"]}` uten `ticks` (etter Mathias' gjennomgang) | «y-aksen har runde verdier …» (steget var 55, ikke 1, 2 eller 5 × 10^n) |
| `Math.ceil` byttet med `Math.round` i `rundeAkseverdier` | `tests/akse.test.ts` (4 av 8 røde, toppen under største verdi) |

Den første versjonen av animasjonstesten sammenlignet bare `d`. Den forble grønn med animasjon slått på, fordi Recharts tegner linjene inn ved å endre `stroke-dasharray`, ikke `d`. Testen sjekker nå også streken.

**Verifisering (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først):** `npm test` 184 grønne, `npx tsc --noEmit` uten feil, `npx playwright test` 69 grønne (1,4 min), `uv run pytest` 477 grønne og 1 hoppet over på 166 s (under 2 × 165 s). Skjermbilder av P-101 og P-121 er tatt og sammenlignet med `mockups/key-dashbord.html`. Den høyre margen ble økt til 32 px, slik at siste akseetikett («apr. 2027») ikke kuttes. Mathias godtok margen 2026-12-09.

**Etter Mathias' gjennomgang (2026-12-09):** Recharts valgte selv steg med to gjeldende sifre på y-aksen (0, 55, 110). Mathias ba om runde verdier som i mockupen (0, 50, 100, 150). Ny `frontend/lib/akse.ts` har `rundeAkseverdier(maks)`, som gir steg på 1, 2 eller 5 × 10^n, høyst fire intervaller og minst 1. Toppen er første runde verdi som er minst største `antall` eller `p90`. `graf.tsx` sender verdiene til `YAxis` som `ticks` og `domain`. Testene er `tests/akse.test.ts` (8 tilfeller, forventningene skrevet som konstanter) og «y-aksen har runde verdier …» i `e2e/graf.spec.ts` (P-101, P-121, P-122 mot største tall fra API-et). Begge er sett røde (R2-tabellen). Ny verifisering i PowerShell uten `PYTHONIOENCODING`: `npm test` 192 grønne, `npx tsc --noEmit` uten feil, `npx playwright test` 72 grønne (1,5 min), `uv run pytest` 477 grønne og 1 hoppet over på 166 s.

## Spec Change Log

## Review Triage Log

| # | Lag | Funn | Vurdering | Grunnlag | Rute |
|---|---|---|---|---|---|
| 1 | edge, blind | Tom `historikk` gir TypeError i `ariaLabel` og `punkter` | false | Et produkt finnes bare fordi det har rader. API-et (`datasett.py`) gir aldri tom historikk | avvist |
| 2 | edge | `prognose` med innhold, men `scenariototal` null | false | Backend setter `scenariototal` og `prognosemodell` til null bare ved nivå *ingen*, der `prognose` er tom (`pipeline.py`, `datasett.py`) | avvist |
| 3 | edge | `prognosemodell` og `prognose` ute av takt | false | Samme kobling i backend som rad 2 | avvist |
| 4 | edge, blind, verifisering | `skjelettFor` nullstilles aldri, så 150 ms-regelen hoppes over ved ny venting på samme nøkkel | low | Ekte: A → B (treg) → A → B gir `Skeleton` med en gang, og det samme gjelder nøkkelen "" ved neste datasettbytte | patch: nullstilles når ventingen er over |
| 5 | edge | Ved datasettbytte står detaljen fra forrige datasett | medium | Ekte, og verre enn meldt: `velg()` setter `ventende`, og `hentProdukt` blir aldri null, så det gamle produktet sto under hele byttet. Det strider mot *Datasett byttes* (EXPERIENCE.md) | patch: `grafProdukt` i `dashbord.tsx`, `forrige` nullstilles ved `produkt_id === null` |
| 6 | edge | Tom historikk med prognose, `sisteIndeks = -1` | false | Uoppnåelig, se rad 1 | avvist |
| 7 | blind | «Prøv igjen» gir ingen lastetilstand, og fokus flyttes for tidlig | false | TanStack v5 setter `status: 'pending'` og nullstiller `error` når en spørring uten data hentes på nytt. Da er `feilet` false, `Skeleton` vises, knappen forsvinner, og `<h2>` får fokus | avvist |
| 8 | blind | Tooltipen viser 0 for manglende verdier | false | Historiske punkter har alltid `antall`, og prognosepunkter har alltid `p10`, `p50` og `p90` (`punkter()`), så `?? 0` slår aldri til | avvist |
| 9 | blind | Ingen test sammenligner de tegnede verdiene med API-et | low | En feil som bare endrer tegningen og ikke `payload`, er lite sannsynlig. Tooltiptesten leser tallene fra API-et | avvist |
| 10 | blind | Fargetestene sammenligner med tokennavn, ikke hex | false | Speccen og DESIGN.md knytter rollene til tokennavnene. Verdiene i `globals.css` hører ikke til denne storyen | avvist |
| 11 | blind | «Ingen kontakt» testes bare med 500, ikke med nettverksfeil | low | `visHentefeil` tar ikke med produktdetaljen (`dashbord.tsx` L148), uansett feiltype | avvist |
| 12 | blind | Historikktabellen blinker ved innlasting | false | `Graf` monteres med `Skeleton` før detaljen kommer, så effekten har lest `sessionStorage` før tabellen vises | avvist |
| 13 | blind | Esc-lytteren gjelder hele dokumentet | low | Ufarlig: den gir bare en ny montering av tooltipen ved neste pekerbevegelse | avvist |
| 14 | blind | Faste ventetider og grensen 799/800 px er ikke testet | low | Lite verdt. Testene er stabile, og bruddpunktet er en konstant | avvist |
| 15 | blind | Grunnlaget (beslutningsrad, lockfil) mangler i diffen | false | Raden står i `docs/research/research-plan.md` i arbeidstreet. Lockfila var bevisst utelatt fra review-diffen | avvist. Teksten i `historikkTabellTekst` legges fram for Mathias |
| 16 | blind | Panelhodet «Prognose – P-121» ved nivå *ingen* | false | EXPERIENCE.md L90: samme hode, ingen undertekst for *ingen* | avvist |
| 17 | verifisering | Ingen test for grafpanelet under *Datasett byttes* eller når produktlisten feiler | gap (forhåndsverifisert) | Som meldt | patch: to nye tester, sett røde med `laster={produkt.isPending}` og uten vakten |
| 18 | verifisering | Kommentaren og R2-tabellen er uenige om Esc | low | Mutasjonen er kjørt på nytt i reviewen: uten egen lytter står tooltipen etter Esc (rød på L292). Kommentaren og Implementation Notes tok feil, ikke tabellen | patch: kommentar og note rettet |

**Mutasjoner kjørt på nytt i reviewen (retroregel Epic 5):** Esc-lytteren fjernet ga rødt på `toHaveCount(0)`. Animasjon slått på for P50 ga rødt på `stroke-dasharray` («0px, 252.5…px»). Fila er satt tilbake begge gangene.
