# Story 5.1 – rullerende backtest i kjernen

## 2026-12-07 kl. 23:52 — Mathias Ellingsen

### Oppgave
Fullføre Story 5.1 med `bmad-build`. Forrige økt stoppet midt i implementeringen uten commit. Mathias ville også ha bekreftet at de to presiseringene står i speccen: lekkasjetesten skal være sett rød (R2), og `avvik` og `i_spenn` skal regnes fra avrundede heltall og testes med tall regnet for hånd.

### Plan
- Fortsatte fra spec-status `in-progress` ([spec-5-1](../../_bmad-output/implementation-artifacts/spec-5-1-rullerende-backtest-i-kjernen.md)). Begge presiseringene sto allerede under «Krav fra Mathias».
- En implementeringsagent gikk gjennom koden fra forrige økt mot speccen og kjørte mutasjoner for R2.
- Jeg kontrollerte diffen og kjørte en egen, ekte lekkasjemutasjon.
- Tre uavhengige gjennomgangsagenter (blind, edge case, verification gap), deretter triage og patcher.

### Resultat
- Ny `backend/src/prognos/domene/backtest.py` med `backtest_maaneder`, `etterbehandle_backtest` og `lag_backtest`: ett `cross_validation`-kall per modell, med modellene fra `backtest_nivaa`.
- `modeller.py`: felles etterbehandling i `rund_p_verdier`. Modelloppsett, inputramme, seriesjekk og `kjoer_modellkall` er gjenbrukbare, og `lag_prognose` oppfører seg som før.
- `typer.py`: ny dataklasse `BacktestPunkt`.
- Ny `backend/tests/domene/test_backtest.py` med 46 tester. Den dekker hele matrisen, spionen på `cross_validation`, AC-en mot `syntetisk.csv` og determinisme.
- R2 for lekkasje: `test_endret_siste_maaned_endrer_ikke_p_verdiene` ble rød da treningsserien fikk neste måneds salg (`y` forskjøvet én måned bakover). Fila ble lagt tilbake, og testen er grønn.
- R2 for heltall: `test_avvik_og_spenn_fra_heltallene` bruker tall regnet for hånd (11,6 → 12 gir avvik 2, og 9,6 → 10 gir `i_spenn` sann). Den ble rød med beregning fra de rå verdiene.
- Gjennomgangen ga 13 funn: 2 patcher (strammere `test_syntetisk`, docstrings) og resten avvist med begrunnelse i speccens Review Triage Log. Ingenting er utsatt til `deferred-work.md`.
- `uv run pytest` i PowerShell, med `PYTHONIOENCODING` fjernet: 379 passed.
- Speccen står som `done`. Mathias kjørte testene selv fra `backend/` (379 passed), og Story 5.1 er satt til `done` i sprint-status.
- Ny innførsel i `docs/ki-logg.md`. Den sier at lekkasjetesten først bare var prøvd med svake varianter, og at den ekte lekkasjen (modellen ser neste måneds salg) ble sjekket i etterkant.

### Åpne punkter
Ingen. Punktet om `done` og ki-loggen er lukket i `issues.md`.
