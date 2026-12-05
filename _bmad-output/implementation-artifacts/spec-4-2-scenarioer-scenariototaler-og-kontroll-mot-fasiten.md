---
title: 'Story 4.2: Scenarioer, scenariototaler og kontroll mot fasiten'
type: 'feature'
created: '2026-12-05'
status: 'done'
baseline_commit: 'd854ce18d768e216ab8da6fc81976e8f5164e291'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Kjernen lager avrundede P10, P50 og P90 per måned (4.1), men gjør dem ikke om til scenarioer, og den regner ikke ut totalen for de 6 månedene som Kari skal gi videre til MRP. Det finnes heller ingen test som viser at ETS treffer en kjent fasit.

**Approach:** Den nye rene modulen `domene/scenario.py` gjør den avrundede prognosen fra `lag_prognose` om til scenarioer (Pessimistisk = P10, Forventet = P50, Optimistisk = P90) og til scenariototalene `scenario_p10`, `scenario_p50` og `scenario_p90`, som er summene av de avrundede heltallene. I tillegg kommer to tester: en håndregnet NFR-5-fasit i `backend/tests/fasit/` og 5 %-testen på `uten_stoy.csv` mot `fasit.json` (FR-24). Koblingen til pipelinen, DB og API kommer i 4.3.

## Boundaries & Constraints

**Always:**
- Ren kjerne (AD-1). `scenario.py` importerer verken `fastapi`, `sqlalchemy`, `prognos.api`, `prognos.db` eller statsforecast, og den runder ingenting. Inn kommer bare `Prognosemaaned`-heltall.
- Totalene er `sum` av de avrundede heltallene per P-verdi, gitt som Python-`int`. De regnes aldri fra rå verdier og rundes aldri på nytt (AD-5).
- En tom prognose (`()`, nivå `ingen`) gir ingen scenariomåneder, og alle tre totalene er `None`. `None` betyr udefinert og er aldri 0.
- Vakt: en prognose som ikke er tom og ikke har nøyaktig `HORISONT` (6) måneder, eller som bryter P10 ≤ P50 ≤ P90 i en måned, gir `KjoringFeil`.
- Alle produktene i input finnes i output, sortert på `produkt_id`.
- R2: hver AC-test skal ha vært sett rød. Fasitverdiene er literaler, eller de leses fra `fasit.json`, og hentes aldri fra koden selv.
- 5 %-testen: `|P50 − forventet| / forventet ≤ 0,05` i hver av de 6 månedene, og P-125 skal ha `prognosemodell == "ets"`. Feiler testen, føres det som et funn i `.logs/<bruker>/issues.md`. Data, seed, fasit og generator justeres aldri (SM-C1).

**Never:** Endringer i `pipeline.py`, `Kjoreresultat`, DB, API eller `SKJEMAVERSJON` (4.3). Endringer i `modeller.py` eller `avrunding.py`. Merknaden om bredt spenn (6.6). Endring av `testdata/`. Ny avhengighet eller konfig (R1).

## I/O & Edge-Case Matrix

| Scenario | Input | Resultat | Feil |
|---|---|---|---|
| Håndregnet fasit (NFR-5) | 2026-11 … 2027-04: P10 [8, 10, 0, 12, 9, 7], P50 [12, 15, 3, 18, 14, 11], P90 [17, 21, 6, 25, 20, 16] | totalene (46, 73, 105), og hver måned er (pessimistisk, forventet, optimistisk) = (p10, p50, p90) | – |
| `ingen` | `()` | `maaneder == ()`, totalene (None, None, None) | – |
| Feil lengde | 5 eller 7 måneder | – | `KjoringFeil` |
| Rekkefølgebrudd | en måned med p10 > p50 eller p50 > p90 | – | `KjoringFeil` |
| `syntetisk.csv` | `kjoer` → `lag_prognose` → `lag_alle_scenarioer` | 24 nøkler. 23 produkter med 6 måneder der pessimistisk ≤ forventet ≤ optimistisk, og ett med `None`-totaler | – |
| Kontroll mot fasiten (FR-24) | `uten_stoy.csv`, P-125 | ETS-P50 innenfor 5 % av `fasit.json` → `uten_stoy` → `P-125` → `forventet` i alle 6 månedene | et rødt resultat føres i `issues.md` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/typer.py` -- `Prognosemaaned(maaned, p10, p50, p90)` finnes. Legg til de frosne dataklassene `Scenariomaaned(maaned, pessimistisk, forventet, optimistisk)` og `Scenarioer(maaneder: tuple[Scenariomaaned, ...], scenario_p10: int | None, scenario_p50: int | None, scenario_p90: int | None)`.
- `backend/src/prognos/domene/modeller.py` -- `HORISONT = 6` og `lag_prognose(salg, produkter, siste_maaned) -> dict[str, tuple[Prognosemaaned, ...]]`. Gjenbrukes uendret, og `HORISONT` importeres derfra.
- `backend/src/prognos/domene/feil.py` -- `KjoringFeil`.
- `backend/src/prognos/domene/pipeline.py` -- `kjoer(innhold, filnavn)` gir `salg`, `produkter` og `siste_maaned`. Brukes bare i testene.
- `backend/tests/domene/test_modeller.py` -- mønster for stier: `Path(prognos.konstanter.BACKEND_MAPPE).parent / "testdata" / …`. Kjøringen av statsforecast tar noen sekunder.
- `backend/tests/domene/test_importer.py` -- fanger `scenario.py` automatisk.
- `testdata/uten_stoy.csv` -- bare P-125, 36 måneder (2023-11 … 2026-10). `fasit.json` → `uten_stoy` → `P-125` → `forventet` har 6 desimaltall for 2026-11 … 2027-04. Sjekket under planleggingen: avviket er ≤ 0,24 %.
- `backend/tests/fasit/` -- finnes ikke ennå. Lages som pakke med `__init__.py`, slik som `tests/domene/`.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/typer.py` -- `Scenariomaaned` og `Scenarioer`.
- [x] `backend/src/prognos/domene/scenario.py` -- ny: `lag_scenarioer(prognose: tuple[Prognosemaaned, ...]) -> Scenarioer`, med vakten fra Always, og `lag_alle_scenarioer(prognoser: Mapping[str, tuple[Prognosemaaned, ...]]) -> dict[str, Scenarioer]`, sortert på `produkt_id`.
- [x] `backend/tests/fasit/__init__.py` og `backend/tests/fasit/test_scenario_fasit.py` -- den håndregnede raden i matrisen. Prognose og totaler står som literaler, og prognosen sendes direkte til `lag_scenarioer` (NFR-5).
- [x] `backend/tests/domene/test_scenario.py` -- radene `ingen`, feil lengde, rekkefølgebrudd og `syntetisk.csv` i matrisen. I tillegg en test på at hver scenariomåned er identisk med P-verdiene (F6), og en på at totalene er `int` og ikke `numpy`-typer.
- [x] `backend/tests/domene/test_kontroll_uten_stoy.py` -- 5 %-testen (FR-24). `forventet` leses fra `fasit.json`, og månedene sammenlignes med literalene 2026-11 … 2027-04.

**Acceptance Criteria:**
- Given `syntetisk.csv` gjennom `kjoer` og `lag_prognose`, when `lag_alle_scenarioer` kjøres, then er Pessimistisk ≤ Forventet ≤ Optimistisk i alle månedene for de 23 produktene med prognose, og *ingen*-produktet har `None` i alle tre totalene.
- Given hele testpakken, when `cd backend; uv run pytest` kjøres i PowerShell uten `PYTHONIOENCODING`, then er alt grønt, også `test_importer.py`.

## Implementation Notes

- Implementeringsagenten kjørte 8 kodemutasjoner i `scenario.py`, og hver ga minst én rød test (R2). Hovedøkta gjentok mutasjonen «`None` → 0» og fikk 3 røde tester.
- 5 %-testen: avviket for ETS er målt til 0,06–0,24 %. Med grensen 0,1 % blir testen rød. Sesongnaiv ble kjørt i et eget skript og ga 17,2–19,4 %, så den ville feilet. Testen er grønn, så ingen funn er ført i `issues.md`.
- Kjørt i PowerShell uten `PYTHONIOENCODING`: 318 passed. Alle de nye filene har LF.
- `ruff` er ikke installert i backend-miljøet, så lint er ikke kjørt (R1: ingen ny avhengighet).

## Spec Change Log

## Review Triage Log

Runde 1 (blind, edge case, verification gap):

| # | Funn | Vurdering | Begrunnelse / rute |
|---|---|---|---|
| 1 | Seks måneder med like, usorterte eller hullete `maaned` passerer vakten (edge, blind) | low | Når ikke fram: eneste kilde er `lag_prognose`, der `etterbehandle` (4) krever nøyaktig `horisont(siste_maaned)`. Fiksen er en ny vakt. Avvist. |
| 2 | Negativ P-verdi passerer (edge, blind) | low | Når ikke fram: `rund_ikke_negativ` setter alle P-verdier til minst 0 i 4.1. Fiksen er en ny vakt. Avvist. |
| 3 | `int(sum(...))` kutter desimaltall stille (edge, blind) | low | Når ikke fram: `etterbehandle` lager `Prognosemaaned` med `int(...)`. Fiksen er en ny vakt. Avvist. |
| 4 | Feltene i `Scenariomaaned` blir `numpy`-typer ved `numpy`-input (edge) | low | Når ikke fram av samme grunn som 3. Avvist. |
| 5 | `numpy`-testen sjekker ikke feltene per måned (edge) | low | Følger av 4. Avvist. |
| 6 | `scenario.py` laster statsforecast indirekte gjennom `modeller.HORISONT` (VG) | low | Code Map ba om importen. Ingen skade: 4.3 laster `modeller` uansett, og importtesten forbyr ikke statsforecast i `domene/`. Avvist. |
| 7 | `KjoringFeil` fra `lag_alle_scenarioer` nevner ikke `produkt_id` (blind) | low | Når ikke fram i dag, og skallet erstatter meldingen med `KJORING_MELDING`. Fiksen er ny try/except. Avvist. |
| 8 | `test_syntetisk` sjekker ikke totalene for de 23 produktene (blind) | low | Ekte hull: `None`-totaler eller ombyttede totaler for et produkt med måneder ville passert. Patch: kontroll av `int`, ikke `None` og P10 ≤ P50 ≤ P90 på totalene. |
| 9 | `Scenarioer` håndhever ikke at tomme måneder betyr `None`-totaler (blind) | low | Utvikleren vil neppe møte dette, og fiksen er en ny `__post_init__`-vakt. Avvist. |
| 10 | `tuple(forventet) == MAANEDER` er avhengig av rekkefølgen på nøklene (blind) | false | `generator.py` skriver med `sort_keys=True`, og `ÅÅÅÅ-MM` sortert er kronologisk. Rekkefølgen er fast. Avvist. |
| 11 | Leksikografisk sortering («P-10» før «P-9») (blind) | false | Samme sortering på `produkt_id` som `lag_prognose` og `pipeline.kjoer` (AD-1). Visningsrekkefølgen er `rang` (AD-7). Avvist. |
| 12 | To fulle statsforecast-kjøringer uten felles fixture (blind) | low | Hele pakken tar 16 sekunder. En fixture gir mer kompleksitet. Avvist. |
| 13 | Testene av vakten sjekker bare feiltypen (blind) | false | Lengdetestene har gyldig rekkefølge, og rekkefølgetestene har 6 måneder. Hver test kan bare slå ut på sin egen regel, og mutasjonene i R2 bekrefter det. Avvist. |
| 14 | F6-testen og NFR-5-testen overlapper (blind) | low | Kosmetisk. Avvist. |

Utfall: patch 8 er gjort og sett rød (P10- og P90-totalene byttet om gir `assert 911 <= 839` i `test_syntetisk`). Ingenting er utsatt. Etter patchen: 318 passed i PowerShell uten `PYTHONIOENCODING`.

## Design Notes

R2-mutasjoner som skal gi rødt: totalene fra P50 for alle tre, `None` byttet med 0, ingen vakt, `round(x * 1.1)` i totalen, og at 5 %-grensen skjerpes til 0,1 % eller at modellen byttes til sesongnaiv. For sesongnaiv er avviket anslått til om lag 19 % ut fra trenden, men det er ikke målt.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; cd backend; uv run pytest` (PowerShell) -- forventet: alle tester grønne.
