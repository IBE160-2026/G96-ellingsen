# Story 5.2: WAPE, intervalldekning og totaler

## 2026-12-08 kl. 00:11 — Mathias Ellingsen

### Oppgave
Bygge Story 5.2 med `bmad-build`: WAPE og dekning per produkt og modell, og totalene over mengden *S* i kjernen, med en håndregnet fasit (NFR-5). Mathias la til et krav ved godkjenningen: når sum_faktisk = 0, skal WAPE være `None` og produktet utenfor *S*, og fasittesten skal sjekke begge deler.

### Plan
- Spec: [spec-5-2-wape-intervalldekning-og-totaler.md](../../_bmad-output/implementation-artifacts/spec-5-2-wape-intervalldekning-og-totaler.md). Kravet fra Mathias står i den låste delen.
- En subagent implementerte. Tre reviewlag gikk gjennom endringen (blind, edge case og verification gap), og fire småfunn i testene ble rettet.

### Resultat
- Ny `backend/src/prognos/domene/metrikker.py` (`regn_metrikk`, `lag_metrikker`, `lag_sammendrag`) og `BacktestMetrikk` i `typer.py`. `n` telles fra `Produkt.dommer` (AD-4), så `n` = 0 til 5.3 setter dommeren.
- Nye tester: `tests/fasit/test_backtest_fasit.py` (produktene A–E, total ETS-WAPE 21/210 = 0,1 mot et snitt på 0,48) og `tests/domene/test_metrikker.py`.
- R2: testen for kravet til Mathias ble sett rød med C tatt med i *S* og med `wape` = 0. Hovedsesjonen kjørte begge mutasjonene selv. Reviewen viste at ingen test fanget omregning fra P-verdiene i stedet for de lagrede `avvik` og `i_spenn`. Det er rettet med en test som er sett rød.
- PowerShell: 408 tester grønne. Spec-en har status `done`, og sprint-status har `5-2-…: review`.
- Pipeline, DB og API er ikke endret (det kommer i 5.4).

### Åpne punkter
- I 5.3: vurder en sjekk på at `dommer` stemmer med *S*, det vil si `ets_slaar`/`ets_taper`/`lik` bare i *S* og `kan_ikke_sammenlignes` for `begge` uten salg. Det er reviewfunn 6, som ble avvist i 5.2.
- Når storyen settes til `done` i sprint-status, skal det inn en ny innførsel i `docs/ki-logg.md`.

## 2026-12-08 kl. 00:13 — Mathias Ellingsen

### Oppgave
Mathias kjørte selv testene fra `backend/` (408 bestått) og ba om å sette Story 5.2 til `done` og skrive innførselen i KI-loggen. Innførselen skulle ta med at implementeringen feilaktig påsto at en test var sett rød, og at reviewen fant det.

### Plan
- Ny innførsel nederst i `docs/ki-logg.md`, og `5-2-…: done` i `sprint-status.yaml`.

### Resultat
- Innførselen i KI-loggen har en egen del, «Feil påstand om rød test». Story 5.2 er `done`, og koden ligger i `4427336`.
- Punktet om KI-loggen i `issues.md` er lukket.

### Åpne punkter
- Sjekken av `dommer` mot *S* skal vurderes i 5.3. Punktet står allerede i `issues.md`.
