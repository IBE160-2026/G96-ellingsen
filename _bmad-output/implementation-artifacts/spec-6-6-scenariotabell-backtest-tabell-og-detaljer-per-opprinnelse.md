---
title: 'Story 6.6: Scenariotabell, backtest-tabell og detaljer per opprinnelse'
type: 'feature'
created: '2026-12-09'
status: 'done'
baseline_commit: 'b446ca19cb3d57bbe0c5183335470c3cf388812d'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `data-omraade="scenario"`, `"backtest"` og `"detaljer"` er tomme. Kari ser ikke scenariotallene hun skal gi videre, ikke backtesten mot baseline og kan ikke regne WAPE etter.

**Approach:** Tre tabellpaneler viser produktdetaljen fra `useProdukt` uendret, med de samme laste- og feiltilstandene som grafen. Akseptkriteriene og testlisten for Story 6.6 i `epics.md` gjelder ordrett.

## Boundaries & Constraints

**Always:**
- Alle tall vises uendret fra API-et: sumraden i scenariotabellen er `scenariototal`, WAPE og dekning er `metrikk.wape`/`metrikk.dekning`, sumraden i detaljene er `metrikk.sum_faktisk`/`metrikk.sum_avvik`. Frontend summerer, sorterer og regner ingenting.
- Tilstand velges bare ut fra `historikknivaa`/`prognose` (scenario), `backtest_nivaa` (backtest og detaljer) og `dommer` (dommerlinjen). Grensene 12/18/24/30 finnes ikke i frontend.
- Tekster ordrett fra `tekster.ts` (`PANEL_SCENARIOER`, `PANEL_BACKTEST`, `SCENARIO_MERKNAD`, `INGEN_PROGNOSE`, `ETS_IKKE_BACKTESTET`, `INGEN_BACKTEST_TABELL`, `dommerTekst`, `VIS_DETALJER`, `SKJUL_DETALJER`). Nye tekster legges i `tekster.ts` med test.
- Stil fra DESIGN.md: `data-table` (13 px, hode i `surface-subtle`, `gridline` mellom rader), tall høyrejustert med `tabular-nums`, sumrad (`tfoot`) i vekt 600 med kantlinje over, P10/P50/P90 som 12 px dempet undertekst, dommerlinjen som tekst uten farge. Udefinert WAPE er «–» med skjult «udefinert».
- Ekte `<table>` med `<caption>`, `scope="row"` på måned og «Sum», `scope="col"` på kolonner, ingen tabstopp. Merknaden alltid under scenariotabellen, koblet med `aria-describedby`.
- Laster/feil: samme 150 ms-regel og `Skeleton` med `aria-busy="true"` som grafen, også under *Datasett byttes*. Feiler hentingen, er tabellene tomme (ingen egen feiltekst, ingen «Prøv igjen»).
- Detaljtabellen i full bredde i `data-omraade="detaljer"`, knappen under dommerlinjen i backtest-panelet. Åpen/lukket i `sessionStorage` med try/catch, på tvers av produkter. Ingen knapp ved `backtest_nivaa = ingen`, bare baseline-kolonner ved `sesongnaiv`.
- **Avgjort av Mathias 2026-12-09** (føres som nye rader i beslutningsloggen i `docs/research/research-plan.md`):
  - Skjult caption på scenariotabellen: «Scenarioer for {produkt_id} per måned, med sum». På backtest-tabellen: «Backtest for {produkt_id}, siste 6 måneder: sesongnaiv baseline og ETS», og «Backtest for {produkt_id}, siste 6 måneder: sesongnaiv baseline» når ETS ikke er backtestet.
  - Synlig caption på detaljtabellen: «Detaljer per opprinnelse – {produkt_id}. Avvik = |faktisk − P50|. WAPE = Σ avvik / Σ faktisk.» (mockupens tekst, med formelen).
  - Detaljpanelet har ingen egen `<h2>`. Den synlige captionen navngir tabellen.
  - *ETS taper*-testene laster selv opp `backend/tests/data/ets_taper.csv` (unikt filnavn, via `page.request.post`) og velger datasettet og `ETS-TAPER`. De bygger aldri på at seed-dataene tilfeldigvis gir `dommer = ets_taper`.
  - FR-19 og FR-26 fullføres her: graf, scenariotabell og backtest-tabell viser alltid samme produkt (`hentProdukt`) og bytter når Kari velger et nytt produkt med klikk eller piltast. Valgt produkt blir stående i graf og alle tabeller når søket fjerner det fra listen, også ved *Søk uten treff*.

**Never:** Ingen endring i backend, `klient.ts`, `skjema.ts`, `sporringer.ts` eller `next.config.ts`. Ingen ny avhengighet (R1). WAPE-linjen og responsiv layout under 1024 px hører til 6.7–6.8. Grafens oppførsel fra 6.5 endres ikke.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| begge | P-101 (36 mnd) | 6 scenariorader + sum, backtest med to kolonner og dommerlinje, knapp for detaljer | N/A |
| bare baseline | P-123 (20 mnd) | baseline-kolonne, ETS-kolonnen med `ETS_IKKE_BACKTESTET`, ingen dommerlinje, detaljer bare med baseline-kolonner | N/A |
| ingen backtest | P-122 (15 mnd) | scenariotabell med rader, `INGEN_BACKTEST_TABELL` i stedet for tabellen, ingen dommerlinje eller knapp | N/A |
| nivå ingen | P-121 (8 mnd) | `INGEN_PROGNOSE` i stedet for radene + merknaden, ingen backtest | N/A |
| ETS taper | testen laster opp `ets_taper.csv` selv og velger `ETS-TAPER` | begge WAPE-tallene og «ETS taper mot baseline», grafen viser fortsatt «ETS · 6 måneder fram» | N/A |
| Nytt valg (FR-19) | P-101 → P-102 med klikk, så med pil ned | grafens `<h2>`, scenariotabellen og backtest-tabellen viser det nye produktet, tallene lik API-et for det | N/A |
| Utenfor søket (FR-26) | P-101 valgt, søk «P-11», så søk uten treff | graf og alle tabeller viser fortsatt P-101 | N/A |
| Detalj feiler | `page.route` 500 | tabellområdene tomme, grafen viser feilen | Ingen *Ingen kontakt* |

</frozen-after-approval>

## Code Map

- `frontend/components/dashbord.tsx` -- L398–411: `grafProdukt`, `produkt` (`useProdukt`) og `listeLaster` gir de samme props til tabellene som til `Graf` (L399–405). Fyll `data-omraade="scenario"`, `"backtest"`, `"detaljer"`. `visHentefeil` skal ikke ta med detaljen.
- `frontend/components/graf.tsx` -- L429–483: `forrige`, `skjelettFor`, `venter`, `vist`, `skjelett` (150 ms-regelen og nullstilling ved `produkt_id === null`/`feilet`). Flytt logikken til en delt hook uten å endre oppførselen; graf-testene i `e2e/graf.spec.ts` skal være grønne uendret. L111–125 og L360–408: mønster for `sessionStorage` og `Collapsible` + `Button variant="link"` + tabell.
- `frontend/lib/vist-detalj.ts` (ny) -- `useVistDetalj({produkt_id, detalj, feilet, laster})` → `{vist, skjelett, feilet}`; brukes av `Graf` og av tabellene.
- `frontend/components/tabeller.tsx` (ny) -- `Scenariotabell`, `Backtesttabell` (med dommerlinje og knapp), `Detaljtabell`. Åpen-tilstanden for detaljene eies av en felles forelder eller dashbordet, siden knapp og tabell står i ulike områder (`aria-expanded`, `aria-controls`).
- `frontend/lib/api/skjema.ts` -- `ProduktDetaljSvar`, `Backtest`, `ModellBacktest`, `BacktestMetrikk`, `BacktestPunkt` (`maaned` = opprinnelse + 1, 6 punkter). Ikke endre.
- `frontend/lib/format.ts` -- `formaterAntall`, `formaterWape`, `formaterDekning`, `formaterMaaned`, `UDEFINERT_TEGN`. `lib/tekster.ts` -- se Always; `UDEFINERT` for skjult tekst.
- `frontend/components/produktliste.tsx` L227 -- mønster for «–» + `sr-only` «udefinert».
- `frontend/e2e/graf.spec.ts` -- hjelperne (`liste`, `rad`, `unikt`, `PRODUKTDETALJ`, `page.route`-mønster, opplasting via `page.request.post`). `backend/tests/data/ets_taper.csv` -- produktet `ETS-TAPER`, 36 mnd.
- Testdata: `testdata/syntetisk.csv` gir P-121 = 8, P-122 = 15, P-123 = 20, P-124 = 26, P-101–P-120 = 36 mnd.

## Tasks & Acceptance

**Execution:**
- [x] `frontend/lib/tekster.ts` + `tests/tekster.test.ts` -- kolonnetekstene (Måned, Pessimistisk/Forventet/Optimistisk med P10/P50/P90, Sesongnaiv baseline, ETS, WAPE, Intervalldekning, Mål, Sum, Faktisk, Baseline P50 … ETS i spenn, «ja»/«nei») og de tre caption-malene. Nye rader i beslutningsloggen (`docs/research/research-plan.md`) for de avgjorte tekstene, uten å endre eksisterende rader.
- [x] `frontend/lib/vist-detalj.ts` + `components/graf.tsx` -- trekk ut 150 ms-logikken uendret.
- [x] `frontend/components/tabeller.tsx` -- de tre tabellene med tilstandene.
- [x] `frontend/components/dashbord.tsx` -- koble detaljen og åpen-tilstanden til områdene.
- [x] `frontend/e2e/tabeller.spec.ts` (ny) -- testlisten for 6.6 i epics, matrisen, caption og `scope`, ingen tabstopp, `aria-describedby`, `Skeleton`/`aria-busy` ved treg detalj. Forventede tall leses fra API-et, tekstene skrives ordrett. NFR-5-testen regner Σ avvik / Σ faktisk fra de viste cellene og sammenligner med WAPE-cellen.

**Acceptance Criteria:**
- Gitt akseptkriteriene og testlisten for Story 6.6 i `epics.md`, når Playwright kjører dem, så er alle grønne.
- Gitt matrisen over, når hver rad kjøres i Playwright, så er den grønn.
- Gitt hele `e2e/graf.spec.ts` fra 6.5, når den kjøres etter uttrekket av hooken, så er den grønn uten endringer i testene.
- R2: hvert AC er sett rødt med en konkret mutasjon, ført i Implementation Notes, blant annet: tabellene koblet til `valgtProdukt` i stedet for `hentProdukt` (eller låst til første produkt) for FR-19, tabellene skjult når valgt produkt er utenfor filteret for FR-26, `ets_taper.csv` byttet med en fil der ETS slår baseline, sumrad regnet av radene i stedet for `scenariototal`, kolonnene byttet om, dommer valgt fra WAPE i stedet for `dommer`, `ETS_IKKE_BACKTESTET` uten `<th>ETS</th>`, knapp vist ved nivå *ingen*, Σ fra punktene i stedet for `metrikk`, `sessionStorage` fjernet, `scope` fjernet, `aria-busy` fjernet, tabellene vist ved feil.

## Implementation Notes

**Endret:** `lib/vist-detalj.ts` (ny, `useVistDetalj` trukket uendret ut av `graf.tsx`), `components/graf.tsx` (bruker hooken), `components/tabeller.tsx` (ny: `Scenariotabell`, `Backtesttabell`, `Detaljtabell`, `useDetaljerAapen`), `components/dashbord.tsx` (`produktDetalj` med de samme inputene til graf og tabeller, åpen-tilstanden for detaljene), `lib/tekster.ts` + `tests/tekster.test.ts` (kolonnetekstene, «ja»/«nei», de tre caption-malene), `e2e/tabeller.spec.ts` (ny, 18 tester), fire nye rader i beslutningsloggen. Ingen ny avhengighet eller konfig (R1).

**Valg underveis:**
- Feilet henting: alle tre komponentene returnerer `null`, så tabellområdene er helt tomme (også uten panelhode). Testen sjekker `locator("*")` = 0, som grafens test for tom liste.
- Detaljområdet har `id="detaljer-per-opprinnelse"` (målet for `aria-controls`) så lenge produktet har backtest, også når tabellen er lukket. Åpen og lastende: `Skeleton` med `aria-busy="true"` også her.
- *ETS er ikke backtestet*: `<td rowSpan={2}>` i ETS-kolonnen, `<th scope="col">ETS</th>` beholdt.
- Dommerlinjen i vekt 600 som i mockupen (`.verdict`), farge `foreground`.
- Panelene har ingen ramme, som grafpanelet fra 6.5.

**R2 – mutasjoner, hver kjørt mot `e2e/tabeller.spec.ts` med `-g`, alle røde, filene satt tilbake etterpå:**
| # | Mutasjon | Rød test |
|---|---|---|
| M1 | Scenario- og backtest-tabellen låst til første produkt (`useProdukt(valgtId, autovalg)`) | FR-19 (klikk og pil ned) |
| M2 | Tabellene skjult når valgt produkt er utenfor filteret (signal fra `Produktliste` til dashbordet) | FR-26 |
| M3 | `ets_taper.csv` byttet med en fil der ETS slår baseline (lineær trend, 36 mnd) | ETS taper |
| M4 | Sumraden regnet av radene i stedet for `scenariototal` | sumraden er `scenariototal` |
| M5 | Kolonnene *Sesongnaiv baseline* og *ETS* byttet om | backtest for *begge* |
| M6 | Dommer valgt fra WAPE-tallene i stedet for `dommer` | dommerlinjen velges fra `dommer` |
| M7 | `<th>ETS</th>` fjernet når ETS ikke er backtestet | bare baseline (20 mnd) |
| M8 | Knappen vist ved `backtest_nivaa = ingen` | ingen backtest (15 mnd) |
| M9 | Σ i detaljene fra punktene i stedet for `metrikk` | sumraden i detaljene er Σ fra `metrikk` |
| M10 | `sessionStorage` ikke lest | detaljtabellen forblir åpen … økten husker |
| M11 | `scope="row"` fjernet på månedene i detaljtabellen | caption og `scope` |
| M12 | `aria-busy` fjernet fra tabellpanelene | treg detalj, *Datasett byttes* |
| M13 | Scenariotabellen vist ved feil | feil i produktdetaljen gir tomme tabeller |
| M14 | Tabellpanelene bruker `inn.detalj` i stedet for `vist` (tomme i de 150 ms før `Skeleton`) | treg detalj (caption fra klikket til `aria-busy` er «(ingen caption)», ikke P-101) |
| M15 | `aria-busy` fjernet fra detaljområdet | *Datasett byttes* (detaljene er med i løkken) |
| M16 | Detaljområdet har `id` bare når tabellen er åpen | detaljer per opprinnelse (målet for `aria-controls` før første klikk) |
| M17 | Detaljtabellen med `tabIndex={0}` | caption og `scope` (Tab fra detaljknappen) |
| – | `backtestTabellTekst` endret («seks» for «6») | `tekster.test.ts`: tabelloverskriftene |

Mutasjonsskriptet ligger utenfor repoet (scratchpad, `mutasjoner.py`). M3 slår ut på forutsetningen `dommer = ets_taper` fra API-et, før tekstsjekken.

**Verifisering (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først):** `npm test` 210 grønne, `npx tsc --noEmit` uten feil, `npx playwright test` 90 grønne (hele `graf.spec.ts` uendret og grønn). Backend: `uv run pytest` 477 grønne og 1 hoppet over, 170 s (pytest) / 174 s (målt), under 2 × 165 s. Skjermbilder av P-101 og P-123 sammenlignet med `key-dashbord.html`: samme oppbygning (50/50, detaljer i full bredde, sumrader i vekt 600, undertekst P10/P50/P90, skillelinje foran hver modell).

**Etter reviewen (orkestratoren, PowerShell, `Remove-Item Env:PYTHONIOENCODING` først):** `npm test` 210 grønne, `npx tsc --noEmit` uten feil, `npx playwright test` 90 grønne på 1,9 min, `uv run pytest` 477 grønne og 1 hoppet over, 168 s (pytest) / 173 s (målt). Regelen fra Epic 5-retroen: reviewen kjørte M1 (FR-19, akseptkriterium) og M14 på nytt. Begge ga rød test av riktig grunn: M1 viste «Scenarioer for P-123 …» i stedet for det valgte produktet, og M14 ga «(ingen caption)» i stedet for P-101. Filene var tilbake etterpå.

**Etter Mathias' gjennomgang (2026-12-09):** Mathias kjørte testene og prøvde tabellene. Han avgjorde to punkter, og begge er ført som nye rader i beslutningsloggen.
- Ved feil i produktdetaljen står panelhodene «Scenarioer» og «Backtest (siste 6 måneder)» med tomt område under. Detaljområdet er helt tomt, og feilen og «Prøv igjen» står bare i grafen. `Scenariotabell` og `Backtesttabell` returnerer ikke lenger `null` ved `feilet`. Panelet rendres uten innhold, fordi `skjelett` er `false` ved feil. Valget «Feilet henting» under *Valg underveis* er dermed erstattet.
- Detaljknappen har pilikonet fra mockupen foran teksten: `ChevronDown` når detaljene er lukket og `ChevronUp` når de er åpne. Ikonet er 14 px (`size-3.5`), har `aria-hidden="true"` og `gap-1` som `.btn-link` i mockupen.
- Tester: «feil i produktdetaljen …» krever nå overskriften og at teksten i området er nøyaktig overskriften. Den krever også at det ikke finnes noen tabell, `Skeleton`, `aria-busy` eller knapp, og at «Prøv igjen» bare står i grafen. Ny test: «detaljknappen har pilikonet fra mockupen …» sjekker stien fra mockupen, `aria-hidden`, 14 px, at ikonet står først og at det tilgjengelige navnet bare er teksten.
- R2: begge testene ble kjørt mot koden før endringen og var røde. Feiltesten fant ingen overskrift, og ikontesten fant ingen `svg`. Etter endringen ble de i tillegg sett røde med M18 (pilene byttet om, rød på stien) og M19 (`aria-hidden="false"`, rød på attributtet). Fjernes `aria-hidden` helt, blir testen ikke rød, fordi lucide-react setter `aria-hidden="true"` selv (samme som i Story 6.4).
- Verifisering i PowerShell uten `PYTHONIOENCODING`:
  - `npm test`: 210 grønne.
  - `tsc --noEmit`: ingen feil.
  - `npx playwright test`: 91 grønne (1,8 min).
  - `uv run pytest`: 477 grønne og 1 hoppet over, 174 s (pytest) / 179 s (målt).

## Spec Change Log

## Review Triage Log

Runde 1 (Blind Hunter, Edge Case Hunter, Verification Gap), 2026-12-09.

| # | Lag | Funn | Vurdering | Begrunnelse | Rute |
|---|---|---|---|---|---|
| 1 | VG, BH | «Treg detalj»-testen sjekker ikke at tabellene viser forrige produkt de første 150 ms, bare at `aria-busy` kommer ≥ 150 ms etter klikket | medium | Stemmer: et panel som er tomt i 150 ms, gir grønn test. Delen av akseptkriteriet om 150 ms er aldri sett rød for tabellene. | patch |
| 2 | BH | *Datasett byttes*-testen tar ikke med detaljområdet | medium | Stemmer: løkken går bare over scenario og backtest. Speccen krever `Skeleton`/`aria-busy` også her. | patch |
| 3 | ECH, BH | Tabulator-løkken starter i `body`, ikke ved detaljknappen som kommentaren sier | low | Stemmer. Rettingen er direkte: fokuser knappen først. | patch |
| 4 | BH | Målet for `aria-controls` sjekkes ikke mens tabellen er lukket | low | Stemmer. Rettingen er én forventning til. | patch |
| 5 | ECH, BH | ETS-cellene matches på indeks, ikke på `maaned` | false | API-et leser punktene sortert på `modell` og `maaned` (`api/datasett.py` `_modell_backtest`), og begge modellene har de samme opprinnelsene. Design Notes krever indeks. | avvist |
| 6 | ECH, BH | `begge` med `ets = null` gir feil tekst | false | `sjekk_samsvar` (`domene/dommer.py`) krever at modellene er lik `BACKTEST_MODELLER[backtest_nivaa]`, ellers `KjoringFeil`. Tilstanden kan ikke nå API-et. | avvist |
| 7 | ECH | `begge` med `dommer = null` gir ingen dommerlinje | false | `regn_dommer` gir alltid en verdi ved `begge`, og `sjekk_dommer_satt` sjekker det. | avvist |
| 8 | ECH, BH | Nivå ulik *ingen* med tom `prognose` gir «Ingen prognose» | false | Backenden gir 6 prognosepunkter og `scenariototal` når historikknivået ikke er *ingen*. Tilstanden kan ikke nå API-et. | avvist |
| 9 | ECH, BH | Fire uavhengige 150 ms-timere kan gi blandede paneler | low | Timerne starter i samme commit med samme inputer. I verste fall viser ett panel `Skeleton` én frame før et annet, aldri to ulike produkter. Rettingen er en omskriving av dashbordet. | avvist |
| 10 | ECH, BH | Knapteksten «(6)» er fast | false | `VIS_DETALJER` er ordrett fra `tekster.ts` etter speccen, og backtesten har alltid 6 punkter (AD-7). | avvist |
| 11 | ECH | Etter innlasting kan første produkt mangle backtest | false | Seed-dataene er faste. Første produkt har backtest, og testen er grønn. | avvist |
| 12 | BH | Ingen Vitest-test for `useVistDetalj` | low | Reglene dekkes av e2e-testene for graf og tabeller. En egen test er et tillegg, ikke en retting. | avvist |
| 13 | BH | Åpen/lukket leses i `useEffect`, så tabellen åpnes ett render for sent | low | Samme mønster som historikktabellen fra 6.5, valgt for at server og klient skal rendre likt. | avvist |
| 14 | BH | Faste element-id-er kan kollidere | low | Komponentene rendres én gang. Responsiv layout (6.8) får ta det opp hvis den rendrer dem to ganger. | avvist |
| 15 | BH | Hull i mutasjonslisten (ETS-kolonner ved `sesongnaiv`, `aria-describedby`, åpen ved bytte) | false | Testene finnes og sjekker nøyaktige kolonnelister, `aria-describedby` og åpen ved bytte. Speccens mutasjonsliste er oppfylt. | avvist |

## Design Notes

Tabellene viser samme detalj som grafen (`hentProdukt`), så graf og tabeller bytter samtidig. `useVistDetalj` kalles i hvert panel med de samme inputene; timerne går likt.

Detaljradene vises i rekkefølgen fra API-et, én rad per indeks i `backtest.sesongnaiv.punkter`; ETS-kolonnene tas fra `backtest.ets.punkter` på samme indeks (begge har samme `maaned`). Sumraden: Faktisk = `sesongnaiv.metrikk.sum_faktisk`, avvik per modell fra egen `metrikk`, tomme celler for P50 og «i spenn».

Ved nivå *ingen* rendres ingen tabell i scenariopanelet, bare teksten og merknaden.

## Verification

**Commands (PowerShell, `Remove-Item Env:PYTHONIOENCODING` først, R3):**
- `cd frontend; npm test` -- grønn.
- `cd frontend; npx tsc --noEmit` -- ingen feil.
- `cd frontend; npx playwright test` -- grønn, med backend og frontend stoppet først.
- `cd backend; uv run pytest` -- grønn, tiden notert (funn hvis over 2 × 165 s).

**Manual checks:**
- Skjermbilde av tabellene for P-101 og P-123, sammenlignet med `mockups/key-dashbord.html`.
