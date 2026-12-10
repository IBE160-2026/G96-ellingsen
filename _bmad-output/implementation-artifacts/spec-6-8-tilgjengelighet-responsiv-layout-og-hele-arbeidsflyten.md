---
title: 'Story 6.8: Tilgjengelighet, responsiv layout og hele arbeidsflyten'
type: 'feature'
created: '2026-12-09'
status: 'done'
route: 'dispatch'
baseline_commit: '77b948341e63928b9b78c2d181970b118bdfef0c'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Dashbordet mangler hopplenke, reflow under 1024 px, panelrammer og overskriftslinjer, kolonneoverskrifter i produktlisten og maksbredde. Det finnes heller ingen test av hele arbeidsflyten (UJ-1–UJ-4) og ingen sporbarhet fra F1–F14 til testene. I tillegg lytter frontend på hele nettverket, mens backend bare lytter på 127.0.0.1.

**Approach:** Akseptkriteriene og testlisten for Story 6.8 i `epics.md` gjelder ordrett. Utseendet følger `key-dashbord.html`. I tillegg, bestilt av Mathias 2026-12-09: (1) frontend lytter bare på 127.0.0.1, som backend; (2) README får delen «Slik ble KI brukt og kvalitetssikret» med lenker og sporbarhetstabellen.

## Boundaries & Constraints

**Always:**
- Maksbredden er 1280 px (bekreftet av Mathias 2026-12-09). App-roten (topplinje, `<main>`, WAPE-linjen) er `max-w-[1280px]` og sentrert (`mx-auto`).
- Hopplenken er første element i app-roten, `<a href="#produktliste">Hopp til produktlisten</a>`, skjult til den får fokus og da vist som `button-primary` øverst til venstre (`.skip` i mockupen). Målet er `<nav id="produktliste" tabIndex={-1}>`.
- Panel som i mockupen: én felles komponent `components/panel.tsx` (erstatter den lokale `Panel` i `tabeller.tsx`). Ramme `1px border`, `rounded-md`, `overflow-hidden`. Overskriftslinjen har `bg-surface-subtle`, kantlinje under, padding 8 × 16 px og h2 14 px/600. Kroppen har padding 16 px. Produktlisten, grafen, «Scenarioer» og «Backtest» får overskriftslinje. Detaljene er et panel uten overskriftslinje. Rapportene og WAPE-linjen beholder sin stil.
- Produktlisten får `.plist-head`: «Produkt» og «WAPE», `aria-hidden="true"`, mellom søket og radene.
- Under 1024 px: én kolonne i rekkefølgen fra AC-en. Grafen og tabellene ligger i en wrapper med `overflow-x-auto`. Wrapperen får `role="region"`, `tabIndex={0}` og `aria-label` bare når innholdet faktisk er bredere enn wrapperen (målt med `ResizeObserver`). Ved 1280 px er de altså fortsatt ikke tabstopp, og testene fra 6.5 og 6.6 gjelder. Grafen har `min-width: 480px` i wrapperen. Topplinjen bryter linjen (`flex-wrap`), og velgeren har ikke `min-w-80` under 1024 px.
- Frontend: `dev` og `start` i `package.json` får `-H 127.0.0.1`. `playwright.config.ts` og README bruker `http://127.0.0.1:3000`. Ny rad i beslutningsloggen.
- README: ny del «Slik ble KI brukt og kvalitetssikret», med relative lenker til `docs/ki-logg.md`, beslutningsloggen (`docs/research/research-plan.md`), de fem retroene, planleggingsdokumentene (PRD, arkitekturspinen, DESIGN.md, EXPERIENCE.md, epics.md) og testmappene. Under den: tabellen F1–F14 → testfil::testnavn, der hver rad viser til en test som finnes og kjører grønt. F12 og NFR-1 har i tillegg den manuelle kontrollen.
- 1280 × 1080 uten scrolling (beslutning fra Mathias 2026-12-09): feiler testen, kan avstandene strammes inn innenfor DESIGN.md, men rammer og overskriftslinjer beholdes. Holder det fortsatt ikke, føres det som funn i `.logs/<bruker>/issues.md`, og kravet justeres med begrunnelse i en ny rad i beslutningsloggen.
- LAN-testen (beslutning fra Mathias 2026-12-09): har maskinen ingen ikke-loopback IPv4-adresse, hoppes testen over med `test.skip` og en forklaring. Den feiler aldri av den grunn, så den manuelle kontrollen uten nett går grønt.
- R2: hver ny akseptkriterietest ses rød mot dagens kode før endringen, eller med en mutasjon som føres i Implementation Notes.

**Never:** Ingen endring i backend, `klient.ts`, `skjema.ts`, `sporringer.ts` eller `tekster.ts`-malene for eksisterende tekster. Ingen ny avhengighet (R1). Ingen miljøvariabel. Ingen mørk modus, modal, toast eller animasjon.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Første Tab | siden lastet, fokus på `<body>` | hopplenken synlig; Enter gir fokus på `#produktliste` | N/A |
| 320 × 256 | seed | én kolonne, `scrollWidth ≤ clientWidth` på `<html>`; graf/tabeller som scroller har `role="region"` med navn | N/A |
| 1280 × 720 | seed | ingen region-tabstopp, paneler med ramme, maksbredde 1280 | N/A |
| Annen adresse | maskinens ikke-loopback IPv4, port 3000 | tilkoblingen avvises; 127.0.0.1:3000 svarer | ingen ikke-loopback-adresse → testen hoppes over med begrunnelse |
| Uten nett (manuelt) | nettverket koblet fra, egen CSV | UJ-1 virker | ført i sesjonsloggen med dato og maskin |

</frozen-after-approval>

## Code Map

- `frontend/components/dashbord.tsx` -- L404 app-roten (`data-app-rot`), L412–445 `<main>`, grid (L415, `lg:grid-cols-[…]`), høyre kolonne (L427–439), WAPE etter `</main>`. Hopplenke først i roten, `max-w`/`mx-auto` på roten.
- `frontend/components/topplinje.tsx` L43–54 -- `flex justify-between` uten wrap, `SelectTrigger min-w-80`: gir vannrett scroll ved 320 px.
- `frontend/components/produktliste.tsx` L258–262 `<nav aria-label="Produkter">` (sticky fra `lg`, ingen id), L189–212 listboks med roving tabindex. Under `lg`: `max-h-[max(50vh,240px)]`.
- `frontend/components/graf.tsx` L217 høyde (360/300 allerede), L246–258 `role="img"`, L370–384 historikkknapp og -tabell, L468–485 `<section>` med h2 `#graf-overskrift`.
- `frontend/components/tabeller.tsx` L135–160 lokal `Panel`, L197/L283/L377 tabellene, L333 detaljknappen, L351–370 detaljene.
- `frontend/components/ui/button.tsx` L20 -- `link` gir allerede `text-primary`. AC-en om aksentfarge er en test, ikke en endring.
- `frontend/components/lasteboks.tsx` L25–34 -- `max-w-[calc(100vw-32px)]` og `motion-reduce:animate-none` finnes allerede; bare test.
- `frontend/app/globals.css` -- tokens (`--surface-subtle`, `--border`, `--radius-md` 4 px, `panel-padding`, `chart-height`).
- Mockup `…/mockups/key-dashbord.html` -- `.skip` L63, `.btn-link` L76, `.panel`/`.panel-header`/`.panel-body` L86–89, `.plist-head` L110 + markup L190, `#produktliste` L182.
- `frontend/e2e/` -- eksisterende spec-filer og hjelpere (`lastOppViaApi`, `datasettId` i `produktliste.spec.ts`). `forside.spec.ts` krever header/main. `graf.spec.ts` og `tabeller.spec.ts` krever at grafen og tabellene ikke er tabstopp ved 1280 px.
- `backend/tests/data/ets_taper.csv` -- UJ-3.
- PRD §F1–F14: `_bmad-output/planning-artifacts/prds/prd-G96-ellingsen-2026-11-14/prd.md` L481–494. Testene som refererer F-id-er finnes i `backend/tests/` og `frontend/e2e/`; F3, F4 og F12 er ikke merket og må finnes etter innhold.
- `frontend/package.json`, `frontend/playwright.config.ts` L18/L31 (`localhost:3000`), `README.md` L63.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/e2e/arbeidsflyt.spec.ts` (ny) -- UJ-1 (uten konsollfeil) til UJ-4, kjørt rød der det er mulig -- testlisten.
- [x] `frontend/e2e/tilgjengelighet.spec.ts` (ny) -- Tab-rekkefølge og hopplenke, layout ved 1280 × 720, 1280 × 1080 og 320 × 256, utseendet (panel, `.plist-head`, aksentfarge, maksbredde), forbudte engelske ord og norske overskrifter, ingen modal/toast/mørk modus, spinner med `reducedMotion: "reduce"`, og testen for vertsadressen. Sett røde før koden -- R2.
- [x] `frontend/components/panel.tsx` (ny), `tabeller.tsx`, `graf.tsx`, `produktliste.tsx` -- panelene, `.plist-head`, regionene for vannrett scroll.
- [x] `frontend/components/dashbord.tsx`, `topplinje.tsx` -- hopplenke, maksbredde, reflow.
- [x] `frontend/package.json`, `frontend/playwright.config.ts` -- 127.0.0.1.
- [x] `README.md` -- adressene, delen om KI og sporbarhetstabellen.
- [x] `docs/research/research-plan.md` -- nye rader: frontend på 127.0.0.1; felles panel; regioner bare ved overflyt og grafens minstebredde 480 px; maksbredde 1280 px sentrert. Eksisterende rader endres ikke.

**Acceptance Criteria:**
- Gitt akseptkriteriene og testlisten for Story 6.8 i `epics.md`, når Playwright kjører dem, så er alle grønne.
- Gitt hele `npx playwright test`, `npm test`, `npx tsc --noEmit` og `uv run pytest`, når de kjøres i PowerShell uten `PYTHONIOENCODING`, så er alle grønne.
- Gitt frontend startet med `npm run dev`, når en annen maskin (eller maskinens egen LAN-adresse) kobler til port 3000, så avvises tilkoblingen.
- Gitt sporbarhetstabellen, når hver testreferanse slås opp, så finnes testen og den er med i en grønn kjøring.
- R2 i Implementation Notes, med mutasjoner som gir rødt: hopplenken fjernet, `tabIndex={-1}` fjernet fra listen, `-H 127.0.0.1` fjernet, `min-w-80` tilbake under 1024 px, region-`tabIndex` alltid satt (rødt ved 1280 px), panelrammen fjernet, `.plist-head` fjernet, maksbredden fjernet.

## Implementation Notes

R2, mutasjoner kjørt av reviewen 2026-12-10 mot de nye testene (rød = testen feilet, så tilbakestilt):

- Hopplenken skjult: «første Tab viser hopplenken» rød.
- `tabIndex={-1}` fjernet fra `#produktliste`: samme test rød.
- `-H 127.0.0.1` fjernet fra `dev`: vertsadressetesten i Playwright rød.
- `-H 127.0.0.1` fjernet fra `start`: Vitest-testen i `tests/oppsett.test.ts` rød.
- `min-w-80` tilbake under 1024 px: 320 × 256-testen rød.
- Region-`tabIndex` alltid satt: 1280 × 720-testen rød.
- Panelrammen fjernet: panel-testen rød.
- `.plist-head`: første forsøk (bare attributtet omdøpt) ga grønt og var ingen mutasjon. Med «Produkt»-teksten fjernet ble kolonnetesten rød.
- Maksbredden fjernet: maksbreddetesten rød.

Endringer etter reviewen: toleranse på 1 px i `VannrettRulling`, Vitest-test av `-H` i `dev` og `start`, og to nye rader i beslutningsloggen (listehøyde og skjult detaljområde, `cn`-konfigurasjonen).

## Spec Change Log

## Review Triage Log

- Ubestilt `cn`-konfig og ui-importer (R1): medium. Godtatt av Mathias 2026-12-10 fordi endringen er nødvendig (`text-table` fjernet `text-primary`), med begrunnelse i beslutningsloggen. Patch.
- Beslutningsloggen mangler rader for listehøyde og skjult detaljområde: low. Rader lagt til. Patch.
- Subpiksel i `scrollWidth > clientWidth`: low. Toleranse på 1 px. Patch.
- `npm start` uten test: low. Rettes etter Mathias, Vitest-test i `tests/oppsett.test.ts`, sett rød uten `-H`. Patch.
- Hopplenken uten mål: false, `Produktliste` rendres alltid i `<main>`.
- `aria-controls` mot skjult detaljområde: false, innholdet i `Collapsible` er ikke montert når lukket, og målet var skjult før også.
- `children` som avhengighet i effekten: low, gir bare ny observasjon uten feil. Avvist.
- Fokus mistes når regionen slutter å scrolle: low, uten demonstrert scenario. Avvist.
- LAN-test og ECONNREFUSED, ikke testet ved 768/1023 px, fokusring klippet av `overflow-hidden`: maybe-false, lav alvorlighet. Avvist.

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden notert (funn hvis over 2 × 165 s).
- `cd frontend; npm run dev`, så `netstat -ano | Select-String ":3000"` -- bare `127.0.0.1:3000` i LISTENING.

**Manual checks (Mathias, føres i sesjonsloggen):**
- NFR-1: UJ-1 med nettverket koblet fra og egen CSV, med dato og maskin.
- Utseendet ved 1280 × 720 mot `key-dashbord.html`.
