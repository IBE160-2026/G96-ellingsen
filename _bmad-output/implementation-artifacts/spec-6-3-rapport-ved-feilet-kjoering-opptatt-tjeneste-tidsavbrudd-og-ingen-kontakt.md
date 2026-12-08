---
title: 'Story 6.3: Rapport ved feilet kjøring, opptatt tjeneste, tidsavbrudd og ingen kontakt'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: 'bef25b144fa0a398c1cf73359daddf45819018a7'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Etter 6.2 gir 409, 500, tidsavbrudd og *Ingen kontakt* ved opplasting ingen synlig beskjed, og feil i GET-hentingen vises ikke: en feilet detalj gir `Skeleton` med `aria-busy` uten slutt, og en feilet liste gir en tom velger (reviewfunn 9 i 6.2). Ventende fokus kan i tillegg bli hengende og stjele fokus senere (reviewfunn 10).

**Approach:** Den røde rapporten fra 6.2 får variantene *Kjøring feilet*, *Opplasting pågår allerede* og *Ingen kontakt med backend*. Akseptkriteriene og testlisten for Story 6.3 i `epics.md` gjelder ordrett. I tillegg vises GET-feil som *Ingen kontakt* (EXPERIENCE.md L329: «Datasettet kan ikke hentes. Rapporten viser *Ingen kontakt med backend*»), og ventende fokus nullstilles alltid. De to utsatte punktene fra 6.2 i `deferred-work.md` lukkes.

## Boundaries & Constraints

**Always:**
- Opplasting: `rapport` med `status: "feilet"` (409 `opptatt`, 500 `kjoring`/`uventet`/`tidsavbrudd`) gir overskriften `KJORING_FEILET_OVERSKRIFT` og `melding` fra hver `feil` uendret under. Klientens `tidsavbrudd` gir samme overskrift og `TIDSAVBRUDD`. `ingen_kontakt` gir `INGEN_KONTAKT`. `feil` (utenfor kontrakten, for eksempel `{detail}`) gir overskriften uten tekst under, fordi `detail` ikke er en norsk brukertekst (NFR-4).
- *Ingen kontakt* bruker `RoedRapport` med `INGEN_KONTAKT` som `<h2>`, så «fokus til teksten» er samme mål som rapportoverskriften.
- GET-feil (alle `UtfallFeil`, også 404, 5xx og tidsavbrudd) i lista eller detaljen for valgt datasett gir *Ingen kontakt* etter nye forsøk etter `skalProeveIgjen`, med fokus på teksten.
- Bytte av datasett som feiler: velgeren går tilbake til datasettet som var valgt før, og *Ingen kontakt* vises (epics: «forrige datasett blir stående i datasettvelgeren i alle variantene»). Under hentingen vises *Datasett byttes* som i 6.2.
- 201 der `invaliderDatasettListe` eller hentingen av det nye datasettet feiler: forrige valg blir stående, og *Ingen kontakt* vises.
- Alle røde varianter: «Lukk», ny opplasting eller nytt datasettvalg fjerner feilen. Etter «Lukk» får **Last opp CSV** fokus.
- **«Lukk» uten godkjent rapport å vise (beslutning fra Mathias 2026-12-08, valg A):** Feilet lista eller første detalj ved første innlasting, fjerner «Lukk» feilen og henter på nytt (`refetch`). Kari ser *Datasett byttes* og så rapporten eller *Ingen kontakt* igjen. Fokus går til **Last opp CSV** som etter annen «Lukk».
- `useLayoutEffect` for fokus setter `fokus` til `null` hver gang den kjører med et mål, også når målet mangler.

**Never:** Ingen endring i backend, `next.config.ts`, `klient.ts`, `skjema.ts` eller `skalProeveIgjen`. Ingen `aria-live`, `role="alert"`, toast, modal eller ikon i de røde variantene. Ingen tekst skrives om i frontend. Produktdetalj («Kunne ikke hente data for …») hører til 6.5.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| 500 `kjoring`/`uventet` | POST svarer `{rapport}` | rød, overskrift + backendens melding | fokus `<h2>`, valg uendret |
| 500 `tidsavbrudd` | backendens 110 s | backendens melding, ikke `TIDSAVBRUDD` | som over |
| Klientens 120 s | ingen svar | `TIDSAVBRUDD` | slør borte, fokus `<h2>` |
| 409 `opptatt` | `{rapport}` | backendens 409-tekst | som over |
| Ingen kontakt, POST | nett, 502, ikke-JSON | `INGEN_KONTAKT` | fokus på teksten |
| Ingen kontakt, bytte | detalj feiler | `INGEN_KONTAKT`, velgeren tilbake til forrige | fokus på teksten |
| Ingen kontakt, første innlasting | lista eller første detalj feiler | `INGEN_KONTAKT` | fokus på teksten |
| 201, oppfølging feiler | lista eller detaljen feiler | `INGEN_KONTAKT`, forrige valg står | fokus på teksten |
| Hengende fokus | detaljen holdes, så 409, så «Lukk», så slippes detaljen | fokus blir på **Last opp CSV** | N/A |

</frozen-after-approval>

## Code Map

- `frontend/components/dashbord.tsx` -- tilstanden. `avvisning: Rapport | null` blir en union (for eksempel `{ type: "avvist", rapport } | { type: "feilet", meldinger } | { type: "ingenKontakt" }`). `onSettled` håndterer alle utfall. `velg` henter det nye datasettet før valget lagres. Fokus-effekten nullstilles alltid.
- `frontend/components/roed-rapport.tsx` -- `RoedRapport` og `Feilliste` brukes uendret. Meldingene under *Kjøring feilet* kan vises med `Feilliste` eller `<p>`.
- `frontend/components/valideringsrapport.tsx` -- `null` = laster. Ikke endre.
- `frontend/lib/api/sporringer.ts` -- `datasettDetaljSporring`, `useDatasett`, `useDatasettDetalj`, `UtfallFeil`. `klient.fetchQuery` kaster `UtfallFeil`. `prefetchQuery` svelger feilen, så les `getQueryState(...).status` eller bytt til `fetchQuery` i opplastingen.
- `frontend/lib/tekster.ts` -- `KJORING_FEILET_OVERSKRIFT`, `TIDSAVBRUDD`, `INGEN_KONTAKT` finnes og er låst i `tests/tekster.test.ts`.
- `frontend/tests/klient.test.ts:108` -- Vitest for 120 s → `tidsavbrudd` finnes. Den er testlistens Vitest-punkt og skal sees rød (R2).
- `frontend/e2e/opplasting.spec.ts:317-381` -- «Andre utfall» fra 6.2 (409 med `{detail}`, 500, ingen kontakt, tidsavbrudd) sjekker at overskriften er uendret. Disse erstattes av 6.3-testene. Hjelperne `aapneSide`, `lastOpp`, `velger`, `rapportOverskrift`, `holdOpplasting` og mønsteret for å holde `GET /api/datasets/{id}` (UJ-4-testen) gjenbrukes.
- EXPERIENCE.md L125–128, L183–185, L227–237, L329 -- tekstene, variantene og fokusreglene.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/components/dashbord.tsx` -- feilvariantene, GET-feil, bytte med tilbakegang, 201 med feilet oppfølging, fokus-nullstilling -- AC i epics, reviewfunn 9 og 10.
- [x] `frontend/e2e/feil.spec.ts` (ny) -- testlisten i epics for 6.3 med `page.route`, pluss første innlasting, 201 med feilet oppfølging og hengende fokus fra matrisen. Forventede tekster skrives ordrett i testen, ikke importert.
- [x] `frontend/e2e/opplasting.spec.ts` -- fjern «Andre utfall»-løkka og tidsavbruddstesten der 6.3-testene dekker dem.
- [x] `_bmad-output/implementation-artifacts/deferred-work.md` -- `resolved` på de to punktene fra 6.2.

**Acceptance Criteria:**
- Gitt akseptkriteriene og testlisten for Story 6.3 i `epics.md`, når Playwright kjører dem, så er alle grønne.
- Gitt matrisen over, når hver rad kjøres i Playwright, så er den grønn.
- R2: hvert AC er sett rødt med en konkret mutasjon, ført i Implementation Notes: variantene ikke vist (6.2-oppførsel), fokus ikke flyttet, `TIDSAVBRUDD` i stedet for backendens melding, velgeren ikke tilbakestilt, fokus-nullstillingen fjernet, `KLIENTFRIST_MS`-grensen fjernet i `klient.ts` (Vitest).

## Design Notes

Bytte av datasett: `velg(id)` setter et ventende valg (velgeren og *Datasett byttes* viser det), kaller `klient.fetchQuery(datasettDetaljSporring(id))`, og lagrer valget først når hentingen lykkes. Ved feil fjernes det ventende valget og *Ingen kontakt* settes. Et svar på et eldre valg enn det siste ignoreres (sammenlign med en `ref`).

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden er notert (funn hvis over 2 × 165 s).

## Implementation Notes

**Tilstand i `dashbord.tsx`:** `avvisning` er erstattet av `roed: RoedVariant | null` (`avvist` / `feilet` med `meldinger` / `ingenKontakt`). `roedVariant(utfall)` gjør opplastingsutfallet om til en variant: `rapport` med `status: "avvist"` → *Fil avvist*, annen `rapport` (409/500) → *Kjøring feilet* med hver `melding` uendret, `tidsavbrudd` → `TIDSAVBRUDD`, `feil` (`{detail}`) → bare overskriften, `ingen_kontakt` → `INGEN_KONTAKT`. Meldingene vises som `<p>` under overskriften.

- **Bytte:** `velg(id)` setter `ventende` (velgeren og *Datasett byttes* viser den), kaller `klient.fetchQuery(datasettDetaljSporring(id))` og lagrer valget først ved suksess. Ved feil fjernes `ventende`, og *Ingen kontakt* vises. Svar på et eldre valg ignoreres med `sisteValg`-ref-en. En ny opplasting avbryter et bytte som pågår.
- **201:** `mutationFn` leser `getQueryState(['datasett']).status` etter `invaliderDatasettListe` og bruker `fetchQuery` (ikke `prefetchQuery`) for det nye datasettet. Feiler en av dem, blir svaret *Ingen kontakt*. Ved start av opplastingen låses `brukervalg` til datasettet som vises, så forrige valg står også når lista har fått et nytt første element.
- **GET-feil ved første innlasting:** `liste.isError` eller `detalj.isError` uten data (etter `skalProeveIgjen`) gir *Ingen kontakt*. En egen `useLayoutEffect` gir fokus til `<h2>` når varianten dukker opp. «Lukk» henter da på nytt med `refetch` (valg A). `proeverIgjen` holder *Datasett byttes* fram til hentingen er ferdig. Bare denne hentingen regnes med (ikke `fetchStatus`), så henting i bakgrunnen, for eksempel `refetchOnWindowFocus`, ikke får *Ingen kontakt* til å blinke eller stjele fokus. «Lukk» henter lista på nytt når `liste.isError`, også med gamle data (201 der listehentingen feilet), så det nye datasettet kommer med i velgeren.
- **Fokus:** fokus-effekten kaller `maal?.focus()` og setter alltid `fokus` til `null`.

**Tester:** `e2e/feil.spec.ts` (21 tester): 500 `kjoring`/`uventet`/`tidsavbrudd` og 409 `opptatt` med «Lukk», 409 med `{detail}`, klientens 120 s (`page.clock`), *Ingen kontakt* ved opplasting og ved bytte for nettverksfeil, 502 og ikke-JSON (med «Lukk» og nytt datasettvalg), første innlasting (lista med «Lukk» som feiler igjen, detaljen, og 404 for detaljen), 201 med feilet oppfølging (lista, der «Lukk» henter det nye datasettet inn i velgeren, og detaljen), et eldre bytte som feiler etter et nyere, en opplasting under et bytte, ny opplasting fjerner feilen, og hengende fokus. «Andre utfall»-løkka og tidsavbruddstesten i `opplasting.spec.ts` er fjernet.

**R2 – mutasjoner (kjørt mot `e2e/feil.spec.ts` i PowerShell, fila gjenopprettet etterpå):**

| Mutasjon | Resultat |
|---|---|
| M1 Variantene ikke vist (6.2-oppførsel: bare `avvist` gir rød rapport i `onSettled`) | 11 røde (alle opplastingsvariantene, 409 `{detail}`, 120 s, ny opplasting, hengende fokus) |
| M2 Fokus ikke flyttet (`setFokus("rapport")` fjernet i `onSettled`, ved feilet bytte og for GET-feil) | 18 røde |
| M3 `TIDSAVBRUDD` i stedet for backendens melding ved `kode: "tidsavbrudd"` | 1 rød (500 med `tidsavbrudd`) |
| M4 Velgeren ikke tilbakestilt (`setBrukervalg(id)` ved feilet bytte) | 3 røde (bytte med nettverksfeil, 502, ikke-JSON) |
| M5 Fokus-nullstillingen fjernet (tilbake til `if (maal) { …; setFokus(null) }`) | **0 røde – kan ikke slå ut.** Se under. |
| M6 `KLIENTFRIST_MS`-grensen fjernet i `klient.ts` (`kontroller.abort()` fjernet) | Vitest «ingen svar etter 120 s gir tidsavbrudd …» rød |
| M7 `if (sisteValg.current !== id) return;` fjernet i feilgrenen i `velg` | 1 rød («et eldre bytte som feiler etter et nyere bytte, ignoreres») |
| M8 `sisteValg.current = null` fjernet i `lastOppFil` | 1 rød («en opplasting avbryter et bytte som pågår») |
| M9 `lukk` henter lista bare når `listeFeilet` (feil uten data) | 1 rød («201 der lista ikke kan hentes etterpå …», det nye filnavnet mangler i velgeren) |

**M5 kan ikke gi rødt:** I 6.2 ble fokus hengende fordi 409/500/*Ingen kontakt* ikke ga noen `<h2>`. Nå gir hver `setFokus("rapport")` en rød rapport eller en godkjent rapport fra hurtigbufferen i samme render, og `setFokus("lastOpp")` peker på en knapp som alltid finnes. Ingen kjent vei setter altså fokus uten et mål, og matriseraden *Hengende fokus* er grønn også uten nullstillingen. Nullstillingen er bygget som speccen sier, men den er ikke bevist av en test (R2). Mathias avgjør om dette er godt nok.


## Review Triage Log

Tre lag: Blind Hunter (BH), Edge Case Hunter (EC) og Verification Gap (VG). Iterasjon 0, ingen loopback.

| # | Funn | Verdikt | Rute | Bevis |
|---|---|---|---|---|
| VG1 / BH8 | `sisteValg`-vakten i `velg` og avbrytingen av bytte i `lastOppFil` er ikke testet | medium | patch | Ingen test overlappet to bytter eller et bytte og en opplasting. Testene (a) og (b) er lagt til, og M7 og M8 er sett røde. |
| VG2 / BH3 | Testen for hengende fokus kan ikke bli rød (M5) | low | defer → Mathias | Implementeringen fant 0 røde. Ingen vei setter nå fokus uten et mål. Testen beviser ikke nullstillingen (R2). |
| BH1 / BH2 | GET-feil med 404 er ikke testet, og `resolved` i `deferred-work.md` sier «dekket» | low | patch | Lagt til testen «404 for første detalj». Tidsavbrudd i GET går gjennom den samme `isError`-veien, og `skalProeveIgjen` er uendret og har sine egne Vitest-tester. |
| BH4 | `refetchOnWindowFocus` lot *Ingen kontakt* blinke og stjal fokus | medium | patch | En feilet spørring uten data er utdatert, og `QueryClient` bruker standardinnstillingene. `henter` er nå bare `proeverIgjen`. |
| BH5 | Ingen test for «Lukk» når hentingen feiler igjen, og en dobbel `toBeFocused` | low | patch | Runden er lagt til i testen for lista, og linja er fjernet. |
| BH6 / EC2 / EC5 | Etter en 201 der lista feiler, hentes lista ikke på nytt av «Lukk», og det nye datasettet mangler | medium | patch | `listeFeilet` krever `data === undefined`. Nå brukes `liste.isError` i `lukk`, og testen er utvidet. M9 er sett rød. |
| BH7 | `default` i `roedVariant` gjør `undefined` om til *Ingen kontakt* | low | avvist | `mutationFn` kaster ikke: `lastOpp` returnerer utfall, og `fetchQuery` er pakket inn i `try`. Å rette det ville gi flere grener for en vei som ikke kan nås. |
| BH9 | Kommentaren øverst i `dashbord.tsx` er utdatert | low | patch | Rettet. |
| EC1 | Frakoblet nettleser (`networkMode: online`) setter GET-spørringene på pause uten feil | maybe-false (medium) | defer | Det fantes før 6.3 (6.1/6.2). Saken avgjøres av om TanStack v5 `onlineManager` blir frakoblet på `localhost` uten nett. |
| EC3 | Et svar som ikke er 201, men har en godkjent `rapport`, vises som *Kjøring feilet* | false | avvist | Kontrakten (`klient.ts` og AD-kontrakten) gir aldri en godkjent rapport med en annen status enn 201. |
| EC4 | En GET-feil under sløret flytter fokus til en låst (`inert`) `<h2>` | false | avvist | `onSettled` setter `fokus` til `"rapport"` igjen når opplastingen er ferdig, så fokus havner riktig. |
| EC6 | 409 har ingen egen overskrift | false | avvist | Always-delen sier at 409 `opptatt` skal gi `KJORING_FEILET_OVERSKRIFT`. |

**Mutasjon kjørt på nytt av reviewen (regelen fra retroen etter Epic 5):** M4 (`setBrukervalg(id)` i feilgrenen i `velg`) ga 3 røde, for byttetestene med nettverksfeil, 502 og ikke-JSON. Fila ble gjenopprettet etterpå.

**Verifisering etter patchene (PowerShell, `PYTHONIOENCODING` fjernet):** `npm test` 167/167, `tsc` rent, `npx playwright test` 39/39, `uv run pytest` 477 grønne og 1 hoppet over på 169 s.

## Etter reviewen: beslutninger fra Mathias (2026-12-08)

- **M5:** fokus-nullstillingen er fjernet, fordi den ikke kan bevises med en test. Dette avviker bevisst fra Always-delen («setter `fokus` til `null` hver gang …»). Fokus-effekten er tilbake til `if (maal) { maal.focus(); setFokus(null); }`. Testen for hengende fokus er beholdt som regresjonstest.
- **Frakoblet nettleser:** alle `*Sporring` i `lib/api/sporringer.ts` har fått `networkMode: "always"` (NFR-1). Testen «dashbordet laster når nettleseren melder at den er frakoblet» i `e2e/feil.spec.ts` er grønn med innstillingen og rød uten. Den ble kjørt i PowerShell, og fila ble gjenopprettet etterpå.
- Begge beslutningene er ført i beslutningsloggen i `docs/research/research-plan.md`.
- **Opplastingen:** `useMutation` i `dashbord.tsx` har også fått `networkMode: "always"` (NFR-1, beslutningsloggen). Testen «opplastingen gir godkjent rapport når nettleseren melder at den er frakoblet» i `e2e/feil.spec.ts` er grønn med innstillingen og rød uten. Den ble kjørt i PowerShell, og fila ble gjenopprettet etterpå.
