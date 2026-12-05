---
title: 'Story 4.1: Prognose per produkt med nullgrense og heltallsavrunding'
type: 'feature'
created: '2026-12-05'
status: 'done'
baseline_commit: 'b45294068947e399f3c92a5212042d2b90e5b5a8'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Kjernen klassifiserer produktene etter historikknivå, men lager ingen prognose. Kari får ikke tallene for de neste 6 månedene eller spennet rundt dem.

**Approach:** To nye rene moduler i `domene/`. `avrunding.py` har `rund_ikke_negativ`, som er den eneste avrundingen av P-verdier. `modeller.py` kjører ett statsforecast-kall per `prognosemodell`, sjekker resultatet, runder det og gir hvert produkt 6 måneder med P10, P50 og P90 som heltall. Koblingen inn i pipelinen, DB og API kommer i 4.3.

## Boundaries & Constraints

**Always:**
- `rund_ikke_negativ(x)` = `np.floor(np.maximum(x, 0) + 0.5)` som `int64`. Ingen annen kode i `domene/` runder P-verdier.
- Ett `forecast(h=6, level=[80])`-kall per modell, over alle produktene med den `prognosemodell`. Ingen kall for en modell uten produkter. `StatsForecast(models=[…], freq="MS", n_jobs=1)` uten `fallback_model`. Modellene er `AutoETS(season_length=12)` og `SeasonalNaive(season_length=12)`. `ds` = `pd.Timestamp` for den første i måneden, `y` = `antall` som float og `unique_id` = `produkt_id`. P50 er modellkolonnen, P10 er `-lo-80` og P90 er `-hi-80`.
- Rekkefølgen etter kallet er fast: (1) alle P-verdier er endelige, ellers `KjoringFeil`. (2) `rund_ikke_negativ` på P10, P50 og P90. (3) P10 ≤ P50 ≤ P90 i hver måned, ellers `KjoringFeil`.
- Modellen kommer fra `Produkt.prognosemodell` (fra `nivaa.py`). `ets` får bare ETS, `sesongnaiv` får bare sesongnaiv, og `None` (nivå `ingen`) får en tom prognose, men nøkkelen finnes.
- Horisonten er de 6 månedene etter `siste_maaned` som `ÅÅÅÅ-MM`, og den er lik for alle. Gir statsforecast andre måneder, er det en `KjoringFeil`.
- Produktene behandles og returneres sortert på `produkt_id`. Samme input gir identisk output (AD-1).
- R2: hver AC-test skal ha vært sett rød. Fasitverdier står som literaler i testene.
- **Krav fra Mathias ved godkjenning:**
  1. P10, P50 og P90 settes til minst 0 og rundes til heltall, med `rund_ikke_negativ` som eneste vei.
  2. P10 ≤ P50 ≤ P90 testes på de avrundede heltallene som `lag_prognose` returnerer, ikke på de rå verdiene (F2).
  3. Modellvalget er: under 12 måneder ingen prognose, 12–23 sesongnaiv, og fra 24 ETS. Det testes på lengdene 11, 12, 23 og 24.
  4. Kjernen er ren og testes uten database. `test_avrunding.py` og `test_modeller.py` bruker ikke `klient`, `db_sti` eller noe fra `prognos.db` og `prognos.api`.
  5. NaN og inf fra modellene fanges før avrundingen og gir `KjoringFeil`.
  6. Testene sammenligner med faste tall som er bestemt på forhånd ut fra inputdataene, aldri med tall hentet fra `lag_prognose` eller statsforecast i testen selv. For sesongnaiv sammenlignes P50 med håndavledede literaler (samme kalendermåned året før, i en serie med ulike verdier per måned). Horisont, nullgrense og modellvalg sjekkes også mot literaler. Determinismetesten er den eneste som sammenligner to kjøringer med hverandre. ETS kan ikke regnes for hånd, så ETS sjekkes med literaler for horisont og antall måneder, P10 ≤ P50 ≤ P90 ≥ 0 og spionen på modellkallet.
- **Avgjørelser fra Mathias i walkthrough-en (2026-12-05):**
  1. `Prognosemaaned` beholdes som den er.
  2. `lag_prognose` gir `KjoringFeil` hvis serien til et produkt med modell har hull eller duplikate måneder, eller ikke slutter i `siste_maaned`. Docstringen er ikke nok. Testen skal være sett rød først.
  3. `rund_ikke_negativ` kaster selv `KjoringFeil` ved NaN eller inf. Formelen for endelige verdier er uendret. Dette er en presisering av AD-5 i beslutningsloggen, og testen skal være sett rød først.
  4. Unntak fra statsforecast gir `kjoring`, og stakken logges. Det bygges i 4.3 og står i beslutningsloggen og i Story 4.3 i `epics.md`.
  5. At resultatet kan avvike litt mellom maskiner, godtas. Forbeholdet står i `docs/research/teknisk.md`.
  6. 5 %-testen mot fasiten forblir i 4.2.

**Never:** Scenarioer eller summer (4.2). Endringer i `pipeline.py`, `Kjoreresultat`, DB, API eller `SKJEMAVERSJON` (4.3). Backtest (Epic 5). Grensene 12/24 i `modeller.py`. Endring av `testdata/`. Ny avhengighet eller konfig (R1).

## I/O & Edge-Case Matrix

| Scenario | Input | Resultat |
|---|---|---|
| Avrunding | −3, −0,4, 0,49, 2,5, 3,5, 1e12 | 0, 0, 0, 3, 4, 1000000000000 (`int64`) |
| F1 | ett produkt, 24 måneder | 6 måneder, alle tre P-verdiene er heltall |
| Sesongnaiv P50 | 12–23 mnd. med ulike verdier per kalendermåned | P50 = verdien i samme kalendermåned året før (literaler i testen) |
| Nær null | 2024-12 … 2026-10: 19 × 0, så 1, 0, 0, 1 (23 mnd., `sesongnaiv`; rå lo-80 ≈ −0,55, som uten nullgrensen gir −1) | (P10, P50, P90) = (0, 0, 1) i alle 6 måneder |
| Modellvalg | lengde 11 / 12 / 23 / 24 | ingen / sesongnaiv / sesongnaiv / ets |
| `ingen` | lengde under 12 | nøkkelen finnes, prognosen er `()` |
| Horisont | `siste_maaned` 2026-10 | 2026-11 … 2027-04 for alle |
| NaN/inf | rå forecast med NaN eller inf | `KjoringFeil` |
| Rekkefølgebrudd | rå P10 > P50 etter avrunding | `KjoringFeil` |
| Serie med hull eller duplikat | et produkt med modell mangler en måned eller har samme måned to ganger | `KjoringFeil` («Serien for … har hull») |
| Serie som slutter for tidlig | et produkt med modell slutter før `siste_maaned`, eller har ingen salg | `KjoringFeil` («Serien for … slutter ikke i …») |
| `rund_ikke_negativ` med NaN/inf | `[1.0, NaN]`, `inf` eller `-inf` | `KjoringFeil` («rund_ikke_negativ: NaN eller inf») |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/nivaa.py` -- `klassifiser` gir `prognosemodell`. Gjenbrukes uendret.
- `backend/src/prognos/domene/utfylling.py` -- `maanedsindeks` og `maaned_fra_indeks` for horisonten. Ikke bruk `datetime`-aritmetikk.
- `backend/src/prognos/domene/typer.py` -- `Salg` og `Produkt` finnes. Legg til den frosne dataklassen `Prognosemaaned(maaned: str, p10: int, p50: int, p90: int)`.
- `backend/src/prognos/domene/feil.py` -- `KjoringFeil` finnes. Skallet (`db/innlasting.py:191-195`) erstatter meldingen med `KJORING_MELDING`, så meldingen her er bare intern.
- `backend/src/prognos/domene/pipeline.py` -- `kjoer(innhold, filnavn)` gir `salg`, `produkter` og `siste_maaned`. Testene kan bruke den til å lage input, men den endres ikke.
- `testdata/syntetisk.csv` -- 24 produkter, `siste_maaned` 2026-10, per nivå {ingen 1, sesongnaiv 2, ets 21}.
- `backend/tests/domene/test_importer.py` -- dekker de nye modulene automatisk (ingen DB-import).
- statsforecast 2.1.1: `forecast` returnerer en DataFrame med kolonnene `unique_id`, `ds`, `<Modell>`, `<Modell>-lo-80` og `<Modell>-hi-80` (modellnavn `AutoETS` og `SeasonalNaive`). Kjøringen tar noen sekunder.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/avrunding.py` -- ny: `rund_ikke_negativ`.
- [x] `backend/src/prognos/domene/typer.py` -- `Prognosemaaned`.
- [x] `backend/src/prognos/domene/modeller.py` -- ny: `horisont(siste_maaned) -> tuple[str, ...]` og `lag_prognose(salg, produkter, siste_maaned) -> dict[str, tuple[Prognosemaaned, ...]]` med nøkler for alle produktene. Etterbehandlingen (endelighet → avrunding → rekkefølge → horisont) skilles ut i en egen funksjon som tar den rå DataFrame-en, slik at NaN- og rekkefølgetestene kan gi den konstruerte rammer uten å kalle statsforecast.
- [x] `backend/tests/domene/test_avrunding.py` -- avrundingsraden i matrisen, i tillegg til en test som feiler hvis `round(`, `.round(`, `rint(`, `floor(` eller `ceil(` står i en `domene/`-fil utenom `avrunding.py`.
- [x] `backend/tests/domene/test_modeller.py` -- de andre radene i matrisen, og for alle produktene i `syntetisk.csv`: P10 ≤ P50 ≤ P90, ingen negative, alle 24 `produkt_id` som nøkler, og *ingen*-produktet med `()`. Modellvalget og antall kall testes med en spion på `StatsForecast.forecast` som registrerer modellnavnet og `unique_id`-ene per kall (to kall for `syntetisk.csv`, ett når alle er `ets`, null når alle er `ingen`). To kjøringer gir identisk resultat.

**Acceptance Criteria:**
- Given `syntetisk.csv` gjennom `kjoer`, when `lag_prognose` kjøres, then har 23 produkter 6 måneder 2026-11 … 2027-04 med P10 ≤ P50 ≤ P90 ≥ 0, og ett har `()`.
- Given hele testpakken, when `cd backend; uv run pytest` kjøres, then er alt grønt, også `test_importer.py`.

## Implementation Notes

- `etterbehandle(raa, modellnavn, produkt_ider, maaneder)` er skilt ut og testes med konstruerte rammer. `KjoringFeil`-testene matcher den interne meldingen, slik at en manglende endelighetssjekk ikke maskeres av rekkefølgesjekken.
- R2: implementasjonsagenten kjørte 16 kodemutasjoner, og hver ga minst én rød test. Hovedøkta gjentok mutasjonen «uten nullgrense» og fikk 3 røde tester.
- `test_modeller.py` var lagret med CRLF og er gjort om til LF etter `.gitattributes`.

## Spec Change Log

- 2026-12-05, walkthrough (Mathias): avgjørelsene 1–6 er skrevet inn i den låste delen, og matrisen har tre nye rader.
  - **Hva som er endret:** `_sjekk_serier` i `modeller.py` er lagt til, og vakten for NaN/inf er lagt i `avrunding.py`.
  - **Testene:** De sju nye testene var røde før kodeendringen (R2). Meldingen i NaN-testen for `etterbehandle` nevner nå kolonnen, slik at den egne endelighetssjekken der fortsatt kan slå ut alene: uten sjekken blir 9 tester røde.
  - **Tilstand som unngås:** en sesong som forskyves uten at noe sier fra ved hull, og en INT64_MIN som slipper ut fra avrundingen uten feil.
  - **KEEP:** etterbehandlingen beholder den faste rekkefølgen (endelighet → avrunding → rekkefølge → horisont).

## Review Triage Log

Runde 1 (blind, edge case, verification gap):

| # | Funn | Vurdering | Begrunnelse / rute |
|---|---|---|---|
| 1 | Spionen sjekker ikke `season_length`, så `AutoETS()` passerer (blind, VG) | medium | VG demonstrerte at alle 24 testene passerte med `AutoETS()`. Patch: assert i spionen. |
| 2 | Grenen «mangler kolonnene» er ikke testet (blind, VG) | low | Koden er i denne diffen og testen er billig, så patch og ikke defer. |
| 3 | Regexen mangler `around`, `trunc` og `fix` (edge, blind, VG) | low | Lookbehind blokkerer `np.around(`. En direkte korreksjon av regexen, så patch. |
| 4 | `rund_ikke_negativ` gjør NaN/inf/overflow om til INT64_MIN uten feil (edge, blind) | low | Eneste kaller (`etterbehandle`) sjekker endelighet først. Verdier over 9e18 er urealistiske for salgstall. Patch: forutsetningen dokumenteres, uten ny vakt. |
| 5 | `salg` med hull eller duplikater forskyver sesongen (edge, blind) | low | Når ikke fram fra `kjoer`, fordi `fyll_ut` alltid fyller sammenhengende til `siste_maaned`. Patch: forutsetningen dokumenteres i docstringen. |
| 6 | `floor(x + 0.5)` runder 0.49999999999999994 opp (edge) | low | Ekte flyttallseffekt, men formelen er bindende (AD-5, frosset). Avvist. |
| 7 | Unntak fra `sf.forecast` blir ikke `KjoringFeil` (edge) | maybe-false | Skallet gjør andre unntak om til `uventet` (500, ingenting lagres). Uavklart om det skal være `kjoring`. Avgjøres i 4.3, der skallet kobles. Defer. |
| 8 | Duplikat `produkt_id` i `produkter` (edge, blind) | false | `pipeline.kjoer` grupperer på unik `produkt_id`. Avvist. |
| 9 | Feilformatert `siste_maaned` (edge) | false | Validert med regex før pipelinen. Avvist. |
| 10 | `ds` med annen dag enn den første passerer (blind) | low | `freq="MS"` gir alltid den første. Fiksen ville vært en ny vakt. Avvist. |
| 11 | Ekstra produkt eller duplikatrader i resultatet er ikke testet (blind) | low | Settsammenligningen og horisontsjekken fanger begge, og situasjonen er usannsynlig. Avvist. |
| 12 | `test_syntetisk` sjekker ikke hvilke produkter som går til hvilken modell (blind) | false | `test_modellvalg_paa_grensene` sjekker koblingen med literale ID-er. En ombytting ville feilet der. Avvist. |
| 13 | `MODELLNAVN` og `_lag_modell` definerer modellen to steder (blind) | low | Drift ville gitt `KjoringFeil` («mangler kolonnene») og røde spiontester. Avvist. |
| 14 | Overflødig ny sortering i `lag_prognose` (blind) | low | Kosmetisk og ufarlig. Avvist. |

Utfall: patch 1–5 er gjort. 1 og 2 ble sett røde (`AutoETS()` gir 3 røde, verifisert i hovedøkta, og uten `if mangler:` blir 5 røde). Punkt 7 står i `deferred-work.md`. Etter patchene: 297 passed i PowerShell. De nye filene ble lagret med CRLF og er gjort om til LF.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
