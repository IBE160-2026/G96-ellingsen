# Sprint Change Proposal – 2026-12-05 (AD-5)

**Utløser:** tiltak 1 og 2 i [retroen for Epic 4](../implementation-artifacts/epic-4-retro-2026-12-05.md). To presiseringer av AD-5 er bestemt av Mathias i walkthrough-en av Story 4.1 og ført i beslutningsloggen, men de står ikke i ARCHITECTURE-SPINE.md.
**Modus:** batch. Mathias ga endringene i bestillingen, og beslutningene var tatt på forhånd.
**Omfang:** lite (Minor). Bare dokumentene endres, og koden er allerede i samsvar.

## 1. Problemet

Etter rekkefølgen i AGENTS.md gjelder beslutningsloggen foran arkitekturspinen. AD-5 beskriver likevel bare formelen og sjekken hos kalleren. Det gjør spinen ufullstendig for Epic 5, der backtesten skal bruke den samme funksjonen.

| Presisering | Beslutningslogg | Bygget i |
|-------------|-----------------|----------|
| `rund_ikke_negativ` kaster selv `KjoringFeil` ved NaN eller inf, i stedet for å gi INT64_MIN. Formelen for endelige verdier er uendret, og sjekken i `modeller.etterbehandle` står fortsatt først | `research-plan.md:70` | Story 4.1, `domene/avrunding.py:17-18` |
| Et unntak fra statsforecast-kallet gir `500 {rapport}` med `feilet` og koden `kjoring`, ikke `uventet`. Stakken logges, og ingenting lagres | `research-plan.md:71` | Story 4.3, `domene/modeller.py:120-123`, `db/innlasting.py:208-210` |

## 2. Konsekvenser

- **Epics:** sammendraget av AD-5 øverst i `epics.md` speiler spinen og oppdateres på samme måte. Story 4.3 fikk det nye akseptkriteriet da beslutningen ble tatt. Story 5.1 sier allerede at backtesten skal sjekke endelighet før `rund_ikke_negativ`, og det står fortsatt.
- **PRD:** ingen endring.
- **Arkitektur:** AD-5 (se under). AD-1 og AD-9 er ikke endret. AD-1 sier allerede at NaN og inf er kjøringsfeil, og AD-9 har koden `kjoring` under 500.
- **UX:** ingen endring. Kari ser den faste meldingen for `kjoring`.
- **Kode:** ingen endring.

## 3. Anbefaling

Direkte justering av dokumentene. Ingenting rulles tilbake, og omfanget av MVP er det samme.

## 4. Endringene

### ARCHITECTURE-SPINE.md

- **Innledning:** henvisning til dette forslaget.
- **AD-5, reglene:** to nye punkter etter formelen:
  - `rund_ikke_negativ` sjekker selv at verdiene er endelige. NaN eller inf gir `KjoringFeil`. Formelen og sjekken hos kalleren er uendret.
  - Et unntak fra statsforecast-kallet er en kjøringsfeil med koden `kjoring`, ikke `uventet` (AD-9). Stakken logges, og ingenting lagres (AD-2).
- **AD-5, henvisningen til beslutningsloggen:** nevner nå de to presiseringene fra 2026-12-05.

### epics.md

- **AD-5 i sammendraget:** de samme to presiseringene, med henvisning til beslutningsloggen.

## 5. Tiltak 2 i retroen: forhåndssjekk av backtesten

Tiltaket ba om en forhåndssjekk av backtesten på syntetiske data før speccene for Epic 5 skrives. Den sjekken er allerede gjort. Spiken ble kjørt på nytt mot `testdata/syntetisk.csv` etter Story 2.1, med det samme oppsettet som Epic 5 skal bygge (`cross_validation(h=1, n_windows=6, step_size=1, level=[80])`, nullgrense og avrunding etter AD-5, totaler over de 20 produktene med backtest for begge modellene). Se [teknisk.md](../../docs/research/teknisk.md), *Spike på nytt mot det syntetiske datasettet (2026-11-18)*:

| | ETS | Sesongnaiv |
|---|---|---|
| Total WAPE | 0,106 | 0,140 |
| Total P10–P90-dekning | 80,8 % (97/120) | 85,0 % (102/120) |

F7 og F8 holder dermed på dataene, før noen spec er skrevet. Avsnittet *Kan sjekkene slå ut? (R2)* i samme dokument viser at sjekkene kan feile. Tiltaket lukkes uten nytt arbeid.

## 6. Overlevering

- **Omfang:** lite. Endringene er gjort direkte i denne økten.
- **Suksesskriterium:** AD-5 i spinen og sammendraget i `epics.md` sier det samme som beslutningsloggen og koden. Tiltakene `epic-4-retro-item-11` og `epic-4-retro-item-12` er `done`, punktene i `issues.md` er lukket, og `epic-4` er `done`.
- **Neste:** speccene for Epic 5 (Story 5.1) bygger backtesten mot den oppdaterte AD-5.
