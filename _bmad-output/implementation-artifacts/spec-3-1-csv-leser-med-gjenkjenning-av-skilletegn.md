---
title: 'Story 3.1: CSV-leser med gjenkjenning av skilletegn'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_commit: 'c3b1f4c425a5dd14dd8bb69d658f59229f467b29'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-3-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Kari må kunne laste opp CSV-fila slik Excel lagrer den, med komma eller semikolon og med eller uten BOM, uten å velge noe selv. Det finnes ingen CSV-leser ennå. `domene/` har bare en tom `feil.py`.

**Approach:** En ren leser i `domene/csv.py` tar imot bytes, dekoder dem, velger skilletegnet ut fra overskriften og gir rader med radnummer og de tre påkrevde verdiene. Feil i fila som helhet kastes som ett domeneunntak med alle disse feilene. Leseren validerer ikke radene (det gjør Story 3.2).

## Boundaries & Constraints

**Always:**
- AD-15 ordrett: `bytes.decode("utf-8-sig")` og `csv.reader` over `io.StringIO(tekst, newline="")`. Radnummeret er `reader.line_num`. Verdiene er `str` og `strip()`-es, og overskriftene skiller mellom store og små bokstaver.
- Linjer der alle cellene er tomme (også `,,`), hoppes over, men telles med i radnummeret. Overskriften er første linje som ikke er tom.
- Meldingene skal stå ordrett som i EXPERIENCE.md:
  - `tegnkoding`: «Fila er ikke lagret som UTF-8. Lagre den som «CSV UTF-8» i Excel og prøv igjen.»
  - `skilletegn`: «Fant ikke kolonnene produkt_id, maaned og antall med komma eller semikolon som skilletegn»
  - `mangler_kolonne`: «Mangler påkrevd kolonne: {kolonne}», én feil per kolonne som mangler, i rekkefølgen `produkt_id`, `maaned`, `antall`
  - `ingen_datarader`: «Fila har ingen datarader»
- Rekkefølgen på feilene følger AD-15: `tegnkoding`, `skilletegn`, `mangler_kolonne`, `ingen_datarader`. `tegnkoding` og `skilletegn` stopper lesingen. `mangler_kolonne` og `ingen_datarader` kan komme sammen. Disse feilene har `rader = ()`.
- Ved flere like påkrevde kolonnenavn i overskriften gjelder det første.
- **Tom fil** (beslutning 2026-12-02, Mathias): en fil uten noen ikke-tom linje (0 byte, bare BOM eller bare tomme linjer) har ingen overskrift. Den gir tre `mangler_kolonne` (`produkt_id`, `maaned`, `antall`) fulgt av `ingen_datarader`, ikke `skilletegn`. En overskrift uten treff gir fortsatt `skilletegn` (AD-15).
- **Tegnsettregelen** (retro Epic 2, tiltak 1):
  - (a) Meldinger med æ, ø og å testes mot tekst skrevet ordrett i testen, aldri mot en konstant importert fra koden.
  - (b) Alt testes i samme prosess, uten underprosess.
  - (c) `tegnkoding`-testen bruker bytes fra cp1252 som ikke er gyldig UTF-8: `"Kjøttboller".encode("cp1252")` (`0xF8`) i en ellers gyldig fil. BOM-testen har æ, ø eller å i dataene.
  - (d) All fil-I/O har eksplisitt `encoding=` eller bruker bytes.
- R2: hver AC-test skal ha vært sett rød. Implementasjonsnotatene sier hvordan.

**Never:** `pandas.read_csv` eller `csv.Sniffer`. Validering av verdier, duplikater eller antall felt (Story 3.2). Pydantic-rapporten og pipelinen (Story 3.3). Nye avhengigheter eller konfig (R1). Import av `fastapi`, `sqlalchemy`, `prognos.api` eller `prognos.db` i `domene/`.

## I/O & Edge-Case Matrix

| Scenario | Input | Resultat |
|---|---|---|
| Semikolon med BOM | `﻿produkt_id;maaned;antall\nKjøttboller;2025-01;3` | `skilletegn=";"`, én rad med radnummer 2 og verdiene `("Kjøttboller","2025-01","3")` |
| Samme fil med komma og uten BOM | | samme rader |
| Ekstra kolonner før og etter | `notat,antall,produkt_id,x,maaned` | verdiene hentes etter navn, og de andre kolonnene ignoreres |
| Tom linje midt i fila | linje 3 er tom | radene får radnummer 2 og 4 |
| Kort rad | `A1;2025-01` | `antall=None` og `antall_felt=2` (3.2 gir feilen) |
| cp1252 | `Kjøttboller` kodet som `0xF8` | `tegnkoding` |
| Uavgjort | `produkt_id,maaned;antall` | `skilletegn` |
| Ingen treff | `a;b` | `skilletegn` |
| Tom fil | `b""`, `b"\xef\xbb\xbf"` eller `b"\n\n;;\n"` | tre `mangler_kolonne` og så `ingen_datarader` |
| Manglende kolonne | `produkt_id;antall` | én `mangler_kolonne` for `maaned` |
| Bare overskrift og tomme linjer | | `ingen_datarader` |
| Manglende kolonne og ingen data | `produkt_id;Antall` | `mangler_kolonne` for `maaned` og `antall`, og deretter `ingen_datarader` |

</frozen-after-approval>

## Code Map

- `backend/src/prognos/domene/feil.py` -- tom i dag. Får `DomeneFeil(Exception)` og `FilAvvist(DomeneFeil)` med `feil: tuple[Feil, ...]`. Navnet `DomeneFeil` er allerede nevnt i `tests/domene/test_importer.py`.
- `backend/src/prognos/domene/typer.py` -- ny. Inneholder frosne dataklasser:
  - `Feil(kode: Feilkode, melding: str, rader: tuple[int, ...] = ())`, der `Feilkode` er en `Literal` med de fire kodene. Story 3.2 utvider den.
  - `LestRad(radnummer, produkt_id, maaned, antall, antall_felt)`. Verdiene er `str | None`, og `None` betyr at cellen mangler.
  - `LestFil(skilletegn, antall_kolonner, rader: tuple[LestRad, ...])`.
- `backend/src/prognos/domene/csv.py` -- ny. Har `les_csv(innhold: bytes) -> LestFil` og meldingskonstantene. Modulnavnet skygger ikke for stdlib-`csv` fordi importen er absolutt (`import csv` i `prognos.domene.csv` gir stdlib). Det verifiseres i en test.
- `backend/tests/domene/test_importer.py` -- røres ikke. Den dekker AD-1 for de nye filene automatisk.
- `backend/tests/domene/test_csv.py` -- ny testfil, uten DB.

## Tasks & Acceptance

**Execution:**
- [x] `backend/src/prognos/domene/typer.py` -- lag `Feilkode`, `Feil`, `LestRad` og `LestFil` -- så 3.2 og 3.3 får faste typer.
- [x] `backend/src/prognos/domene/feil.py` -- lag `DomeneFeil` og `FilAvvist` -- domenefeil som unntak (konvensjonen *Feil*).
- [x] `backend/src/prognos/domene/csv.py` -- lag `les_csv`: dekoding, valg av skilletegn (flest påkrevde kolonner, med `skilletegn` ved uavgjort eller null), oppslag på navn, tomme linjer og feilene i fila som helhet -- AD-15.
- [x] `backend/tests/domene/test_csv.py` -- test hver rad i matrisen og hver AC. Meldingene står som literaler i testen.

**Acceptance Criteria:**
- Given den samme fila med og uten BOM, når den leses, så er `LestFil` lik i begge tilfeller.
- Given det samme innholdet med komma og med semikolon, når begge leses, så er `rader` like, med de samme radnumrene (F13).
- Given hver av de fire feilkodene, når fila leses, så kastes `FilAvvist`, og `[(f.kode, f.melding, f.rader) for f in e.feil]` er lik en liste skrevet ordrett i testen.
- Given kildekoden i `domene/csv.py`, når den søkes gjennom, så finnes ikke `pandas` eller `Sniffer`, og `prognos.domene.csv` bruker stdlibs `csv.reader`.

## Design Notes

Skilletegnet velges ved å lese den første ikke-tomme linja med `csv.reader` for både `,` og `;`, og så telle hvor mange av `{"produkt_id", "maaned", "antall"}` som finnes blant de `strip()`-ede cellene. Fila leses deretter på nytt fra starten med tegnet som ble valgt. `antall_felt` er `len(rad)` før strip og oppslag. Story 3.2 bruker det sammen med `antall_kolonner` til feilen `antall_felt`.

## Verification

**Commands:**
- `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` (PowerShell, i `backend/`) -- alle grønne, også `test_importer.py`

## Implementation Notes

- **Tom linje:** en linje regnes som tom når alle cellene, etter `strip()` og fjerning av `,` og `;`, er tomme. Regelen er den samme før og etter at skilletegnet er valgt. Derfor er `;;` tom i en kommafil og `,,` tom i en semikolonfil. Det trengs for at `b"\n\n;;\n"` skal gi tom fil før skilletegnet er kjent. En linje med bare `,` og `;` kan ikke ha gyldige verdier, så ingen data går tapt.
  - *Rettet etter review:* den løse regelen (fjern `,` og `;`) gjelder bare i søket etter overskriften og i gjenkjenningen av tom fil. Datarader etter overskriften hoppes over bare når alle cellene er tomme etter `strip()`. ` ; ` i en kommafil blir derfor en `LestRad` med `produkt_id=";"`, som Story 3.2 avviser. `;;` foran overskriften i en kommafil hoppes fortsatt over.
- **Tom fil:** overskriften letes etter med både `,` og `;`. Finner ett av søkene ingen ikke-tom linje, finnes det ingen overskrift. Da blir alle tre kolonnene `mangler_kolonne`, fulgt av `ingen_datarader`.
- **Unntaket:** `FilAvvist.args` er meldingene, slik at `str(e)` blir lesbar.
  - *Rettet etter review:* `str(e)` er nå én streng med meldingene skilt med `"; "`.
- **R2:** hver test ble sett rød med en mutasjon i `csv.py`, og fila ble satt tilbake etterpå:
  - `utf-8` i stedet for `utf-8-sig` (BOM)
  - `errors="replace"` (tegnkoding)
  - ingen avvisning ved uavgjort (skilletegn)
  - ingen hopping over tomme linjer, og streng tomregel
  - siste like kolonne i stedet for første
  - ingen `strip()`
  - fast `antall_felt`
  - `ingen_datarader` og `mangler_kolonne` undertrykt
  - meldinger uten ø og å
  - tom fil gir `skilletegn`
  - `Sniffer` i kildekoden
  - `_csv.reader` utenom `csv.reader` (spionen i testen)
- **R3:** `Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue; uv run pytest` ble kjørt i PowerShell. Resultat: 94 passed.

## Spec Change Log

## Review Triage Log

Første runde (2026-12-02). Lag: Blind Hunter (B), Edge Case Hunter (E) og Verification Gap (V).

| # | Funn | Verdict | Evidens | Rute |
|---|---|---|---|---|
| B1/E1/E6 | `csv.Error` ved celler over `field_size_limit` slipper ut som et annet unntak enn `FilAvvist` | low | Funnet er reelt, men skallet i 3.4 gjør uventede unntak om til `feilet`/`uventet` med norsk melding (AD-8). Det gir ikke 500 uten rapport. Å rette det krever en ny feilkode og en ny melding som ikke finnes i EXPERIENCE.md, og en så stor celle forekommer neppe i vanlig bruk. | avvist |
| E2 | Et anførselstegn som ikke lukkes, slår resten av fila sammen til én celle, og radene forsvinner stille | false | Den sammenslåtte cellen sluker skilletegnene, så raden får celler som mangler (`None`) eller en ugyldig `maaned`/`antall`. Valideringen i 3.2 avviser da fila med `tom_celle` eller formatfeil. Ingenting forsvinner stille. | avvist |
| B2/E3 | Radnummeret er siste fysiske linje når en celle i anførselstegn går over flere linjer | low | Funnet er reelt, men AD-15 binder `reader.line_num`. Å rette det betyr å endre arkitekturen, ikke koden. Celler over flere linjer er sjeldne i salgsdata. | avvist |
| B3 | Ingen test for celler i anførselstegn som inneholder skilletegnet | low | Det er riktig at ingen test dekker dette. Det er den viktigste grunnen til å bruke `csv.reader`, og Excel lager slike celler. Å legge til en test er en direkte rettelse. | patch |
| B4 | `_er_tom_linje` fjerner `,` og `;` inne i cellene, så en datarad med `;;` hoppes over i en kommafil | low | Bekreftet. Regelen gjelder også datarader etter at skilletegnet er valgt, mens AD-15 og speccen sier at linjer hoppes over bare når *alle cellene er tomme*. Den løse regelen trengs bare når overskriften letes etter, før skilletegnet er kjent (raden `b"\n\n;;\n"` i matrisen). Rettelsen er direkte. | patch |
| B5 | `antall_kolonner` teller tomme celler på slutten av overskriften | false | AD-15 definerer `{h}` som antall felt i overskriften. Excel legger det avsluttende skilletegnet på alle radene, så `antall_felt` blir likt. Story 3.2 eier sammenligningen. | avvist |
| B6 | `str(FilAvvist)` blir en tuppel når det er flere feil | low | Bekreftet: `Exception(a, b)` gir `"('a', 'b')"`. Det påvirker bare logger, og rettelsen er direkte. | patch |
| B7 | `LestFil.skilletegn` er `str` og ikke `Literal[",", ";"]` | low | Bekreftet. Kontrakten mot 3.2 og 3.3 er løsere enn den trenger å være, og rettelsen er én linje. | patch |
| B8 | Ingen test for en overskrift uten linjeskift og for data uten overskrift | low | Bekreftet. Begge er grensetilfeller som er billige å teste. | patch |
| B9 | Spiontesten fanger ikke opp at selve datalesingen bruker et annet skilletegn eller ikke bruker `csv.reader` | low | Bekreftet. `{",", ";"}` oppfylles allerede av de to søkene etter overskriften. | patch |
| B10 | Teksten leses flere ganger | false | `_finn_overskrift` stopper ved første linje som ikke er tom. Bare den siste lesingen går gjennom hele fila. | avvist |
| V1 | Det fanges ikke opp hvis `strip()` fjernes når treffene i overskriften telles | (forhåndsverifisert) | Ingen test har mellomrom rundt alle kolonnenavnene. | patch |
| E4/E7 | Hvis bare ett av skilletegnene finner en overskrift (en patologisk linje som `,"`), blir svaret tom fil og ikke `skilletegn` | low | Funnet er reelt, men krever en fil med søppel og et ulukket anførselstegn. Begge svarene avviser fila. Rettelsen legger til en gren. | avvist |
| E5 | En ekstra U+FEFF eller et tegn med null bredde i overskriften gir `mangler_kolonne` | low | Funnet er reelt, men Excel lager ikke dobbel BOM. Rettelsen legger til flere regler for strip. | avvist |
