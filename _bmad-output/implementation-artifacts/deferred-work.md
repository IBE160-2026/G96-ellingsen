- source_spec: `_bmad-output/implementation-artifacts/spec-1-2-frontend-skjelett-med-proxy-til-backend.md`
  summary: `npm test` (vitest run) i `frontend/` feiler med «Cannot read properties of undefined (reading 'config')» når arbeidsmappa har liten stasjonsbokstav (`c:\...`, typisk i cmd og VS Code-terminalen).
  evidence: Reprodusert 2026-11-18. Fra `C:/IBE160/...` gir den 10/10 grønt, fra `c:\IBE160\...` i cmd feiler den før noen test samles. Feilen ligger i Vitest/Vite og ikke i koden. Mulige tiltak: beskrive det i README (Story 1.3), eller normalisere `root` i `vitest.config.ts`.
  resolved: 2026-11-18. Story 1.3 beskriver det i README (PowerShell anbefales, med rundganger for cmd og Git Bash). Brukeren valgte bort `scripts/test.mjs`.
- source_spec: `_bmad-output/implementation-artifacts/spec-1-3-readme-repohygiene-og-kontroll-av-oppstarten.md`
  summary: Den manuelle offline-kontrollen i F12 og NFR-1 er ikke gjort. Den skal starte backend og frontend etter README med nettverket koblet fra og sjekke `/api/health` gjennom frontend.
  evidence: Kontrollen med nett er gjort 2026-11-18 og var grønn. Offline-delen krever at brukeren kobler fra nettverket selv. Resultatet føres i sesjonsloggen med dato og maskin.
  resolved: 2026-11-18. Kontrollen uten nett er gjort på utviklerens PC og var grønn (helse gjennom proxyen, forsiden, 32 + 15 tester). Ført i `.logs/mathias-ellingsen/987-2026-11-18-13-43-05-story-1-3-readme-repohygiene.md`.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-2-utf8-dekoding-av-stderr-i-generatortesten.md`
  summary: `testdata/generator.py` skriver feilmeldingene sine (for eksempel «må være minst 1») i Windows' ANSI-tegnsett når stderr sendes til en fil eller pipe, for eksempel med `2> feil.txt`.
  evidence: Gjenskapt 2026-12-02. Barneprosessen skrev byte `0xe5` for «å». Dette gjaldt også før Story 2.2. I en konsoll vises teksten riktig. Mulig tiltak er `sys.stderr.reconfigure(encoding="utf-8")` i generatoren, men ingen story har bestilt det (R1). Bestilt 2026-12-02 i Story 3.7 for både generatoren og backend (beslutningsloggen i `docs/research/research-plan.md`).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-validering-av-rader-med-fullstendig-feilliste.md`
  summary: Regexene i AD-15 godtar `antall` med vilkårlig mange sifre og året `0000` i `maaned`.
  evidence: Verifisert i reviewen av Story 3.2. `99999999999999999999` er større enn 2^63 og flyter over når det lagres som heltall i SQLite. `int()` feiler på strenger med over 4300 sifre. Regexene står ordrett i AD-15, så en retting må gå gjennom arkitekturen (`bmad-correct-course`) eller tas i 3.3/3.4 der verdiene gjøres om til tall og lagres.
  decided: 2026-12-02. Mathias: `antall` har høyst 9 sifre, og året i `maaned` er 1900 eller senere. Begge gir en vanlig radfeil med radnummer og norsk melding (beslutningsloggen i `docs/research/research-plan.md`). Reviewen av Story 3.3 viste at over 4300 sifre får `fyll_ut` til å krasje med `ValueError`. Implementeres i Story 3.4.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-syntetisk-datasett-ved-foerste-oppstart.md`
  summary: Loggmeldingene fra backend (`logging.basicConfig(stream=sys.stdout)`) skrives fortsatt i ANSI-tegnsettet (cp1252) når stdout går til en fil eller pipe på Windows, også kopiene av AD-13-meldingen og stoppmeldingene for seed.
  evidence: Funnet i reviewen av Story 3.7. Beslutningen fra 2026-12-02 gjelder bare stderr, og stoppmeldingene når stderr gjennom uvicorns traceback. Mulig tiltak er `sys.stdout.reconfigure(encoding="utf-8")` i `__main__.main`, men det må bestilles først (R1).
  decided: 2026-12-05. Mathias: backend skriver også stdout i UTF-8 med `sys.stdout.reconfigure(encoding="utf-8")` i `__main__.main` (beslutningsloggen i `docs/research/research-plan.md`). Bestilt som en del av oppryddingen etter Epic 3, med egen spec.
  resolved: 2026-12-05. `sys.stdout.reconfigure(encoding="utf-8")` står i `__main__.main`. `test_prognos_logger_gammelt_skjema_til_stdout_som_utf8` i `backend/tests/test_stderr.py` kjører uten `-X utf8` og uten `PYTHONIOENCODING`. Den var rød med byte `0xe5` før endringen (`spec-epic-3-utf8-i-stdout-i-backend.md`).
- source_spec: `_bmad-output/implementation-artifacts/spec-4-1-prognose-per-produkt-med-nullgrense-og-heltallsavrunding.md`
  summary: Unntak som statsforecast kaster inne i `lag_prognose`, blir ikke `KjoringFeil`, og skallet rapporterer dem derfor som `uventet` og ikke som `kjoring`.
  evidence: Uverifisert (maybe-false, medium hvis sant). Skallet i `db/innlasting.py` gir uansett 500, og ingenting lagres. Det er ikke vist at AutoETS eller SeasonalNaive kaster på utfylte serier med 12 måneder eller mer. Avgjøres i Story 4.3, når `lag_prognose` kobles inn: enten skal `kjoring` gjelde alle feil fra modellkallet, eller så er `uventet` riktig. Lag eventuelt en test med en spion som kaster.
  decided: 2026-12-05. Mathias (walkthrough av Story 4.1): unntak fra statsforecast-kallet gir `kjoring`, og hele stakken logges (beslutningsloggen i `docs/research/research-plan.md`). Ført som akseptansekriterium og test i Story 4.3 i `epics.md`, og bygges der.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-3-dommer-flagget-ets-taper-og-rangering-med-wape.md`
  summary: `sett_rang(produkter, metrikker)` sjekker bare produkter som har `liste_wape`. Et produkt som ikke har vært gjennom `sett_dommer`, rangeres stille som om det ikke hadde WAPE.
  evidence: Kan ikke skje i 5.3, fordi pipelinen sender `{}` og ingen produkter har metrikker. Når Story 5.4 kobler metrikkene inn, skal `{}` fjernes, og `sett_rang` bør da kreve fullt samsvar (`sjekk_samsvar`), og at `dommer`, `flagg_ets_taper` og `liste_wape` stemmer med `regn_dommer` og `LISTE_MODELL` (reviewfunn 1 i 5.3).
- source_spec: `_bmad-output/implementation-artifacts/spec-5-5-svartid-for-et-datasett-paa-karis-stoerrelse.md`
  summary: Gjenbruket av kjernekjøringen i API-testene (`backend/tests/api/conftest.py`) har ingen vakt mot en ny umerket test som patcher noe under `pipeline.kjoer` (`pipeline.lag_prognose`, `StatsForecast.forecast`, `StatsForecast.cross_validation`), og `test_de_avhengige_testene_har_markoeren` sjekker bare en håndført liste.
  evidence: Ingen nåværende umerket test patcher under `pipeline.kjoer` (grep av `monkeypatch.setattr` i `tests/api/`), så ingenting feiler i dag. En ny feilinjeksjonstest uten `ekte_kjoering` vil enten få et husket resultat og ikke nå feilen (avhengig av rekkefølgen), eller, hvis den er først med de byttene, legge et endret resultat i `_HUSKET` for senere tester. Mulig vakt: `husket` sammenligner funksjonene `kjoer` bruker med originalene fra import, og kjører ekte uten å huske når de avviker. Utvider valg 1B, så Mathias avgjør.
  decided: 2026-12-08. Mathias: ingen vakt i koden. I stedet en regel i `AGENTS.md`: nye tester med spioner eller feilinjeksjon skal ha markøren `ekte_kjoering` og føres i `AVHENGIGE` i `test_gjenbruk.py`.

- source_spec: `_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md`
  summary: UX-DR5 på komponentnivå. shadcn `select` legges til og får kanten sjekket i 6.2 (datasettvelgeren), og `input` i 6.4 (søk).
  evidence: 6.1 trenger ingen av komponentene og setter bare tokenet `--input`, som er kanten shadcn bruker (`border-input`).
  decided: 2026-12-08. Mathias (R1): komponentene legges bare til i storyen som bruker dem.

- source_spec: `_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md`
  summary: `invalidateQueries({ queryKey: ['datasett'] })` treffer etter prefiks også `['datasett', id]`, så regelen «godkjent opplasting invaliderer bare `['datasett']`» krever `exact: true` i 6.2.
  evidence: TanStack Query matcher nøkler etter prefiks som standard. Nøkkelformen er bestilt i AD-12, og 6.1 invaliderer ingenting.
  resolved: 2026-12-08. `invaliderDatasettListe` i `sporringer.ts` invaliderer `['datasett']` med `exact: true`. Testen i `tests/sporringer.test.ts` var rød med `exact: true` fjernet (`spec-6-2-topplinje-opplasting-og-valideringsrapport.md`).

- source_spec: `_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md`
  summary: `retry` i TanStack Query står på standardverdien 3. Da vises *Ingen kontakt* først etter omtrent 7 s, og 404 og `rapport` prøves på nytt, selv om `UtfallFeil` er deterministisk. 6.3 og 6.5 avgjør `retry`.
  evidence: `sporringer.ts` setter ikke `retry`. Intent i 6.1: «Hvordan `feil` vises, avgjøres i 6.3 og 6.5». Ingen komponent bruker hookene ennå.
  decided: 2026-12-08. Mathias: 404 og andre 4xx prøves ikke på nytt. Nettverksfeil og 5xx prøves én gang til, og tidsavbrudd prøves ikke på nytt (beslutningsloggen i `docs/research/research-plan.md`). Bygges i Story 6.2.
  resolved: 2026-12-08. `skalProeveIgjen` i `sporringer.ts` er `retry` i alle fire `*Sporring`. `tests/sporringer.test.ts` teller kallene for 404, 422, tidsavbrudd (ett) og 503, nettverksfeil og 500 (to). Opplastingen har `retry: 0` (`spec-6-2-topplinje-opplasting-og-valideringsrapport.md`).

- source_spec: `_bmad-output/implementation-artifacts/spec-6-1-api-klient-kontrakt-og-dashbordskall-med-designtokens.md`
  summary: `sporringer.ts` (`pakkUt`/`UtfallFeil` og formen på `noekler`) har ingen test. Den første storyen som bruker hookene, skal pinne at et utfall som ikke er `ok`, kommer fram som `error.utfall`.
  evidence: Ingen test importerer `sporringer.ts` (grep). Om `pakkUt` kastet `new Error(...)`, ville alt fortsatt vært grønt.
  resolved: 2026-12-08. `tests/sporringer.test.ts` sjekker formen på `noekler`, at `error` er en `UtfallFeil` med riktig `utfall`, og antall kall (`spec-6-2-topplinje-opplasting-og-valideringsrapport.md`).

- source_spec: `_bmad-output/implementation-artifacts/spec-6-2-topplinje-opplasting-og-valideringsrapport.md`
  summary: I 6.2 vises ikke GET-feil. Feiler detaljen (404, *Ingen kontakt* etter nytt forsøk, tidsavbrudd), står `Skeleton` med `aria-busy="true"` uten slutt. Feiler lista, er velgeren tom. Feiler lista etter en 201, finnes ikke den nye id-en blant valgene. 6.3 må lese `detalj.isError`/`liste.error`.
  evidence: `components/dashbord.tsx` sender `detalj.data?.rapport ?? null` til `Valideringsrapport`, der `null` betyr «laster». Ingen kode leser `error`. Intent i 6.2 legger visningen av *Ingen kontakt* og feil i 6.3 (reviewfunn 9).
  resolved: 2026-12-08. `dashbord.tsx` viser *Ingen kontakt* når lista eller detaljen for valgt datasett feiler etter nye forsøk, ved bytte (velgeren går tilbake) og når oppfølgingen etter 201 feiler (forrige valg står). «Lukk» henter på nytt når ingen godkjent rapport finnes. Dekket i `e2e/feil.spec.ts` (`spec-6-3-rapport-ved-feilet-kjoering-opptatt-tjeneste-tidsavbrudd-og-ingen-kontakt.md`).

- source_spec: `_bmad-output/implementation-artifacts/spec-6-2-topplinje-opplasting-og-valideringsrapport.md`
  summary: Når opplastingen ender med 409, 500 eller *Ingen kontakt* og det ikke finnes noen `<h2>` (detaljen laster eller har feilet), står fokus på den skjulte lasteboksen. `fokus` står da på `"rapport"` til neste `<h2>` dukker opp. 6.3 gir disse utfallene en rød rapport med `<h2>`, og bør sjekke at ventende fokus ikke blir hengende.
  evidence: `useLayoutEffect` i `components/dashbord.tsx` nullstiller `fokus` bare når `maal` finnes (reviewfunn 10, low).
  resolved: 2026-12-08. 409, 500, tidsavbrudd og *Ingen kontakt* gir nå en rød rapport med `<h2>`, og `useLayoutEffect` setter `fokus` til `null` hver gang den kjører med et mål, også når målet mangler. Testen for hengende fokus i `e2e/feil.spec.ts` er grønn, men mutasjonen (nullstillingen fjernet) gir ikke rødt, fordi ingen kjent vei lenger setter fokus uten et mål (`spec-6-3-...`, Implementation Notes).

- source_spec: `_bmad-output/implementation-artifacts/spec-6-3-rapport-ved-feilet-kjoering-opptatt-tjeneste-tidsavbrudd-og-ingen-kontakt.md`
  summary: Fokus-nullstillingen i `useLayoutEffect` (`dashbord.tsx`) er bygget, men ingen test beviser den. Testen for hengende fokus er grønn også uten nullstillingen (M5 ga 0 røde), og Mathias avgjør om det holder.
  evidence: Alle veier som setter fokus i 6.3, har et mål i samme render. Etter R2 er testen derfor ikke bevis for nullstillingen.
  resolved: 2026-12-08. Mathias har besluttet å fjerne nullstillingen, fordi den ikke kan bevises med en test. Fokus-effekten setter nå `fokus` til `null` bare når målet finnes. Testen for hengende fokus beholdes (beslutningsloggen).

- source_spec: `_bmad-output/implementation-artifacts/spec-6-3-rapport-ved-feilet-kjoering-opptatt-tjeneste-tidsavbrudd-og-ingen-kontakt.md`
  summary: Hvis nettleseren melder at den er frakoblet, kan TanStack Query (`networkMode: "online"`) sette GET-spørringene og opplastingen på pause uten feil. Da står lasteboksen uten slutt, og *Ingen kontakt* vises aldri (medium, ikke verifisert).
  evidence: Funnet fantes før 6.3. Saken avgjøres ved å teste med `context.setOffline(true)` mot `localhost`, eller ved å sette `networkMode: "always"` når backend alltid er lokal.
  resolved: 2026-12-08. Funnet er bekreftet: uten innstillingen blir testen «dashbordet laster når nettleseren melder at den er frakoblet» rød. Nå har alle `*Sporring` i `sporringer.ts` `networkMode: "always"` (beslutningsloggen). Opplastingen (`useMutation` i `dashbord.tsx`) bruker fortsatt standarden `"online"`.
- source_spec: `_bmad-output/implementation-artifacts/spec-6-4-produktliste-med-de-svakeste-oeverst-og-soek.md`
  summary: Feil ved henting av produktdetaljen (`useProdukt`) vises ikke, og «Lukk» henter den ikke på nytt. Må på plass når detaljen vises i Story 6.5/6.6.
  evidence: `dashbord.tsx` monterer `useProdukt(valgtId, hentProdukt)` uten å bruke `isError`/`refetch`, og `prefetchQuery` svelger feil.
  resolved: 2026-12-09. Grafpanelet i Story 6.5 viser «Kunne ikke hente data for {produkt_id}» med «Prøv igjen», som henter detaljen på nytt. Testen «feil i produktdetaljen …» i `e2e/graf.spec.ts` dekker det.
