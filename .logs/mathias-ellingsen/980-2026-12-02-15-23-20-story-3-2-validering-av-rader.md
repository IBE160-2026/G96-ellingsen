# Story 3.2: Validering av rader

## 2026-12-02 kl. 15:23 — Mathias Ellingsen

### Oppgave
Mathias ba om å bygge Story 3.2 med `bmad-build`. Tegnsettregelen fra Epic 2-retroen (tiltak 1) skulle stå i speccen. Ved godkjenningen la han til to krav. Det skulle finnes tester for `12,5` som `antall` både i en kommafil og i en semikolonfil. Beslutning B skulle også føres i beslutningsloggen.

### Plan
- Spec: [spec-3-2-validering-av-rader-med-fullstendig-feilliste.md](../../_bmad-output/implementation-artifacts/spec-3-2-validering-av-rader-med-fullstendig-feilliste.md). Epic-konteksten `epic-3-context.md` var gyldig og ble gjenbrukt.
- Mathias svarte på to spørsmål:
  - **Beslutning B:** radfeil listes også når en kolonne mangler.
  - **Størrelsen:** speccen beholdes hel, på omtrent 2100 tokens.
- En subagent implementerte. Tre subagenter gjennomgikk koden uavhengig av hverandre (Blind Hunter, Edge Case Hunter, Verification Gap). Rettingene ble sendt tilbake til den samme subagenten som implementerte.

### Resultat
- `backend/src/prognos/domene/validering.py` (ny):
  - `valider(innhold) -> LestFil` sjekker radene for `tom_celle`, `antall_felt`, `maaned_format`, `antall_ugyldig` og `duplikat`, med ordrette meldinger og fast rekkefølge.
  - `avvist_rapport(feil)` bygger en rapport med status `avvist`.
- `backend/src/prognos/domene/typer.py`:
  - `Feilkode` har fått radkodene, og `Skallkode` er ny.
  - `LestFil` har fått feltet `mangler`.
  - Nye Pydantic-modeller: `Valideringsrapport`, `RapportFeil`, `Advarsel` og `PerNivaa` (AD-8).
- `backend/src/prognos/domene/csv.py`: `les_csv_med_filfeil` er skilt ut og brukes til beslutning B. `les_csv` oppfører seg som før.
- `backend/tests/domene/test_validering.py` (ny):
  - Én test per rad i matrisen og én per feilkode.
  - `12,5` testes både med semikolon (`antall_ugyldig`) og med komma (`antall_felt`).
  - Meldingene står ordrett i testene, og `Kjøttboller` brukes i duplikattestene.
- Beslutning B har fått en ny rad i beslutningsloggen i `docs/research/research-plan.md`.
- **Review:** 15 funn.
  - 8 er rettet: kode som aldri kunne slå ut, er fjernet (`sjekk_duplikat`, sorteringen og `RADKODER`), og det er lagt til fem tester.
  - 1 er utsatt i `deferred-work.md`.
  - 6 er avvist.
  - Alle står i Review Triage Log i speccen.
- R2: hver mutasjon er dokumentert i Implementation Notes i speccen.
- R3: hele testpakka ble kjørt i PowerShell med `Remove-Item Env:PYTHONIOENCODING` først. Resultat: 127 passed.
- Speccen er `done`. Mathias kjørte testene selv (127 passed), og storyen er satt til `done` i sprint-status. Innførselen i `docs/ki-logg.md` forklarer hvordan sorteringen av feilene ble løst etter R2. Koden ligger i `5fc267a`.

### Åpne punkter
- Regexene i AD-15 godtar `antall` med vilkårlig mange sifre og året `0000`. Store tall kan flyte over når de lagres i SQLite (står i `deferred-work.md`). Det må avgjøres i 3.3 eller 3.4, eller gjennom `bmad-correct-course`.
