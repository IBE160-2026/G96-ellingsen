---
title: 'Story 6.4: Produktliste med de svakeste øverst og søk'
type: 'feature'
created: '2026-12-08'
status: 'done'
baseline_commit: '6d6ec5cc08b0a18605da5ae575c76920cdf13d3e'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Dashbordet har bare et tomt `data-omraade="produktliste"`. Kari ser ikke hvilke produkter som har de svakeste prognosene, og hun kan ikke velge eller søke etter et produkt.

**Approach:** En produktliste-komponent viser `GET …/products` i rekkefølgen fra backend, med WAPE, flagg, søk og tastaturstyring. Dashbordet eier valgt produkt og henter produktdetaljen, som 6.5 og 6.6 skal vise. Akseptkriteriene og testlisten for Story 6.4 i `epics.md` gjelder ordrett.

## Boundaries & Constraints

**Always:**
- Rekkefølgen er lista fra API-et. Frontend sorterer aldri, og søket bare filtrerer (`produkt_id.toLowerCase().includes(sok.toLowerCase())`).
- Rad: linje 1 `produkt_id` til venstre og `formaterWape(liste_wape)` høyrejustert. Linje 2 har flaggene: Lucide `Clock` + «kort historikk», `ArrowDown` + «ETS taper», ikon `aria-hidden`, `flag-badge`-stil, aldri rødt. `null`-WAPE: `<span aria-hidden>–</span>` + skjult «udefinert», eller «ingen backtest» når `backtest_nivaa === "ingen"`.
- Tilgjengelig navn (`aria-label` på raden): `{produkt_id}, WAPE {verdi}` + `, flagg: {flagg}` når raden har flagg. `{verdi}` er formatert WAPE, «udefinert» eller «ingen backtest». To flagg skilles med «, ». Malen står i `lib/tekster.ts`.
- Valgt produkt hører til datasettet. Når datasettet skifter (innlasting, godkjent kjøring, bytte), velges første rad. Valget beholdes når søket fjerner raden, og raden markeres igjen når den er tilbake.
- Produktdetaljen hentes med `useProdukt(id, produkt_id)`: med en gang ved autovalg og klikk, 200 ms etter siste piltast (også Home/End). Etter en tastaturhenting hentes naboene i det filtrerte utvalget med `prefetchQuery`.
- *Datasett byttes*: lista viser `Skeleton` med `aria-busy="true"` mens et bytte venter og til produktene er hentet.
- GET-feil for produktlista behandles som feil i datasettdetaljen i 6.3: *Ingen kontakt* ved første innlasting, ved bytte (velgeren tilbake) og ved 201 med feilet oppfølging, og «Lukk» henter på nytt.
- Telleren «Viser {x} av {n}» står alltid under søket, i en `aria-live="polite"`-region, og oppdateres 500 ms etter siste tastetrykk.

**Never:** Ingen sortering, regning eller grenseverdier i frontend. Ingen endring i backend, `next.config.ts`, `klient.ts` eller `skjema.ts`. Graf, tabeller, hopplenke, responsiv layout under 1024 px og WAPE-linjen hører til 6.5–6.8. Ingen ny avhengighet utover shadcn `input` (R1).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Innlasting | seed | rekkefølge = API, første rad valgt og hentet | lista feiler → *Ingen kontakt* |
| Pil ned | første rad valgt | neste rad `aria-selected`, én GET for den etter ≥ 200 ms | N/A |
| Søk «p-12» | seed | P-120–P-124 i samme rekkefølge, «Viser 5 av 24» | N/A |
| Søk uten treff | «xyz» | «Ingen produkter matcher «xyz».» + «Tøm søk» | valget står |
| Tab inn, valgt utenfor filter | søk aktivt | første treff får fokus, ikke valgt | N/A |
| Bytte av datasett | ny id | `Skeleton` + `aria-busy`, så første rad valgt | produkter feiler → *Ingen kontakt*, velgeren tilbake |
| Spesielle id-er | `P/1`, `P 1`, `Kjøttboller` | 200 fra `…/products/P%2F1` osv. med lik `produkt_id` | N/A |

</frozen-after-approval>

## Code Map

- `frontend/components/dashbord.tsx` -- tilstanden. Legg til produktvalg `{datasett, produkt_id}` (første rad når datasettet ikke stemmer), `useProdukter(valgtId)`, `useProdukt` for detaljen, og produktlista i `isError`-logikken (`visHentefeil`, `lukk`). `velg` og `mutationFn` henter `produkterSporring(id)` sammen med `datasettDetaljSporring(id)`. `data-omraade="produktliste"` (L299) får komponenten.
- `frontend/components/produktliste.tsx` (ny) -- `<nav aria-label="Produkter">`, `<h2>` «Produkter», søk, teller, `listbox` med roving tabindex, ingen treff, `Skeleton`. Sticky fra `lg`: `lg:sticky lg:top-0 lg:max-h-screen`, lista scroller med `overflow-y-auto`. Kolonnebreddene finnes i griddet (L298).
- `frontend/components/ui/input.tsx` (ny) -- `npx shadcn add input`, kanten `border-input`.
- `frontend/lib/api/sporringer.ts` -- `useProdukter`, `useProdukt`, `produkterSporring`, `produktSporring`, `noekler` finnes. Ikke endre.
- `frontend/lib/format.ts` -- `formaterWape`, `UDEFINERT_TEGN`. `frontend/lib/tekster.ts` -- `PANEL_PRODUKTER`, `UDEFINERT`, `INGEN_BACKTEST`, `ingenTreff`, `TOEM_SOEK`, `viserAv` finnes. Legg til `SOEK_ETIKETT` «Søk produkt-ID», `PRODUKTER_LISTE` «Produkter, svakeste først», `FLAGG_KORT_HISTORIKK`, `FLAGG_ETS_TAPER` og `produktNavn(...)`, med tester i `tests/tekster.test.ts`.
- `frontend/components/valideringsrapport.tsx` -- mønsteret for `Skeleton` med `aria-busy`.
- `frontend/e2e/opplasting.spec.ts` -- hjelperne `lastOpp`, `velger`, `unikt`, `maaneder` (kopier dem). `frontend/e2e/feil.spec.ts` -- mønsteret for `page.route` mot GET.
- `backend/tests/data/ets_taper.csv` -- gir flagget *ETS taper* (produkt `ETS-TAPER`). Seed: P-101–P-120 (36 mnd), P-121 (8), P-122 (15), P-123 (20), P-124 (26).

## Tasks & Acceptance

**Execution:**
- [x] `frontend/lib/tekster.ts` + `frontend/tests/tekster.test.ts` -- nye tekster og `produktNavn`.
- [x] `frontend/components/ui/input.tsx` -- shadcn `input`.
- [x] `frontend/components/produktliste.tsx` -- komponenten.
- [x] `frontend/components/dashbord.tsx` -- produktvalg, henting med forsinkelse og naboer, GET-feil for lista.
- [x] `frontend/e2e/produktliste.spec.ts` (ny) -- testlisten i epics for 6.4 og matrisen. Forventede tekster ordrett i testen.
- [x] `frontend/app/page.tsx` -- oppdater kommentaren.

**Acceptance Criteria:**
- Gitt akseptkriteriene og testlisten for Story 6.4 i `epics.md`, når Playwright kjører dem, så er alle grønne.
- Gitt matrisen over, når hver rad kjøres i Playwright, så er den grønn.
- R2: hvert AC er sett rødt med en konkret mutasjon, ført i Implementation Notes: lista sortert på nytt i frontend, ingen autovalg, uten forsinkelse på piltast, `toLowerCase` fjernet, valget nullstilt ved søk, `aria-busy` fjernet, `encodeURIComponent` fjernet i `klient.ts`, `aria-hidden` fjernet på ikonet.

## Design Notes

Naboene hentes bare etter en tastaturhenting. Ved autovalg er neste rad derfor ikke i hurtigbufferen, og testen «pil ned gir én forespørsel etter 200 ms» kan slå ut.

Roving tabindex: bare én rad har `tabIndex={0}`, valgt rad hvis den er i filteret, ellers første treff. Fokus på første treff velger ikke (`onFocus` velger ikke). Piltaster, Home og End flytter fokus og velger. Enter og klikk velger.

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden er notert (funn hvis over 2 × 165 s).

## Implementation Notes

- **Tilstand i `dashbord.tsx`:** `produktvalg` og `hentevalg` er `{datasett, produkt_id}`. Uten treff på datasettet som vises, gjelder første rad (`autovalg`). `byttDatasett` nullstiller begge (og en ventende piltast), så første rad blir valgt også ved bytte A → B → A. `velgProdukt(produkt_id, naboer)`: `naboer === null` (klikk, Enter, mellomrom) henter med en gang. Ellers settes `hentevalg` etter 200 ms, detaljen hentes med `prefetchQuery`, og så naboene i det filtrerte utvalget. `useProdukt(valgtId, hentProdukt)` er montert, men resultatet vises først i 6.5/6.6.
- **GET-feil for produktlista:** `produkterFeilet` er med i `visHentefeil`, og `lukk` henter lista på nytt. `velg` og `mutationFn` henter detalj og produkter med `Promise.all`, så feil i én av dem gir *Ingen kontakt* (velgeren tilbake, eller låst valg etter 201).
- **`produktliste.tsx`:** søket (`sok`) og tellerens søk (`tellerSok`, 500 ms) eies av komponenten. `<Produktliste>` har `key={valgtId ?? "ingen"}`, så søket og telleren starter på nytt når datasettet som vises, skifter (etter review: ellers kunne autovalgt første rad være valgt, men skjult av søket). Piltast på første eller siste rad gjør ingenting (ingen ny henting). `scrollIntoView` kjøres også når søket endres, så valgt rad scrolles inn når den kommer tilbake. WAPE-cellen har `data-wape`. Ved null treff vises teksten og «Tøm søk» i stedet for en tom `listbox`. «Tøm søk» setter fokus i søkefeltet. Søkefeltet er `type="text"`, så nettleseren ikke legger egen Esc-oppførsel oppå.
- **`ui/input.tsx`:** `npx shadcn add input`, så tilpasset som de andre ui-komponentene (Story 6.1): `dark:`, `outline-none` og `ring-3`/`ring-ring/50` fjernet, ellers rød `tests/tema.test.ts`. `package.json` er uendret (R1).
- **Tester:** 17 i `e2e/produktliste.spec.ts`. Etter review er disse lagt til: pil opp; tre raske piltaster (bare siste rad hentes, ingen henting for radene imellom før den); Enter og mellomrom på en rad med fokus (P-124 og P-120, siden P-123 alt er hentet ved autovalget) og klikk på P-117, der hentingen skal starte under 200 ms etter tastetrykket eller klikket; søket tømmes ved bytte av datasett. Telleren leses rett etter `fill`, så marginen på 500 ms ikke brukes opp. Seed velges eksplisitt (`aapneSeed`), siden nyeste datasett er valgt ved innlasting. Byttetestene laster opp via `page.request.post`, så seed-produktene ikke ligger i hurtigbufferen før byttet. Fasit for seed (hentet fra API-et én gang og skrevet inn som konstanter): P-123 først, ni flaggede øverst, P-109 = 17,9 % med *ETS taper*, P-121 = ingen backtest, P-117 = 45,7 %. «udefinert» testes med en egen fil (24 mnd, de siste 6 er 0).
- **R2, mutasjoner (hver kjørt mot sin test med `-g`, fila gjenopprettet etterpå):**
  - lista sortert på `produkt_id` i frontend → «rekkefølgen er lik `rang`» rød (toEqual).
  - `autovalg = null` → «første rad er valgt» rød (`aria-selected` false).
  - `TAST_FORSINKELSE_MS = 0` → «pil ned …» rød (18 ms < 200).
  - `toLowerCase` fjernet i `treffer` → «søk på små bokstaver» rød (0 av 5 rader).
  - valget flyttes til første treff når valgt rad faller ut av filteret → «valgt produkt er fortsatt valgt» rød.
  - `aria-busy` fjernet på `Skeleton`-blokken → «bytte av datasett …» rød.
  - `encodeURIComponent` fjernet i `klient.ts` → «`P/1`, `P 1` og `Kjøttboller` …» rød (ingen 200 for `P%2F1`).
  - `avbrytTast()` fjernet i `velgProdukt` → «tre raske piltaster …» rød (P-109 hentet før raden etter siste tastetrykk).
  - `key` fjernet på `<Produktliste>` → «søket tømmes ved bytte …» rød (feltet har fortsatt «p-12»).
  - Enter henter med forsinkelse (`onVelg(naa, [])`) → «valgt produkt er fortsatt valgt …» rød (212 ms, ikke under 200).
  - `aria-hidden="true"` fjernet på `ArrowDown` → testen forble **grønn**: lucide-react setter `aria-hidden="true"` selv når ikonet ikke har tilgjengelig navn. Mutasjonen kan ikke gi rødt. `aria-hidden="false"` gir rødt (Received: "false"). Bør vurderes i review.
- **Verifisering (PowerShell, `Remove-Item Env:PYTHONIOENCODING`):** `npx tsc --noEmit` 0 feil. `npm test` 172 grønne. `npx playwright test` 56 grønne (1,0 min). Etter review-rettingene er bare `e2e/produktliste.spec.ts` kjørt (17 grønne). Full verifisering kjøres av koordinatoren. `uv run pytest` 477 grønne, 1 hoppet over, 164 s (under 2 × 165 s).
- **Verifisering i reviewen (2026-12-08, PowerShell uten `PYTHONIOENCODING`):** `tsc` 0 feil, `npm test` 172 grønne, `npx playwright test` 58 grønne, `uv run pytest` 477 grønne og 1 hoppet over på 181 s (kjørt samtidig med Playwright, under 2 × 165 s). Reviewen kjørte to mutasjoner på nytt med egen kode (Epic 5, tiltak 1): `encodeURIComponent` fjernet i `klient.ts` gjør «`P/1`, `P 1` og `Kjøttboller`» rød (Received 0), og `aria-hidden="false"` på `ArrowDown` gjør flaggtesten rød (Received "false"). Filene er gjenopprettet.

## Spec Change Log

- **2026-12-09, avvik fra den låste teksten (godkjent av Mathias):** R2-kravet «`aria-hidden` fjernet på ikonet» kan ikke gi rødt. lucide-react setter `aria-hidden="true"` på ikonene selv, så å fjerne attributtet endrer ingenting. Testen «flagget har ikon og tekst, ikonet er `aria-hidden` …» sjekker likevel attributtet og blir rød med `aria-hidden="false"` (Received "false"), kjørt på nytt i reviewen. Mathias godtok det som bevis for akseptkriteriet 2026-12-09. Teksten i spec-en står uendret.
- **2026-12-09, søket nullstilles ved bytte av datasett (godkjent av Mathias):** spec-en sa ikke om søket skal stå ved bytte. Reviewen (funn 5) valgte `key={valgtId ?? "ingen"}` på `<Produktliste>`, slik at søk og teller starter på nytt. Ellers kunne første rad være valgt men skjult. Mathias godtok valget 2026-12-09, og det er ført i beslutningsloggen.

## Review Triage Log

| # | Kilde | Funn | Verdikt | Begrunnelse | Rute |
|---|---|---|---|---|---|
| 1 | VG + BH | Raske piltrykk er ikke testet. Uten `avbrytTast()` er alle testene grønne. | medium | Testen trykker `ArrowDown` bare én gang. «200 ms etter siste tastetrykk» er ikke bevist. | patch |
| 2 | VG + BH | Enter og mellomrom er ikke testet. | medium | Ingen `press("Enter")`/`press(" ")` i spec-fila. Det er den eneste måten å velge første treff på etter Tab. | patch |
| 3 | VG + BH | Ingen test sjekker at klikk henter med en gang. | low | Klikktestene poller med standard timeout, så en forsinkelse på 200 ms går gjennom. Rettes med en tidssjekk i en eksisterende test. | patch |
| 4 | BH | R2-mutasjonen «`aria-hidden` fjernet» kan ikke gi rødt. | low | lucide-react setter `aria-hidden="true"` selv. Testen sjekker likevel attributtet: `aria-hidden="false"` gir rødt (kjørt på nytt i reviewen). Rettingen ville endret spec-en. | avvist (legges fram for Mathias) |
| 5 | BH + EC | Søket står ved bytte av datasett, så første rad kan være valgt men skjult. | medium | `sok` ligger i `Produktliste`, som ikke monteres på nytt. Spec-en sier «første rad valgt» ved bytte. Eneste lesning der raden vises, er at søket nullstilles. | patch |
| 6 | BH + EC | Feil i `useProdukt` vises ikke. | medium | Det stemmer, men visningen av detaljen hører til 6.5/6.6 (Never-lista). | defer |
| 7 | BH | `scrollIntoView` kan rulle vinduet ved bakgrunnshenting. | false | `staleTime: Infinity` i `sporringer.ts` gir ingen bakgrunnshenting, og `block: 'nearest'` ruller ikke synlige rader. | avvist |
| 8 | BH | Testene finner WAPE-cellen med `span.text-right`. | low | Testen blir rød hvis stilen endres (6.8). Rettes med et `data-wape`-attributt. | patch |
| 9 | BH | `ArrowUp` og kantene er ikke testet. `indeks === -1` gir feil valg. | low | `ArrowUp` er utestet, og det er en billig tilføyelse. `indeks === -1` skjer bare når målet ikke er en rad, så første treff gir `indeks = 0`. | patch (ArrowUp) |
| 10 | BH | Søket trimmer ikke mellomrom. | false | Spec-en låser formelen `produkt_id.toLowerCase().includes(sok.toLowerCase())`, og id-er kan ha mellomrom (`P 1`). | avvist |
| 11 | BH | `exhaustive-deps` varsler. | false | Frontend har ingen lint-script og ingen eslint-konfig. | avvist |
| 12 | BH + EC | Tom tilstand: ingen datasett, eller 0 produkter, gir «Ingen produkter matcher «».». | low | Godkjente datasett har alltid produkter, og databasen har seed. Det skjer sjelden, og rettingen gir nye grener. | avvist |
| 13 | EC | Rader som kommer tilbake etter tømt søk, scrolles ikke inn. | low | Effekten avhenger ikke av `sok`. Rettingen er én avhengighet til. | patch |
| 14 | EC | `ArrowDown` på siste rad kaller `onVelg` på nytt og starter tidtakeren på nytt. | low | `ny === indeks` gir et unødvendig kall. Rettes med en vakt på én linje. | patch |
| 15 | EC | Tastene svelges med Ctrl/Alt/Meta. | low | Det skjer sjelden, og rettingen gir nye grener. | avvist |
| 16 | EC | Tellertesten kan bli ustabil når den leser etter `toHaveCount`. | low | Margen er 500 ms, men lesingen skjer etter to ventinger. Rettes ved å lese med en gang etter `fill`. | patch |
| 17 | EC | `boundingBox`-bredden kan være et desimaltall. | false | Bredden kommer fra et spor på 300/260 px i px-enheter, og testen var grønn. | avvist |
