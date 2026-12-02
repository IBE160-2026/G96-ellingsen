---
title: 'Story 2.2: UTF-8-dekoding av stderr i generatortesten'
type: 'bugfix'
created: '2026-12-02'
status: 'done'
route: 'oneshot'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `uv run pytest` i en vanlig PowerShell gir 3 feil i `test_ugyldige_valg_gir_exit_2_uten_filer` (tilfellene med «minst 1»): `TypeError: argument of type 'NoneType' is not iterable`. Generatoren skriver feilmeldingen «… må være minst 1» til en pipe med Windows-tegnsettet cp1252 («å» = byte `0xe5`). Testen dekoder stderr som UTF-8. Dekodingen feiler i lesetråden til `subprocess`, og `resultat.stderr` blir `None`. De tre andre tilfellene har bare ASCII i meldingen og passerer.

**Approach:** Testen starter generatoren med `python -X utf8`, så barneprosessen skriver stderr i UTF-8, det samme som testen dekoder med. Påstandene, tilfellene og meldingene beholdes uendret.

</frozen-after-approval>

## Implementation Notes

- Endret fil: `backend/tests/testdata/test_generator.py`, bare `test_ugyldige_valg_gir_exit_2_uten_filer`.
- Årsaken er gjenskapt i PowerShell uten `PYTHONIOENCODING`: `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe5` i `_readerthread`, 3 failed og 3 passed. Med `PYTHONIOENCODING=utf-8:surrogateescape`, som Claude Code-skallet arver, er alle 6 grønne. Derfor ble feilen ikke sett før speccen for Story 2.2 ble satt til `done`. Sprintstatusen står fortsatt på `review`.
- Valgt løsning: `-X utf8` bare i denne testen, den eneste som dekoder output fra generatoren (R1: flagget er begrunnet i `encoding="utf-8"` i samme kall). Generatoren endres ikke. I en konsoll skriver Python uansett riktig tegn. Å sette `PYTHONIOENCODING` i `env=` ble valgt bort, fordi man da må kopiere `os.environ` (AD-11).
- Etter review: `assert resultat.stderr is not None` med en egen melding, så en tegnsettfeil ikke lenger vises som `TypeError`.
- R2: sett rødt med meldingen endret til «minst én» (3 failed) og uten `-X utf8` (den nye påstanden slår ut). Filene er gjenopprettet, og hashene er sjekket.
- R3: `uv run pytest` i `backend/` i PowerShell uten `PYTHONIOENCODING` ga 72 passed. Med variabelen satt ga den også 72 passed.

## Review Triage Log

Iterasjon 1 (blind-hunter).

| # | Funn | Dom | Rute | Belegg |
|---|------|-----|------|--------|
| 1 | `PYTHONIOENCODING` med et annet tegnsett enn UTF-8 overstyrer `-X utf8` | low | avvist | Bekreftet med `cp1252`. Ingen i prosjektet setter variabelen til noe annet enn UTF-8. For å rette det må testen kopiere og endre `os.environ`. |
| 2 | Begrunnelsen for å velge bort `env=` er feil | false | avvist | `env=` uten `os.environ` fjerner `SYSTEMROOT`. Med `os.environ` leser koden miljøet (AD-11). Begrunnelsen står. |
| 3 | «satt til done» stemmer ikke, sprintstatusen er `review` | low | patch | Speccen står som `done` og sprintstatusen som `review`. Ordlyden er presisert. |
| 4 | Verifisering etter rettingen mangler i speccen | low | patch | R2 og R3 er ført i Implementation Notes. |
| 5 | Metadata og triagelogg mangler | false | avvist | Malen for oneshot fjerner seksjonene. Status og logg settes når speccen ferdigstilles. |
| 6 | Feil dekoding vises som `TypeError` | low | patch | Påstanden `stderr is not None` er lagt til og sett rød. |
| 7 | «cp1252» gjelder bare vesteuropeisk Windows | low | patch | Docstringen sier nå «ANSI-tegnsett (f.eks. cp1252)». |
| 8 | Generatoren skriver ANSI når stderr sendes til fil | low | defer | Gjaldt før Story 2.2 og er ikke bestilt. Ført i `deferred-work.md`. |
