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
