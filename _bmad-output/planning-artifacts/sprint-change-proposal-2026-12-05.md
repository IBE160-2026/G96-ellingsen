# Sprint Change Proposal – 2026-12-05

**Utløser:** tiltak 1 i [retroen for Epic 3](../implementation-artifacts/epic-3-retro-2026-12-05.md). Tre avvik fra arkitekturen er bestemt av Mathias og ført i beslutningsloggen, men de står ikke i ARCHITECTURE-SPINE.md og EXPERIENCE.md.
**Modus:** batch. Mathias ga endringene i bestillingen, og beslutningene var tatt på forhånd.
**Omfang:** lite (Minor). Bare dokumentene endres, og koden er allerede i samsvar.

## 1. Problemet

Etter rekkefølgen i AGENTS.md gjelder beslutningsloggen foran arkitekturspinen. Spinen og EXPERIENCE.md beskriver likevel fortsatt den gamle kontrakten. Det gjør dem misvisende for Epic 6, som skal bygge frontend-klienten (`klient.ts`, zod-skjemaene) mot AD-9.

| Avvik | Beslutningslogg | Bygget i |
|-------|-----------------|----------|
| 400 `{rapport}` med `ugyldig_forespoersel` | `research-plan.md:64` (2026-12-02) | Story 3.4, `api/feil.py:79` |
| 413 `{rapport}` med `avvist` og `fil_for_stor`, bygget av skallet. Proxygrensen er 11 MB | `research-plan.md:66` (2026-12-03) | Story 3.5, `api/datasett.py:43-47`, `next.config.ts:21` |
| 409-teksten «En opplasting pågår fortsatt. …» | `research-plan.md:67` (2026-12-03) | Story 3.5, `db/innlasting.py:37` |

## 2. Konsekvenser

- **Epics:** sammendraget av AD-8 og AD-9 øverst i `epics.md` speiler spinen og oppdateres på samme måte. Story 6.2 og 6.3 ble oppdatert da beslutningene ble tatt (meldingen om filstørrelse og 409-teksten). Akseptkriteriene i 3.4 og 3.5, som er `done`, endres ikke.
- **PRD:** ingen endring.
- **Arkitektur:** AD-8, AD-9 og AD-11 (se under).
- **UX:** EXPERIENCE.md, *Faste tekster* og *State Patterns*.
- **Kode:** ingen endring.

## 3. Anbefaling

Direkte justering av dokumentene. Ingenting rulles tilbake, og omfanget av MVP er det samme.

## 4. Endringene

### ARCHITECTURE-SPINE.md

- **Frontmatter og innledning:** `updated` er satt til 2026-12-05, og innledningen har fått en henvisning til dette forslaget.
- **AD-8:** ny regel om at skallet bygger `avvist` for `fil_for_stor` før låsen og pipelinen, med `rader = []` og tellerne 0. «Skallet bygger bare `feilet`» er endret til «Ellers bygger skallet bare `feilet`».
- **AD-9, tabellen:** raden for `POST /api/datasets` har fått 413 (`avvist`, `fil_for_stor`) og 400 (`feilet`, `ugyldig_forespoersel`). 409 og 500 er presisert med status og koder.
- **AD-9, reglene:** `RequestValidationError` gir 400, og uventede unntak gir 500. Det står henvisning til beslutningsloggen.
- **AD-11:** `proxyClientMaxBodySize: 11 * 1024 * 1024` er lagt til i `experimental`. «Filer over 10 MB (proxygrensen) støttes ikke» er erstattet med regelen fra beslutningsloggen: backend gir 413, proxyen slipper gjennom opptil 11 MB, og frontend sjekker størrelsen før opplasting (Story 6.2). Beslutningsraden for 413 gjelder også AD-11, så den er tatt med her.

### EXPERIENCE.md

- **Frontmatter:** `updated` er satt til 2026-12-05.
- ***Faste tekster*:** «En annen opplasting pågår allerede. Vent til den er ferdig, og prøv igjen.» er erstattet med «En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.».
- ***State Patterns*, *Opplasting pågår allerede*:** beskrivelsen sier nå at tilstanden også oppstår når en kjøring som ble stoppet etter tidsavbrudd, ikke er ferdig ennå. Det er begrunnelsen for den nye teksten.

### epics.md

- **AD-8 i sammendraget:** samme unntak for `fil_for_stor` som i spinen.
- **AD-9 i sammendraget:** `(201/422/500/409)` er endret til `(201/422/413/400/409/500, …)`, med henvisning til beslutningsloggen.

### Ikke endret

- **Teksten for klientens tidsavbrudd i EXPERIENCE.md** («Kjøringen tok mer enn to minutter og ble stoppet.»). Den gjelder når klienten gir opp etter 120 s, og det er ikke det samme som serverfristen. Epic 6.3 skiller mellom de to tilfellene.

## 5. Overlevering

- **Omfang:** lite. Endringene er gjort direkte i denne økten.
- **Suksesskriterium:** spinen og EXPERIENCE.md sier det samme som beslutningsloggen og koden om 400, 413 og 409. Punktene i `issues.md` og tiltak `epic-3-retro-item-8` er lukket.
- **Neste:** Epic 6 bygger `klient.ts` og zod-skjemaene mot den oppdaterte AD-9.
