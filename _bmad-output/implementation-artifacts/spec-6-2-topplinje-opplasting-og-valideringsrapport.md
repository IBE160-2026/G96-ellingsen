---
title: 'Story 6.2: Topplinje, opplasting og valideringsrapport'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: 'edd8ecf1a2389aafcd48ebc6728b9371a33e94d0'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Dashbordskallet fra 6.1 henter ingen data. Kari kan ikke velge et lagret datasett, laste opp en fil eller se valideringsrapporten (FR-18, FR-1, FR-3, FR-6, UJ-1, UJ-2, UJ-4).

**Approach:** Topplinjen får datasettvelger (shadcn `Select`) og **Last opp CSV**. Rapporten under topplinjen viser den lagrede rapporten for valgt datasett, den røde varianten *Fil avvist* med «Lukk» og *Datasett byttes* med `Skeleton`. Lasteboksen ligger utenfor app-roten. Akseptkriteriene og testlisten for Story 6.2 i `epics.md` gjelder ordrett. I tillegg tar storyen de to utsatte punktene fra 6.1 (`exact: true` og test av `sporringer.ts`) og bestemmer `retry`.

## Boundaries & Constraints

**Always:**
- **Nye forsøk (beslutning fra Mathias 2026-12-08):** GET-spørringene prøver 404 og andre 4xx ikke på nytt. Nettverksfeil og 5xx prøves én gang til. I klienten betyr det at `ingen_kontakt` (nettverk, 502/503/504, ikke-JSON, skjemafeil) og `feil` eller `rapport` med status ≥ 500 prøves én gang til. Regelen er en eksportert funksjon i `sporringer.ts` og settes i hver `*Sporring`, slik at `prefetchQuery` i 6.4 får den samme. Opplastingen prøves aldri på nytt (FR-7: én forespørsel).
- **Tidsavbrudd (beslutning fra Mathias 2026-12-08, valg A):** `tidsavbrudd` (klientens 120 s) prøves ikke på nytt, så Kari venter høyst 120 s før feilen vises.
- Godkjent opplasting invaliderer bare `['datasett']`, med `exact: true`, gjennom en eksportert funksjon i `sporringer.ts`.
- Lista kommer sortert fra backend (`lesing.py:38`, nyeste først) og sorteres ikke på nytt. Valgt datasett er det brukeren har valgt, ellers første element.
- *Fil avvist* gjelder svar med `rapport.status === "avvist"` (400, 413, 422) og fila over `MAKS_FILSTOERRELSE` = 10 485 760 byte. Den røde rapporten er en egen komponent med overskrift, innhold og «Lukk», slik at 6.3 kan legge til variantene sine uten å endre den.
- Feil og advarsler vises med `melding` fra backend, uendret og i rekkefølgen backend sender.
- shadcn `select`, `skeleton` og `collapsible` legges til med `npx shadcn add` (bestilt i DESIGN.md, *Components*). I de genererte filene fjernes `dark:`-klasser, `outline-none`, `ring-3`, `ring-ring/50` og `shadow-`, som i `button.tsx` (beslutningsloggen 2026-12-08). Select-triggeren har kanten `border-input` (UX-DR5).
- Spinneren er Lucide-ikonet med `animate-spin motion-reduce:animate-none`.
- `playwright.config.ts`: `workers: 1`. Alle e2e-testene deler én backend med opplastingslås (AD-8), så to opplastinger i parallelle workers gir 409.

**Never:** Ingen endring i backend, `next.config.ts`, `klient.ts` eller `skjema.ts`. Ingen beregning eller sortering i frontend. Ingen `aria-live` eller `role="alert"` for resultatet, ingen modaler, ingen toast. Visningen av 409, 500, *Ingen kontakt* og tidsavbrudd hører til 6.3. Produktliste, graf, tabeller og WAPE-linje hører til 6.4–6.7.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Godkjent | 201 + `datasett_id` | nytt datasett valgt, `['datasett']` invalidert med `exact: true`, rapporten sammenfoldet, fokus på `<h2>` | N/A |
| Avvist | 400/413/422 med `status: "avvist"` | rød rapport, forrige datasett blir stående | fokus på `<h2>` |
| For stor fil | `file.size > 10 485 760` | *Fil avvist* med meldingen ordrett | ingen forespørsel |
| Avbrutt filvelger | ingen fil | ingenting skjer | N/A |
| Andre utfall | 409, 500, `ingen_kontakt`, `tidsavbrudd` | sløret fjernes, fokus på rapportoverskriften, dashbordet uendret | visningen kommer i 6.3 |
| GET 404 | `feil` 404 | ett kall | ikke prøvd på nytt |
| GET nett/5xx | `ingen_kontakt` eller status ≥ 500 | to kall | prøvd én gang til |
| GET tidsavbrudd | `tidsavbrudd` etter 120 s | ett kall | ikke prøvd på nytt |

</frozen-after-approval>

## Code Map

- `frontend/lib/api/sporringer.ts` -- `noekler`, `UtfallFeil`, `pakkUt` og `*Sporring`. Her kommer `skalProeveIgjen(antall, feil)` (eller lignende navn) og `invaliderDatasettListe(klient)`.
- `frontend/lib/api/klient.ts` -- `lastOpp(fil)` gir `rapport` med `status` og `datasett_id` (201). `Utfall`/`IkkeOk` brukes som de er.
- `frontend/lib/tekster.ts` -- `ORDMERKE`, `KOLONNEKRAV`, `KJORING_PAAGAAR`, `AVVIST_OVERSKRIFT`, `antallFeil`, `oppsummering` (har «✓ » først; ✓ må få `aria-hidden`), `fordeling`, `visAdvarsler`, `SKJUL_ADVARSLER`, `LUKK`. Nye faste tekster: «Datasett», «Last opp CSV», «Feil i fila».
- `frontend/lib/format.ts` -- `formaterTidspunkt` til datasettvelgeren («filnavn · 13.11.2026 kl. 09.42»).
- `frontend/app/page.tsx` -- skallet med `QueryClientProvider` og `data-omraade="rapport"`. `forside.spec.ts` sjekker at alle `data-omraade` finnes.
- `frontend/components/ui/button.tsx` -- variantene `link` og `ghost`. Mønster for hvilke klasser som fjernes.
- `frontend/tests/tema.test.ts` -- sjekker alle `components/ui/*.tsx` for `dark:`, `shadow-`, `ring-3`, `ring-ring/50` og `outline-none`.
- `frontend/e2e/filstoerrelse.spec.ts` -- lager 10 MB + 1 byte i minnet. Mønster for testen av for stor fil (`setInputFiles` med `buffer`).
- `frontend/playwright.config.ts` -- ekte backend med seed (`syntetisk.csv`) mot midlertidig database. `fullyParallel: true`.
- DESIGN.md *Components*/*Layout* og EXPERIENCE.md L160–186, L210–237 -- topplinje, rapport (`report-approved`/`report-rejected`, feilliste høyst 320 px), lasteboks (slør 80 %, kant 1 px) og fokusreglene. Mockup: `mockups/key-avvist.html`.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/lib/api/sporringer.ts` -- regelen for nye forsøk i alle fire `*Sporring` og `invaliderDatasettListe` med `exact: true` -- beslutningen og deferred-work.
- [x] `frontend/tests/sporringer.test.ts` -- `QueryClient` + `fetchQuery` med `vi.stubGlobal("fetch")` og falske timere: formen på `noekler`, `error` er `UtfallFeil` med `utfall`, antall kall for 404, 422, 503, nettverksfeil og 500 med `{detail}`, og at invalideringen bare treffer `['datasett']` -- deferred-work fra 6.1.
- [x] `frontend/components/ui/{select,skeleton,collapsible}.tsx` -- `npx shadcn add`, deretter rensing av klassene -- R1, UX-DR5.
- [x] `frontend/lib/tekster.ts` + `tests/tekster.test.ts` -- de nye tekstene, ordrett mot EXPERIENCE.md.
- [x] `frontend/components/` (for eksempel `topplinje.tsx`, `valideringsrapport.tsx`, `roed-rapport.tsx`, `lasteboks.tsx`) + `frontend/app/page.tsx` -- tilstand for valgt datasett og avvisning, opplasting med `useMutation` (`retry: 0`), `inert` på app-roten og lasteboksen som søsken, og fokusflytting med `ref` -- UX-DR7–11, 21, 22, 25.
- [x] `frontend/playwright.config.ts` -- `workers: 1`.
- [x] `frontend/e2e/opplasting.spec.ts` -- de ni Playwright-testene i `epics.md`. CSV-ene lages i testen. Seed-testen sjekker at `syntetisk.csv` står i lista på riktig format, og at triggeren viser første valg. Lasteboks og `inert` sjekkes med en `page.route` som holder POST til den er sjekket.
- [x] `.logs/mathias-ellingsen/issues.md` -- lukk punktene om `exact: true` og test av `sporringer.ts`. `deferred-work.md` -- `resolved` på de tre punktene fra 6.1 (`exact: true`, `retry` og test av `sporringer.ts`). Raden i beslutningsloggen om nye forsøk er alt skrevet, og `retry`-punktet i `issues.md` er lukket (2026-12-08, før implementeringen).

**Acceptance Criteria:**
- Gitt akseptkriteriene for Story 6.2 i `epics.md`, når Playwright kjører de ni testene, så er alle grønne.
- Gitt `sporringer.ts`, når 404, 422 og et tidsavbrudd hentes, så går det ett kall, og når 503, en nettverksfeil og 500 hentes, så går det to. `error` er en `UtfallFeil` med riktig `utfall`.
- Gitt data i `['datasett']` og `['datasett', 1]`, når en godkjent opplasting invaliderer, så er bare `['datasett']` ugyldig.
- R2: hvert AC er sett rødt med en konkret mutasjon, og mutasjonene føres i Implementation Notes: `exact: true` fjernet, regelen gir alltid `true`, fokus ikke flyttet, størrelsessjekken fjernet, `inert` fjernet.

## Implementation Notes

**Filer:** `lib/api/sporringer.ts` (`skalProeveIgjen`, `invaliderDatasettListe`), `components/{dashbord,topplinje,valideringsrapport,roed-rapport,lasteboks}.tsx`, `components/ui/{select,skeleton,collapsible}.tsx`, `app/page.tsx` (bare provider + `Dashbord`), `lib/tekster.ts` (`DATASETT_ETIKETT`, `LAST_OPP_CSV`, `FEIL_I_FILA`, `FIL_FOR_STOR`), `playwright.config.ts` (`workers: 1`), `tests/sporringer.test.ts`, `tests/tekster.test.ts`, `e2e/opplasting.spec.ts`.

**Valg underveis:**
- `skalProeveIgjen(antall, feil)` gir `true` bare når `antall === 0` og feilen er en `UtfallFeil` med `ingen_kontakt`, eller `feil`/`rapport` med status ≥ 500. Alt annet, også feil som ikke er `UtfallFeil`, gir `false`.
- `MAKS_FILSTOERRELSE = 10_485_760` står i `components/dashbord.tsx` (en kopi av `konstanter.py`). `klient.ts` skulle ikke endres, og `app/page.tsx` kan ikke eksportere andre navn. `FIL_FOR_STOR` står i `tekster.ts` med kommentar om at den er en kopi av backendens melding: frontend må vise den selv når ingen forespørsel sendes.
- Ved 201 venter opplastingen på `invaliderDatasettListe` og `prefetchQuery` for det nye datasettet før sløret fjernes. Da finnes `<h2>` når fokus flyttes. Alle tilstandsendringene etter opplastingen skjer i `onSettled`, så sløret, valget og fokus kommer i samme render.
- Fokus flyttes i en `useLayoutEffect` med tilstanden `fokus` (`"rapport"`/`"lastOpp"`). Lasteboksen beholder fokus (den blir `sr-only`, ikke fjernet) til fokus flyttes, så fokus havner ikke på `<body>`.
- `role="status"` står alltid i DOM inne i lasteboksen, som er `sr-only` når ingen kjøring pågår. Sløret er et eget `fixed`-element med `bg-background/80`.
- Feillisten måles med `ResizeObserver`. Når `scrollHeight > clientHeight`, får den `role="region"`, `tabIndex=0` og `aria-label="Feil i fila"`.
- Rapporten for valgt datasett har `key={valgtId}`, så advarslene foldes sammen ved bytte og etter opplasting.
- Datasettvelgeren er merket med `<label for="datasettvelger">`. Rensingen av `select.tsx` fjernet `outline-none`, `focus-visible:ring-3 focus-visible:ring-ring/50`, `aria-invalid:ring-3 aria-invalid:ring-destructive/20`, alle `dark:`-klasser og `shadow-md`. `skeleton.tsx` og `collapsible.tsx` hadde ingen av klassene. `npx shadcn add` endret ingen andre filer.

**R2 – mutasjoner som ble sett røde (2026-12-08):**
- `exact: true` fjernet i `invaliderDatasettListe` → `treffer bare ['datasett']` rød.
- `skalProeveIgjen` gir alltid `true` → alle seks tellertestene røde. `feil`/`rapport` ≥ 500 gir `false` → «500 med `{detail}` gir to kall» rød.
- `maal.focus()` fjernet i `dashbord.tsx` → 6 av 9 Playwright-tester røde (`toBeFocused`).
- Størrelsessjekken fjernet (`if (false)`) → «en fil over 10 MB …» rød (POST ble sendt).
- `inert={false}` → «lasteboksen har `role=status` … inert» rød.
- Etter reviewen: `retry` fjernet fra `datasettDetaljSporring`, `produkterSporring` og `produktSporring` → de tre «503 gir to kall»-testene røde. `case "rapport"` gir `false` → «500 med `{rapport}` gir to kall» rød. `MAKS_FILSTOERRELSE` endret til 10 485 761 eller ekstra mellomrom i `FIL_FOR_STOR` → `tests/backend-kopier.test.ts` rød.
- `MAKS_FILSTOERRELSE` er flyttet til `lib/opplasting.ts`, så Vitest kan importere den uten komponentene.

**Matrisekontroll (step-03):** Radene «Andre utfall» og «Avbrutt filvelger» manglet test. `e2e/opplasting.spec.ts` har nå fem tester til: 409, 500 med `{rapport}`, ingen kontakt (`route.abort`), tidsavbrudd (`page.clock`, sløret står ved 119 s og er borte ved 121 s) og avbrutt filvelger (`setFiles([])`, ingen POST). R2: `setKjoerer(false)` bare ved `rapport` → 409, ingen kontakt og tidsavbrudd røde (500 med `{rapport}` er `rapport` og ventet grønn). `if (fil)` erstattet med en tom fil → «avbrutt filvelger» rød. `npx playwright test` 20/20 grønt.

**Verifisering (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først):** `npm test` 156/156 grønt. `npx tsc --noEmit` uten feil. `npx playwright test` 15/15 grønt. `uv run pytest` 477 passed, 1 skipped på 164 s (under 2 × 165 s).

**Etter review, runde 1 (2026-12-08, kontrollert av orkestratoren):** Funn 1–8 er rettet. Mutasjoner som ble kjørt på nytt og ga rødt: `>` byttet med `>=` → «nøyaktig 10 MB sendes» rød. `setAvvisning(null)` fjernet fra `velg` → «samme fil to ganger …» rød. `hendelse.target.value = ""` fjernet → testen var først grønn (Playwright sender `change` uansett). Testen sjekker nå `value === ""` etter valget og ble rød. Implementeringens påstander ble kjørt på nytt: `exact: true` fjernet → invalideringstesten rød, `maal.focus()` fjernet → «godkjent opplasting …» og «UJ-2-fila …» røde. UJ-4 er grønn kjørt alene. Sluttverifisering i PowerShell: `tsc` uten feil, `npm test` 167/167, `npx playwright test` 22/22, `uv run pytest` 477 passed, 1 skipped på 167 s (under 2 × 165 s).

**Kjørt på nytt i ny økt (2026-12-08):** Forrige økt ble avbrutt før e2e-kjøringen og mutasjonene over var bevist, så de ble kjørt på nytt. Resultatet var det samme: hele pakken 22/22, UJ-4 alene grønn, `>=` → «nøyaktig 10 MB» rød (`toHaveText`), «over 10 MB» fortsatt grønn, `setAvvisning(null)` fjernet fra `velg` → rød på `[data-feilliste]` (linje 463), `hendelse.target.value = ""` fjernet → rød på `value` (linje 456). Koden ble gjenopprettet byte for byte, og tallene over er fra kjøringen etter det.

## Spec Change Log

## Review Triage Log

Runde 1 (2026-12-08). B = Blind Hunter, E = Edge Case Hunter, V = Verification Gap.

| # | Kilde | Funn | Dom | Bevis | Rute |
|---|---|---|---|---|---|
| 1 | V1, B4 | Regelen for nye forsøk testes bare gjennom `datasettSporring` | medium | Alle telletestene går gjennom `hent()` med `datasettSporring()`. De tre andre fabrikkene har bare `queryKey`-test | patch |
| 2 | B5 | `rapport` med status ≥ 500 har ingen test | medium | Ingen test sender `{rapport}` med 5xx til en GET | patch |
| 3 | E8 | UJ-4-testen avhenger av rekkefølgen | medium | Kjørt alene: `[data-rapport="laster"]` dukker aldri opp, fordi detaljen for `syntetisk.csv` alt ligger i cachen | patch |
| 4 | V2 | Ingen UI-test ved nøyaktig 10 485 760 byte | medium | Bare 10 485 761 byte testes i UI. `filstoerrelse.spec.ts` går rett mot API-et | patch |
| 5 | E9, B13 | Regex-escapingen tar bare første punktum | low | `navn.replace(".", …)`. Rettingen er direkte | patch |
| 6 | B11 | Nytt valg fjerner avvisningen og samme fil to ganger er ikke testet | low | Ingen e2e-test dekker dem. ✓-delen avvist: overskriftens navn testes alt med `exact: true` | patch |
| 7 | E7, B7 | `Feilliste` lager `ResizeObserver` på nytt ved hver render | low | `avvisning.feil.map(...)` gir ny tabell hver render, og effekten avhenger av `[meldinger]`. Rettingen er direkte (`useMemo`) | patch |
| 8 | B6 | `MAKS_FILSTOERRELSE` og `FIL_FOR_STOR` er kopier av backend uten driftsjekk | medium | En endring i `konstanter.py` eller `innlasting.py` ville ikke gitt rødt i frontend. Plasseringen i en komponentfil gir ingen navngitt skade og blir stående | patch |
| 9 | V3, E2, E3 (feilet liste), E4, B1, B2 (feilet liste) | GET-feil vises ikke: feilet detalj gir `Skeleton` med `aria-busy` uten slutt, feilet liste gir en tom velger, og feilet liste etter 201 gir en tom trigger | medium | `detalj.isError` og `liste.error` leses ikke. Intent legger visningen av *Ingen kontakt* og feil i 6.3 | defer |
| 10 | E1, E11, B3 | Ventende fokus nullstilles ikke når det ikke finnes noen `<h2>` | low | Etter 409/500/ingen kontakt uten `<h2>` står `fokus` på `"rapport"` til en `<h2>` dukker opp. Tom database finnes ikke (FR-25), så dette skjer bare når detaljen feiler eller laster. Henger sammen med 6.3 | defer |
| 11 | E3, B2 (tom database) | Tom database gir tom velger | false | EXPERIENCE.md L22 og FR-25: det syntetiske datasettet lastes inn ved tom database | avvist |
| 12 | E5, E10 | Etter 201 kan sløret stå i opptil 3 × 120 s | low | Krever at backend henger på GET etter en vellykket opplasting. En felles frist gir mer kompleksitet. Den låste 120 s-påstanden gjelder tidsavbrudd i GET | avvist |
| 13 | E6 | 500 `feilet` og 409 er usynlige | false | Intent: «Visningen av 409, 500, *Ingen kontakt* og tidsavbrudd hører til 6.3» | avvist |
| 14 | E12, B8 | Testtallene i Implementation Notes stemmer ikke med hverandre | — | Rettingen er å endre speccen. Tallene føres på nytt etter sluttverifiseringen | avvist |
| 15 | B9 | `issues.md` viser 6.2 som åpen | — | Lukkes av `sesjonslogg` når økten avsluttes | avvist |
| 16 | B10 | `fullyParallel: true` sammen med `workers: 1` | low | `fullyParallel` fantes fra før og gjør ingen skade med én worker | avvist |
| 17 | B12 | Fjerningen av ✓ avhenger av prefikset i `oppsummering` | low | `tekster.test.ts` låser teksten ordrett, så en endring der blir sett | avvist |

## Design Notes

Den røde rapporten tar overskrift og innhold som props og har «Lukk» med `onLukk`. 6.2 lagrer bare én avvisning (`Valideringsrapport | null`). 6.3 kan gjøre tilstanden om til en union uten å endre komponenten. Når avvisningen settes til `null` (Lukk, nytt valg eller ny opplasting), vises den lagrede rapporten for valgt datasett igjen.

`useMutation` prøver ikke på nytt som standard. Nye forsøk gjelder derfor bare GET.

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden er notert (tiltak 2 fra Epic 5: funn hvis over 2 × 165 s).
