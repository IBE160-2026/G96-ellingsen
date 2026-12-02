# Story 2.2: Støyfritt kontrollprodukt og stort datasett

## 2026-11-18 kl. 14:45 — Mathias Ellingsen

### Oppgave
Bygge Story 2.2 med `bmad-build`. Samme generator skal lage et kontrollprodukt uten støy, med kjente horisontverdier for 5 %-testen (Story 4.2), og et stort datasett for svartidsmålingen (Story 5.5). `.gitattributes` skal hindre at Git endrer bytes i `testdata/`.

### Plan
- Spec: [spec-2-2-stoeyfritt-kontrollprodukt-og-stort-datasett-for-svartid.md](../../_bmad-output/implementation-artifacts/spec-2-2-stoeyfritt-kontrollprodukt-og-stort-datasett-for-svartid.md). Godkjent av brukeren uten oppdeling (omtrent 1900 tokens).
- Mine valg i speccen: kontrollproduktet heter `P-125`, og parameterne trekkes etter de 24 eksisterende produktene, så `syntetisk.csv` ikke endres. Forventede verdier ligger under `fasit.json` → `uten_stoy` → `P-125` → `forventet`, avrundet til 4 desimaler. Valgene `--ut`/`--produkter`/`--maaneder` er standard 200 × 36.
- En subagent implementerte. Review i tre lag (blind-hunter, edge-case-hunter, verification-gap), og deretter patcher.

### Resultat
- `testdata/generator.py`: felles `_produkt()` for standard, kontroll og stort. Ny kategori `uten_stoy` (trendintervallene med støyandel 0). `generer_stort()`/`skriv_stort()`. `parser.error` ved ugyldige kombinasjoner.
- Nye og endrede filer: `testdata/uten_stoy.csv` er ny. `testdata/fasit.json` har ny toppnøkkel `uten_stoy`. `syntetisk.csv` er byte-identisk, SHA-256 `40d6edda…f345`. `.gitattributes` har `testdata/*.csv -text` og `testdata/*.json -text`.
- Testene i `backend/tests/testdata/test_generator.py` er utvidet. 72 tester grønne i hele backend. Hver ny test er sett rød ved mutasjon (R2), og det står i Implementation Notes i speccen.
- Reviewen ga 17 funn: 4 ble rettet, 13 ble avvist, ingen ble utsatt. Viktigste retting: en test som viser at det store datasettet følger `--seed`, har støy og bruker kategoriene i riktig rekkefølge. 20 × 36 med seed 42 er lik P-101–P-120 i `syntetisk.csv`.
- R3: standardkommandoen, `--produkter 200 --maaneder 36 --ut $env:TEMP\stort.csv` (7201 linjer) og `uv run pytest` er kjørt i PowerShell.
- Speccen er `done`, og storyen står på `review` i sprint-status.

### Åpne punkter
- Gå gjennom Story 2.2 (står på `review`), sett den til `done` i sprint-status og legg til en innførsel i `docs/ki-logg.md`.

## 2026-12-02 kl. 14:37 — Mathias Ellingsen

### Oppgave
`uv run pytest` i PowerShell ga 3 feil i `test_ugyldige_valg_gir_exit_2_uten_filer` (tilfellene med «minst 1», `TypeError: argument of type 'NoneType' is not iterable`), selv om speccen for Story 2.2 sto som `done`. Brukeren ba om å finne den faktiske årsaken og rette den uten å svekke testen, forklare hvorfor feilen ikke ble fanget, og kjøre hele suiten i PowerShell (R3).

### Plan
- `bmad-build`, oneshot-ruten: [spec-2-2-utf8-dekoding-av-stderr-i-generatortesten.md](../../_bmad-output/implementation-artifacts/spec-2-2-utf8-dekoding-av-stderr-i-generatortesten.md).
- Gjenskape feilen, rette den i testen, se rødt (R2), gjennomgang med Blind Hunter og hele suiten i PowerShell.

### Resultat
- **Årsak:** Generatoren skriver «… må være minst 1» til en pipe med Windows' ANSI-tegnsett (cp1252, «å» = `0xe5`). Testen dekoder som UTF-8. Lesetråden i `subprocess` krasjer med `UnicodeDecodeError`, og `resultat.stderr` blir `None`. De andre tre tilfellene har bare ASCII og passerte.
- **Hvorfor den ikke ble fanget:** Skallene til Claude Code (både Bash og PowerShell) arver `PYTHONIOENCODING=utf-8:surrogateescape`. Der skriver barneprosessen UTF-8, og alle tester var grønne. Uten variabelen, slik brukerens PowerShell er, gir den 3 failed. R3 ble altså formelt fulgt, men i et skall som ikke er likt brukerens.
- **Retting** i `backend/tests/testdata/test_generator.py`: generatoren startes med `python -X utf8`. I tillegg kom `assert resultat.stderr is not None` med en tydelig melding. Tilfellene og påstandene er uendret. Generatoren er ikke endret.
- R2: sett rødt med endret melding («minst én») og uten `-X utf8`. Filene er gjenopprettet, og hashene er sjekket.
- R3: `uv run pytest` i `backend/` i PowerShell med `PYTHONIOENCODING` fjernet ga 72 passed, og med variabelen satt også 72 passed.
- Review (Blind Hunter): 8 funn. 4 ble rettet, 3 avvist og 1 utsatt til `deferred-work.md` (generatoren skriver ANSI når stderr går til fil).

### Åpne punkter
- Testkjøringer fra Claude Code må ha `PYTHONIOENCODING` fjernet (`Remove-Item Env:PYTHONIOENCODING`) for å speile brukerens PowerShell. Vurder om dette skal inn i R3 i `AGENTS.md`.
- Utsatt: `testdata/generator.py` skriver feilmeldinger i ANSI-tegnsett når stderr sendes til en fil (`deferred-work.md`).
- Story 2.2 står fortsatt på `review` i sprint-status. Punktet finnes allerede i `issues.md`.

## 2026-12-02 kl. 14:52 — Mathias Ellingsen

### Oppgave
Brukeren kjørte testene selv og fikk 72 passed. Deretter ba brukeren om fire ting: utvide R3 med at `PYTHONIOENCODING` fjernes, sette Story 2.2 til `done`, skrive innførselen i `docs/ki-logg.md`, og committe og pushe hele Story 2.2.

### Plan
- R3 i `AGENTS.md`, sprint-status, ki-logg og så commit av hele storyen.

### Resultat
- R3 i `AGENTS.md` sier nå at `PYTHONIOENCODING` skal fjernes med `Remove-Item Env:PYTHONIOENCODING` før testene kjøres fra Claude Code.
- `2-2-stoeyfritt-kontrollprodukt-og-stort-datasett-for-svartid: done` i `sprint-status.yaml`.
- Ny innførsel i `docs/ki-logg.md` med de tre røde testene brukeren fant, årsaken, rettingen og R3-regelen.
- Storyen ligger i `b4c3899`.
- To punkter i `issues.md` er lukket: Story 2.2 til `done` med ki-logg, og R3-utvidelsen.

### Åpne punkter
- Utsatt: `testdata/generator.py` skriver feilmeldinger i ANSI-tegnsett når stderr går til fil (står allerede i `issues.md` og `deferred-work.md`).
