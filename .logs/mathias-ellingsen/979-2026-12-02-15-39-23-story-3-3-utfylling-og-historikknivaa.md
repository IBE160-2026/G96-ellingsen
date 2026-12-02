# Story 3.3: utfylling, historikknivå og godkjent rapport

## 2026-12-02 kl. 15:39 — Mathias Ellingsen

### Oppgave
Implementere Story 3.3 med `bmad-build`. Manglende måneder skal fylles med 0 og gi advarsel. Hvert produkt skal få historikknivå og flagget *kort historikk*. Rapporten `godkjent` og den første versjonen av `pipeline.py` skal bygges. Mathias la til et krav ved godkjenningen: en test som viser at begge endepunktene telles med (PRD §11.2).

### Plan
- Speccen er [spec-3-3-utfylling-historikknivaa-og-godkjent-rapport.md](../../_bmad-output/implementation-artifacts/spec-3-3-utfylling-historikknivaa-og-godkjent-rapport.md). Den er på omtrent 2000 tokens, og Mathias valgte å beholde den hel.
- Jeg tok to valg selv, og begge står i speccen:
  - `sammendrag` beholder formen `{total_wape: {sesongnaiv, ets}, …}`, og bare verdiene per modell er `null`.
  - Grensene ligger i `nivaa.py`, fordi AD-6 krever det.
- En subagent implementerte. Tre subagenter gjorde review (Blind Hunter, Edge Case Hunter og Verification Gap). Implementasjonssubagenten fikk så patchene tilbake.

### Resultat
- **Nye moduler i `backend/src/prognos/domene/`:**
  - `utfylling.py` (`fyll_ut`, månedsregning som heltall)
  - `nivaa.py` (`historikklengde`, `klassifiser` og `kort_historikk`, den eneste kilden for 12, 18, 24 og 30)
  - `rangering.py` (`sett_rang`: flaggede først og deretter `produkt_id` som `str`, og den kaster hvis `liste_wape` er satt)
  - `pipeline.py` (`kjoer(innhold, filnavn)`)
- **`typer.py`** har fått `Salg`, `Produkt`, `Kjoreresultat`, `Sammendrag`, `ModellVerdier` og nivåtypene, også `Dommer`.
- **Nye tester:** `test_nivaa.py`, `test_utfylling.py`, `test_rangering.py` og `test_pipeline.py`. Fasiten for `syntetisk.csv` står som literaler: 24 produkter, `per_nivaa` {1, 2, 21} og kort historikk 3. Testen for endepunktene (2025-11 gir 12 og `sesongnaiv`, 2025-12 gir 11 og `ingen`) kjører gjennom pipelinen.
- **R2:** alle AC-testene er sett røde ved mutasjoner. Det samme gjelder den nye testen for `flagg_ets_taper` fra reviewen.
- **Review:**
  - 4 funn ble rettet som patch: testen for `flagg_ets_taper`, `match=` i WAPE-testen, og docstringene for `kjoer`, `Produkt` og `Sammendrag`.
  - 12 funn ble avvist. Alle står i Review Triage Log i speccen.
- **Verifisert:** `uv run pytest` i PowerShell med `PYTHONIOENCODING` fjernet gir 154 grønne.
- **Status:** speccen er `done`, og storyen står på `review` i `sprint-status.yaml`.

### Åpne punkter
- Gå gjennom Story 3.3, som står på `review`. Sett den så til `done` i sprint-status og legg til en innførsel i `docs/ki-logg.md`.
- `antall` med over 4300 sifre gir `ValueError` i `int()` i `fyll_ut`, ikke en `avvist`-rapport. Det er reprodusert. Punktet hører til det utsatte punktet fra 3.2 om sifre uten grense, og det må avgjøres i 3.4, sammen med overflyt i SQLite.
