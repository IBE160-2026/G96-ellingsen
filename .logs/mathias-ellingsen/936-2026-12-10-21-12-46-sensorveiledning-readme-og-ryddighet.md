# Sensorveiledning: README og ryddighet

## 2026-12-10 kl. 21:12 — Mathias Ellingsen

### Oppgave
Gå gjennom repoet mot de sju kriteriene i `Sensorveiledning-del-1.pdf` og rette det som gir mest igjen: README, ryddighet i rotmappa, død kode, lint og andre ting som kan trekke ned.

### Plan
- README først (skjermbilde, les-dette-først, omfang v1, mappestruktur, arbeidsmåte uten PR), så rotmappa, så ruff, så ubrukte avhengigheter, til slutt alle testsuitene i PowerShell.
- Beslutninger fra Mathias: Bård skal ikke nevnes i README. `spikes/` blir og forklares. `PRODUCT_BRIEF.md`, `tilbakemelding-product-brief.md` og `.docs/` beholdes i roten fordi de kommer fra faglærerens oppsett. Ingen ESLint i frontend. `docs/walkthrough-notater.md` lenkes fra README. Grenen `revider-product-brief` beholdes og nevnes. Én commit per tema.

### Resultat
- README: ny tittel PROGNOS, skjermbilde i `docs/bilder/dashbord.png` (tatt med Playwright mot en midlertidig database), tabellen «Les dette først», avsnitt om v1 og utelatt (lenke til PRD), mappestruktur med én linje per mappe, arbeidsmåte uten branches og PR-er, kodekontroll og testresultater. Epic 6-retroen ble lagt til i retrolista. Koden: `ae5a6cf`, `b7154ca`.
- Rotmappa: ingen filer flyttet, etter beslutningen over. Forklart i README.
- Ruff 0.17.7 med standardreglene ga 22 funn: 15 rettet med autofiks (importrekkefølge, unødvendig `encode`), 7 for hånd (`FLY002`, `ISC004`, `PLW1510`, `ASYNC221` i `test_svartid.py` via `asyncio.to_thread`). `ruff` ligger nå i dev-gruppa i `backend/pyproject.toml`. Koden: `731b3df`.
- Feil underveis: jeg påstod at npm-pakka `cn` var ubrukt, og fjernet den. Det var feil, siden `frontend/lib/utils.ts` importerer `cn/config`. Greppet mitt lette bare etter `from "cn"`. Endringen ble rullet tilbake før commit, og `npm ci` gjenopprettet `node_modules`.
- Død kode: ingen utkommentert kode, ingen TODO/FIXME og ingen løse testfiler. `vulture` ga 13 treff i `src/`, de fleste falske (FastAPI-ruter og Pydantic-felt).
- Testsuitene, kjørt i PowerShell uten `PYTHONIOENCODING`: pytest 477 bestått og 1 hoppet over (svartidstesten uten `--treg`), 175 s. `ruff check` uten funn. Vitest 212 bestått i 9 filer. Playwright 122 bestått, 2,6 min. Working tree var rent etterpå.

### Oppfølging samme dag
- README: rader for sesjonsloggene og UX-mappa i «Les dette først», sesjonsloggene som første punkt under «Dokumentasjon», og målgruppen i første avsnitt etter briefen.
- `vulture`-treffene er sjekket for hånd: `_utc` er en `field_serializer`, og feltene i `domene/typer.py` settes i pipelinen og leses av API-et, frontend eller F6-testene. Ingen død kode.
- `test.skip` i `tilgjengelighet.spec.ts:592` er betinget (ingen IPv4-adresse utenom loopback) og har begrunnelse.
- Ingen engelsk brukertekst i frontend: teksten står i `lib/tekster.ts` på norsk.
- Innførsel i `docs/ki-logg.md`. Ingen kode ble endret, så testene ble ikke kjørt på nytt.

### Åpne punkter
- Ingen. De tre punktene fra første økt er løst og lukket i `issues.md`.
