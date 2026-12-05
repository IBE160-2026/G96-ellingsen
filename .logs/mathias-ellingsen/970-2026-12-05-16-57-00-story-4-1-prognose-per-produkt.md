# Story 4.1: prognose per produkt

## 2026-12-05 kl. 16:57 — Mathias Ellingsen

### Oppgave
Bygge Story 4.1 med `bmad-build`: prognose for 6 måneder per produkt med P10, P50 og P90 som ikke-negative heltall, med modell etter historikknivå. Før det: en regel i AGENTS.md om at tegnsettkrav gjelder alle strømmer en prosess skriver til, og en sjekk av om `testdata/generator.py` skriver til stdout.

### Plan
- Legge tegnsettregelen inn under Policy i AGENTS.md, og sjekke generatoren.
- Kompilere `epic-4-context.md` med en subagent, sjekke statsforecast 2.1.1 i praksis og skrive specen ([spec-4-1](../../_bmad-output/implementation-artifacts/spec-4-1-prognose-per-produkt-med-nullgrense-og-heltallsavrunding.md)).
- Mathias godkjente specen med seks krav, som er skrevet inn i den låste delen (blant annet at tester sammenlignes med faste tall bestemt på forhånd).
- Implementere med en subagent, sjekke diffen og matrisen selv, og kjøre tre uavhengige reviewere (blind, edge case, verification gap).

### Resultat
- AGENTS.md: ny regel om at tegnsettkrav gjelder både stdout og stderr, verifisert ved å sende begge til fil i PowerShell.
- Generatoren skriver ikke til stdout ved vanlig kjøring, bare til filer. stderr er satt til UTF-8. Bare `--help` (argparse) skriver til stdout, og den teksten er ren ASCII i dag.
- Ny `backend/src/prognos/domene/avrunding.py` med `rund_ikke_negativ`, ny `domene/modeller.py` med `horisont`, `etterbehandle` og `lag_prognose`, og `Prognosemaaned` i `typer.py`. Ett `forecast`-kall per modell, og rekkefølgen etter kallet er endelighet → avrunding → P10 ≤ P50 ≤ P90 → horisont.
- Tester: `tests/domene/test_avrunding.py` og `test_modeller.py`, med literaler for horisont, nullgrense (0, 0, 1), sesongnaiv-P50, modellvalg på 11/12/23/24 og `syntetisk.csv`.
- Review: 14 funn. 5 ble patchet (`season_length` i spionen, testen for manglende kolonner, utvidet regex mot avrunding, og to docstringer med forutsetninger), 1 ble utsatt og 8 ble avvist. Triagen står i specen.
- R2: «uten nullgrense» ga 3 røde og `AutoETS()` ga 3 røde, begge sjekket i hovedøkta. Implementasjonsagenten kjørte i tillegg 16 mutasjoner.
- `uv run pytest` i PowerShell uten `PYTHONIOENCODING`: 297 passed.
- Specen har status `done`, og storyen står som `review` i sprint-status.yaml. De nye filene ble lagret med CRLF og er gjort om til LF.

### Åpne punkter
- Unntak fra statsforecast i `lag_prognose` blir `uventet` og ikke `kjoring`. Det avgjøres i Story 4.3 (`deferred-work.md`).
- Når Story 4.1 settes fra `review` til `done`, skal det inn en ny innførsel i `docs/ki-logg.md`.
