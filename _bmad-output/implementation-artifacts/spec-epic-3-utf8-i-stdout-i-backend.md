---
title: 'UTF-8 i stdout i backend (opprydding etter Epic 3)'
type: 'chore'
created: '2026-12-05'
status: 'done'
route: 'oneshot'
review_loop_iteration: 0
context:
  - '{project-root}/docs/research/research-plan.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Når stdout går til en fil eller pipe på Windows, skriver backend loggmeldingene fra `logging.basicConfig(stream=sys.stdout)` i ANSI-tegnsettet (cp1252). Det gjelder også kopien av AD-13-meldingen og stoppmeldingene for seed, så «å» blir byte `0xE5`. Beslutningen fra 2026-12-02 gjaldt bare stderr (utsatt i `deferred-work.md` fra Story 3.7).

**Approach:** Beslutningsloggen 2026-12-05 (`docs/research/research-plan.md`): legg inn `sys.stdout.reconfigure(encoding="utf-8")` først i `__main__.main`, sammen med stderr. En ny test kjører `python -m prognos` uten `-X utf8` og uten `PYTHONIOENCODING`/`PYTHONUTF8`, og leser stdout som bytes med streng `utf-8`. Testen skal være sett rød uten `reconfigure` (R2). Når endringen er ferdig, lukkes `epic-3-retro-item-9` i `sprint-status.yaml`, punktet i `.logs/mathias-ellingsen/issues.md` og punktet i `deferred-work.md`.

</frozen-after-approval>

## Implementation Notes

- `backend/src/prognos/__main__.py` (`main`): legg til `sys.stdout.reconfigure(encoding="utf-8")` ved siden av den eksisterende stderr-linja, før argparse og før `lag_app`. Oppdater kommentaren så den viser til beslutningsloggen 2026-12-05. `logging.basicConfig` i `main.py` holder på det samme `sys.stdout`-objektet, og `reconfigure` endrer det på stedet, så ingenting annet trenger å endres.
- `backend/tests/test_stderr.py`: gjenbruk `_kjoer`/`_miljoe`. Legg til en test som lager en database med gammelt skjema (samme oppsett som `test_prognos_skriver_gammelt_skjema_som_utf8`), dekoder `ut.stdout` med `"utf-8", errors="strict"` og sjekker den ordrette AD-13-meldingen (`oppstart.py:110` logger den til stdout). Den forventede teksten skrives inn som en uavhengig konstant i testen, ikke importert fra koden. Oppdater docstringen i modulen så den også nevner stdout.
- R2: kjør den nye testen med stdout-linja kommentert ut og se at den feiler (`UnicodeDecodeError` eller manglende treff). Sett linja inn igjen og se den grønn. Før begge kjøringene i notatene her.
- R3: kjør hele backend-testsuiten i PowerShell fra `backend/` med `Remove-Item Env:PYTHONIOENCODING` i samme kall.
- Ingen nye avhengigheter, flagg eller konfiglinjer (R1).

Gjort 2026-12-05:

- `backend/tests/test_stderr.py`: ny test `test_prognos_logger_gammelt_skjema_til_stdout_som_utf8`. Oppsettet av databasen med gammelt skjema og den forventede meldingen (`GAMMELT_SKJEMA`) er flyttet ut i en hjelpefunksjon og en konstant, som begge testene for `prognos` bruker. Fila ble først skrevet med CRLF av Python og er rettet tilbake til LF.
- R2, rød: testen kjørt før endringen i `__main__.py` (uten `PYTHONIOENCODING`/`PYTHONUTF8`) feilet med `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe5 in position 96`. Det var 1 feilet og 2 bestått.
- `backend/src/prognos/__main__.py`: `sys.stdout.reconfigure(encoding="utf-8")` står rett etter stderr-linja, og kommentaren viser nå til begge datoene i beslutningsloggen.
- R3, grønn: `Remove-Item Env:PYTHONIOENCODING; uv run pytest -q` i PowerShell fra `backend/` ga 265 bestått.
- Lukket: `epic-3-retro-item-9` er `done` i `sprint-status.yaml`, punktet i `.logs/mathias-ellingsen/issues.md` er avkrysset, og punktet i `deferred-work.md` har fått `resolved:`.

## Review Triage Log

- Mangler R2/R3-belegg i speccen — `false`: notatene ble skrevet mens reviewen kjørte, og de står over (rød med `0xe5`, 265 grønne i PowerShell).
- Lukking i sprint-status, issues og deferred-work er ikke gjort — `false`: det skjer i finaliseringen etter reviewen, og er nå gjort.
- Testen dekker bare AD-13-meldingen, ikke seed eller vanlige logglinjer — `low`, avvist: `reconfigure` gjelder hele strømmen, ikke enkeltmeldinger. Én melding med «å» gjennom samme handler er nok til å vise tegnsettet.
- To underprosesser med samme oppsett — `low`, avvist: to separate tester gir tydeligere feil per strøm, og kostnaden er rundt 1 s.
- Modulnavnet `test_stderr.py` dekker ikke stdout — `low`, avvist: docstringen nevner stdout, og en omdøping gir støy i historikken uten gevinst.
- `sys.stdout` kan være `None` under `pythonw` — `false`: backend startes bare med `python -m prognos` fra en konsoll (README, AD-14). Den veien er ikke vist mulig, og den samme forutsetningen gjaldt for stderr.
- `reconfigure` lekker til pytests capture-strøm i `test_cli.py` — `false`: `CaptureIO` er allerede `encoding="UTF-8"` (`_pytest/capture.py`), og hele suiten er grønn.
- Ingen innførsel i `docs/ki-logg.md` — `false`: AGENTS.md krever det når en story settes til `done` og etter en retro. Dette er et tiltak fra retroen, ikke en story.
- Kommentaren i `__main__.py` forklarer ikke avhengigheten til `basicConfig` — `low`, rettet: kommentaren sier nå at `reconfigure` endrer strømobjektet på stedet.
