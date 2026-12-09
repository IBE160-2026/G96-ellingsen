---
title: 'Story 6.7: WAPE-oversikt for alle produkter'
type: 'feature'
created: '2026-12-09'
status: 'done'
baseline_commit: 'e8fc23230051b036697c5c98ba20de6596e78b66'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `data-omraade="wape"` er tom. Kari ser ikke om ETS slår baseline totalt sett. I tillegg mangler historikkknappen i grafen (Story 6.5) pilikonet fra mockupen, som detaljknappen fikk i 6.6.

**Approach:** WAPE-linjen viser `sammendrag` fra `GET /api/datasets/{id}` uendret gjennom `wapeOversikt` og `formaterWape`. Den er festet nederst fra 1024 px, og har *Datasett byttes*-tilstanden. Akseptkriteriene og testlisten for Story 6.7 i `epics.md` gjelder ordrett. Historikkknappen får pilikonet på samme måte som detaljknappen (bestilt av Mathias 2026-12-09, ved start av 6.7).

## Boundaries & Constraints

**Always:**
- Tallene kommer fra `sammendrag` (`total_wape.sesongnaiv`, `total_wape.ets`, `n`, `m`) for datasettet som vises. Frontend regner ingenting. Malen velges bare ut fra `m === 0`. Teksten bygges av `wapeOversikt` i `tekster.ts`, som finnes og er testet fra før. Baseline står før ETS.
- Elementet er `<footer data-omraade="wape">` rett etter `</main>`, inne i app-roten. Det er altså ikke inne i `<main>`, slik mockupen `key-dashbord.html` viser. Testen i `e2e/forside.spec.ts` som krever området i `main`, flyttes til dette elementet.
- Stil som `.wape-overview` i mockupen: `text-table`, `min-height` 36 px (ingen fast høyde), padding 9 px × 16 px, `bg-surface-subtle` og kantlinje øverst i `border`. Linjen er statisk, uten knapp, lenke, `tabIndex` eller klikkhåndtering.
- Fra 1024 px (`lg`) er linjen `position: sticky; bottom: 0`. `<html>` har da `scroll-padding-bottom` lik linjens målte høyde. Produktlisten (sticky, egen scroll) har `max-height: calc(100vh − linjens høyde)`, slik at linjen heller ikke dekker en fokusert rad nederst i listen. Høyden måles med `ResizeObserver` og legges i én CSS-variabel på `document.documentElement`. CSS bruker variabelen bare i `lg`. Under 1024 px står linjen sist i flyten og er ikke festet.
- *Datasett byttes*: mens et bytte venter, eller mens detaljen hentes på nytt etter «Lukk» (samme betingelse som rapporten bruker i `dashbord.tsx`), vises `Skeleton` med `aria-busy="true"` i linjen. Mens det skjer, står det ingen tekst fra forrige datasett.
- Historikkknappen i `graf.tsx` får `ChevronDown` når tabellen er lukket og `ChevronUp` når den er åpen. Ikonet er 14 px (`size-3.5`), står foran teksten, har `aria-hidden="true"`, og knappen har `gap-1`. Alt er likt detaljknappen i `tabeller.tsx`. Det tilgjengelige navnet er bare teksten. Ny rad i beslutningsloggen, som for detaljknappen.
- R2: ikontesten for historikkknappen kjøres mot dagens kode og ses rød før ikonet legges inn.

**Never:** Ingen endring i backend, `klient.ts`, `skjema.ts`, `sporringer.ts` eller `next.config.ts`. Ingen ny avhengighet (R1). Ingen `aria-live` på linjen. Reflow under 1024 px utover «ikke festet, sist i flyten», hopplenke og tab-rekkefølge hører til 6.8.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Seed | `syntetisk.csv` (m > 0) | «Total WAPE: Sesongnaiv baseline {x} · ETS {y} · ETS slår baseline for {n} av {m} produkter», med x, y, n og m fra API-et | N/A |
| m = 0 | opplastet fil, alle produkter under 30 mnd | «Total WAPE: ingen produkter har backtest for begge modellene» | N/A |
| Bytte | seed → opplastet datasett, `products` eller detaljen holdt igjen | `Skeleton` + `aria-busy="true"`, deretter teksten for det nye datasettet | N/A |
| Fokus nederst | 1280 × 720, Tab til et element under bretten, og End i produktlisten | elementets bunn ≤ linjens topp | N/A |
| Ingen datasett / detaljen feilet | `valgtId === null`, eller detaljen mangler uten henting | ingen tekst i linjen (rapporten viser feilen) | *Ingen kontakt* eies av rapporten |

</frozen-after-approval>

## Code Map

- `frontend/components/dashbord.tsx` -- L133–136 `detalj = useDatasettDetalj(valgtId)` gir `detalj.data.sammendrag`. L372 er betingelsen for *Datasett byttes* i rapporten (`ventende !== null || ((listeFeilet || detaljFeilet) && henter)`), og den samme brukes her. L389 er app-roten, og L429 er `<div data-omraade="wape" />` inne i `<main>`, som erstattes av en `<footer>` etter `</main>`.
- `frontend/components/wape-oversikt.tsx` (ny) -- `WapeOversikt({sammendrag, laster})`, med `ResizeObserver` som setter CSS-variabelen.
- `frontend/lib/tekster.ts` L71–77 -- `wapeOversikt(x, y, n, m)`. Ikke endre. `frontend/lib/format.ts` -- `formaterWape`.
- `frontend/app/globals.css` -- `@theme`/`@layer base`. Legg til `scroll-padding-bottom` på `html` i `lg`. Bruk ingen fast høyde.
- `frontend/components/produktliste.tsx` L258–261 -- `<nav>` med `lg:sticky lg:top-0 lg:max-h-screen`. Bytt `max-h-screen` mot høyden minus linjen.
- `frontend/components/valideringsrapport.tsx` L25–35 -- mønster for `Skeleton` + `aria-busy`.
- `frontend/components/graf.tsx` L370–375 -- historikkknappen (`CollapsibleTrigger asChild` + `Button variant="link"`). `frontend/components/tabeller.tsx` L332–346 -- detaljknappen med ikonet, som er mønsteret.
- `frontend/e2e/tabeller.spec.ts` L523–547 -- ikontesten, som kopieres til `graf.spec.ts`. Stien `NED = "m6 9 6 6 6-6"` er lik historikkknappen i mockupen (L251).
- `frontend/e2e/produktliste.spec.ts` -- `lastOppViaApi`, `toProdukterCsv` (13 mnd → m = 0), `datasettId`, og mønsteret for å holde igjen et bytte med `page.route` + `sluppet` (L414–449).
- Backend: `lag_sammendrag` (`domene/metrikker.py`) tar bare med produkter med `sum_faktisk > 0`. Når m > 0, er `total_wape` derfor aldri `null`, og «–» trengs ikke i linjen.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/e2e/graf.spec.ts` -- ikontesten for historikkknappen (sti, `aria-hidden`, 14 px, først, navnet bare teksten, i begge tilstander), kjørt rød mot dagens kode -- R2.
- [x] `frontend/components/graf.tsx` -- pilikonet på historikkknappen.
- [x] `frontend/components/wape-oversikt.tsx`, `dashbord.tsx`, `globals.css`, `produktliste.tsx` -- linjen, festingen og listehøyden.
- [x] `frontend/e2e/wape.spec.ts` (ny) og `e2e/forside.spec.ts` -- de fire testene fra epics og matrisen. Forventede tall leses fra `GET /api/datasets/{id}` og formateres i testen med `Intl` (uavhengig av `format.ts`). Stil og `sticky` sjekkes ved 1280 px, og «ikke festet» ved 1000 px.
- [x] `docs/research/research-plan.md` -- ny rad: historikkknappen har pilikonet. Ny rad: WAPE-linjen er `<footer>` utenfor `<main>` etter mockupen. Eksisterende rader endres ikke.

**Acceptance Criteria:**
- Gitt akseptkriteriene og testlisten for Story 6.7 i `epics.md`, når Playwright kjører dem, så er alle grønne.
- Gitt hele `graf.spec.ts`, `tabeller.spec.ts` og `produktliste.spec.ts`, når de kjøres etter endringen, så er de grønne.
- R2, ført i Implementation Notes, med mutasjoner som gir rødt: ikonet fjernet, pilene byttet om, `aria-hidden="false"` (historikkknappen). Malen for m = 0 valgt på `n === 0` i stedet for `m === 0`. Baseline og ETS byttet om. Tekst fra forrige datasett vist under byttet. `aria-busy` fjernet. `scroll-padding-bottom` fjernet. Listehøyden tilbake til `max-h-screen`. Linjen alltid `sticky`, også under 1024 px.

## Implementation Notes

- `WapeOversikt` (`frontend/components/wape-oversikt.tsx`) er en `<footer data-omraade="wape">` rett etter `</main>`. Høyden måles med `ResizeObserver` og legges i `--wape-hoeyde` på `<html>`, **rundet opp til hele piksler** (`Math.ceil`). Uten avrunding var linjen 37,19 px høy, og siste rad i listen ble dekket med 0,06 px. `globals.css` bruker variabelen i `html { @variant lg { scroll-padding-bottom } }`, og produktlisten har `lg:max-h-[calc(100vh_-_var(--wape-hoeyde,0px))]`.
- `dashbord.tsx`: betingelsen for *Datasett byttes* er trukket ut i `datasettByttes` og brukt av både rapporten og linjen. Linjen viser også `Skeleton` mens lista hentes første gang (`liste.isPending`, samme flagg som `listeLaster` for produktlisten), og mens detaljen for valgt datasett hentes første gang (rapporten viser da også `Skeleton`). Har hentingen feilet, er linjen tom.
- Ekstra test utover epics: et opplastet `ets_taper.csv` (n = 0, m = 1) gir hovedmalen med «0 av 1». Uten den kunne mutasjonen «malen valgt på `n === 0`» ikke gi rødt, siden m = 0 alltid gir n = 0 og seed har n > 0.
- Fokustesten (End i produktlisten) åpner historikktabellen først. Uten den er siden så kort at rutenettet skyver listen opp når siden er scrollet helt ned, og mutasjonen «listehøyden tilbake til `max-h-screen`» ga grønt.
- R2: ikontesten i `graf.spec.ts` ble kjørt rød mot koden før ikonet (0 `svg` i knappen). Mutasjonene under er kjørt mot de endelige testene med `wape.spec.ts` + ikontesten (8 tester), hver gang med koden tilbakestilt etterpå:
  - Ikonet fjernet / pilene byttet om / `aria-hidden="false"` → rød: «historikkknappen har pilikonet …».
  - Malen valgt på `n === 0` (i `tekster.ts`) → rød: «n = 0 og m > 0 …».
  - Baseline og ETS byttet om → rød: «seed: teksten er `sammendrag` …» (og to til).
  - Tekst fra forrige datasett vist under byttet (ved siden av `Skeleton`) → rød: «bytte av datasett …».
  - `aria-busy` fjernet → rød: «bytte av datasett …».
  - `scroll-padding-bottom` fjernet → rød: «linjen er statisk …» og «ved 1280 × 720 dekker linjen aldri …».
  - Listehøyden tilbake til `max-h-screen` → rød: «ved 1280 × 720 dekker linjen aldri …».
  - Linjen alltid `sticky` (`sticky bottom-0` uten `lg:`) → rød: «under 1024 px er linjen ikke festet …».
- Matriseraden «Ingen datasett / detaljen feilet» er dekket i begge halvdeler. Halvdelen *ingen datasett* (`valgtId === null`) dekkes av testen «lista feilet ved første innlasting: *Ingen kontakt*, og linjen er tom uten `aria-busy`». Der avbrytes første `GET /api/datasets`. Rapporten viser *Ingen kontakt*, og linjen har teksten "", ingen `aria-busy` og 0 `Skeleton`. Mutasjonen der vakten `valgtId !== null &&` er fjernet fra `wapeLaster`, gir rødt i den testen. Halvdelen *detaljen feilet* dekkes av testen «detaljen feilet: linjen er tom uten `aria-busy`, og «Lukk» gir `Skeleton`, så teksten» i `wape.spec.ts`. Første `GET /api/datasets/{id}` svarer 502, og da viser rapporten *Ingen kontakt*, mens linjen er tom og uten `aria-busy`. Etter «Lukk» holdes den nye hentingen igjen. Da har linjen `aria-busy="true"` og `Skeleton` og ingen tekst, og når hentingen slippes, viser den `sammendrag` for datasettet. Mutasjonen der `&& !detaljFeilet` er fjernet fra `wapeLaster` i `dashbord.tsx`, gir rødt (`aria-busy` var `"true"` etter feilen). Koden er tilbakestilt, og `wape.spec.ts` er grønn med 8 tester.
- Første innlasting dekkes av testen «første innlasting: `Skeleton` med `aria-busy` mens lista og så detaljen hentes, så teksten». Først holdes `GET /api/datasets` igjen, og så `GET /api/datasets/{id}`, hver for seg. I begge tilfellene har linjen `aria-busy="true"` og `Skeleton` og ingen tekst, og når hentingen slippes, viser den `sammendrag`. Mutasjonene er kjørt mot `wape.spec.ts`, og koden er tilbakestilt etterpå:
  - `liste.isPending` fjernet fra `wapeLaster` → rød: «første innlasting …».
  - Grenen `(valgtId !== null && detalj.data === undefined && !detaljFeilet)` fjernet → rød: «første innlasting …» og «detaljen feilet …».
  - Vakten `valgtId !== null &&` fjernet → rød: «lista feilet ved første innlasting …».
  - Etter tilbakestilling er `wape.spec.ts` grønn med 10 tester.
- Verifisert i PowerShell uten `PYTHONIOENCODING`: `npm test` 210 grønne, `npx tsc --noEmit` uten feil, `npx playwright test` 99 grønne (`wape.spec.ts` også grønn med `--repeat-each 3`), `uv run pytest` 477 grønne og 1 hoppet over på 172 s (under 2 × 165 s).

## Spec Change Log

## Review Triage Log

| # | Kilde | Funn | Dom | Begrunnelse | Rute |
|---|---|---|---|---|---|
| 1 | blind | `margin-top: 16px` og `line-height: 1.4` fra `.wape-overview` mangler | false | I mockupen har `.main` padding `16px 16px 0`, og linjen har 16 px margin over seg. I appen har `<main>` `p-panel-padding` (16 px på alle sider), så avstanden er den samme. `text-table` gir `line-height: 1.4` (`globals.css` L52). | avvist |
| 2 | blind | Størrelsen på `Skeleton` (`h-[18px] w-96`) har ingen kilde (R1) | low | R1 gjelder konfigurasjon, avhengigheter og flagg, ikke klassene på en lastetilstand. 18 px er 13 px × 1,4. Funnet er kosmetisk. | avvist |
| 3 | blind + edge | Første innlasting: linjen er tom mens lista hentes, og grenen for første henting av detaljen er ikke testet | low | Det skjer: `wapeLaster` manglet `liste.isPending`, som `listeLaster` har, og ingen test holdt igjen første henting. | patch, rettet: `liste.isPending` og testen «første innlasting …», sett rød ved hver av grenene |
| 4 | blind | `listeFeilet`-grenen er ikke testet for linjen | false | `datasettByttes` er én variabel som rapporten og linjen deler. Blir betingelsen snevrere, blir `feil.spec.ts:260` rød. | avvist |
| 5 | blind | `<footer>` utenfor `<main>` blir landemerket `contentinfo` | false | Speccen (Always) og mockupen krever `<footer>` rett etter `</main>`. Rollen følger direkte av det, og ingen skade er påvist. Landemerker og reflow hører til 6.8. | avvist |
| 6 | blind | Testen av `scroll-padding-bottom` sammenligner koden med seg selv | false | Testen leser stilen nettleseren har beregnet, og sammenligner med boksen den selv måler i DOM-en. I tillegg ligger bunnen fast på 720 px, og fokustesten måler at linjen ikke dekker noe. | avvist |
| 7 | blind | Raden i beslutningsloggen sier ikke at høyden rundes opp | low | Raden er ny i denne storyen, og fokustesten avhenger av avrundingen. | patch, rettet |
| 8 | blind | Hjelpefunksjonene i testene er kopiert fra andre spec-filer | low | Det samme mønsteret finnes i alle e2e-filene fra før, og å rette det krever en omskriving. | avvist |
| 9 | blind | Fokustesten avhenger av tab-rekkefølgen i dag | low | Speccen krever Tab. Endrer 6.8 rekkefølgen, er det den storyens jobb å oppdatere testen. | avvist |
| 10 | blind | Diffen mangler specen og `sprint-status.yaml` | false | Det er med vilje: specen går bare til edge-laget. | avvist |
| – | review (Epic 5, tiltak 1) | Mutasjonen «`aria-busy` fjernet» (akseptkriterium) er kjørt på nytt av reviewen | – | `aria-busy` fjernet fra `<footer>` i `wape-oversikt.tsx`, så `wape.spec.ts`: 3 røde («bytte av datasett …», «første innlasting …», «detaljen feilet …») og 7 grønne. Fila er tilbakestilt, og hashen er lik backupen. Hele verifiseringen etter rettelsene (PowerShell, uten `PYTHONIOENCODING`): `npm test` 210 grønne, `tsc` uten feil, `npx playwright test` 102 grønne, `uv run pytest` 477 grønne og 1 hoppet over på 164 s. | bekreftet |
| 11 | verification-gap | Halvdelen `valgtId === null` av matriseraden «Ingen datasett / detaljen feilet» er ikke testet | medium | Gapet er bekreftet: bare halvdelen «detaljen feilet» hadde test. | patch, rettet: testen «lista feilet ved første innlasting …», sett rød uten vakten |

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden notert (funn hvis over 2 × 165 s).

**Manual checks:**
- Skjermbilde ved 1280 × 720 sammenlignet med `key-dashbord.html`: linjen nederst, historikkknappen med pil.
