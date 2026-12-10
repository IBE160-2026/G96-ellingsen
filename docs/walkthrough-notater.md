# Notater fra walkthrough

## Story 3.3: Utfylling, historikknivå og godkjent rapport

- Pipelinen (`kjoer`) går i fire steg: valider, fyll ut hull, sett nivå, sett rang.
  Resultatet er enten avvist eller godkjent, aldri en blanding.
- Måneder regnes som heltall (år × 12 + måned), så antall måneder er bare en subtraksjon.
- Hull fylles med 0 fram til felles siste måned for hele fila, og Kari får en advarsel.
- Historikklengden telles med begge endepunktene: siste − første + 1.
  Fra 2025-11 til 2026-10 er 12 måneder.

### Spørsmål jeg stilte

**Hvorfor er det viktig at pipelinen er deterministisk?**
AD-1 krever at samme input gir identisk resultat. Pipelinen bruker ingen klokke,
tilfeldighet eller uordnede mengder, og alt sorteres. Derfor kan testene
sammenligne to kjøringer med ==. Det gjør også at testene i 5.5 trygt kunne
gjenbruke kjøringer per filinnhold og halvere testtiden.
Merk: F13 handler om at semikolon og komma gir samme resultat, ikke om
determinisme. Testen for F13 forutsetter likevel AD-1. Jeg sjekket F13 i
PRD-en selv og fant at både Claude og assistenten hadde koblet F13 til feil krav.

**Hvorfor nekter sett_rang produkter som har WAPE?**
I 3.3 fantes det ingen WAPE, så rangen var bare «flaggede først, deretter
produkt_id». Vaktposten stoppet med en feilmelding hvis noen brukte den
uferdige rangeringen med WAPE-verdier, slik at utvidelsen i Epic 5 måtte
gjøres bevisst. Story 5.3 bygde senere ut funksjonen til å bruke WAPE.

**Hva ville skjedd hvis vi ikke fylte ut til felles siste måned?**
Et produkt som mangler de siste månedene, ville sett ut som om historikken
sluttet tidligere. Prognosen ville startet fra feil måned, for eksempel som
om juni var nå for et produkt uten salg siden juni. Kari ville ikke fått
noen advarsel om de manglende månedene.

### Risikoer
- Siste måned i hele fila styrer utfyllingen for alle produkter. En skrivefeil
  som 2062-10 på én rad ville fylt alle produktene med nuller fram dit.
  Valideringen avviser år før 1900, men ikke år langt fram i tid. Kjent begrensning:
  kan ikke løses med dagens dato, fordi pipelinen ikke skal bruke klokka (AD-1).
- Grensene 12/18/24/30 velger modell uten feilmelding om de er feil.
  Grensetesten med 11 og 12 måneder beskytter mot dette.
- Hull blir 0, ikke «mangler» (F14). Trekker prognosen ned hvis produktet
  egentlig ble solgt. Kari får advarsel, men må lese den selv.
- Antall med over 4300 sifre krasjet pipelinen. Løst i 3.4 med grensen på 9 sifre.
- R2-eksempel: ingen test viste at «ETS taper» alene gir flagg. Reviewen fjernet
  koden uten at noen test ble rød. Rettet med en ny test som ble sett rød.

### Egen kontroll
- Kjørte pipelinen på en liten testfil der Kjøttboller hadde salg i 2025-01
  og 2025-03, og Brød i 2025-01 og 2025-05. Felles siste måned ble 2025-05.
- Resultat: Brød fikk 3 måneder fylt inn (2025-02, 2025-03, 2025-04), og
  Kjøttboller fikk 3 måneder (2025-02, 2025-04, 2025-05). Advarslene var
  sortert på produkt_id, og æ, ø og å ble vist riktig.
- Walkthrough-en forventet «2 måneder» for Kjøttboller, men listet tre.
  Koden var riktig og KI-ens forklaring feil. Nok et eksempel på at også
  forklaringene fra KI må kontrolleres mot faktisk kjøring.

 ## Story 5.1: Rullerende backtest i kjernen

- Backtesten later som det er tidligere i tid, spår én måned fram, og
  sammenligner med faktisk salg. Det gjøres 6 ganger, fra opprinnelse 2026-04
  (spår mai) til 2026-09 (spår oktober). Derfor maaned = opprinnelse + 1.
- Modellen får bare se salg fram til opprinnelsen. Lekkasjetesten endrer en
  senere måned og sjekker at tidligere prognoser ikke endres. Testen ble sett
  rød når modellen fikk se neste måneds salg.
- Avrunding, nullgrense og P10 ≤ P50 ≤ P90 ligger i én felles funksjon for
  prognose og backtest, så de kan ikke runde ulikt.
- Avvik og «i spenn» regnes fra heltallene Kari ser. Eksempel: rå P50 11,6
  blir 12, faktisk 10, avvik 2 (ikke 1,6).
- Hvilke produkter som backtestes styres av backtest_nivaa fra 3.3:
  18–29 måneder gir bare sesongnaiv, 30+ gir begge.

### Spørsmål jeg stilte

**Hvorfor horisont 1 og ikke 6, når prognosen er 6 måneder fram?**
Hver opprinnelse gir ett uavhengig testpunkt mot kjent salg. Med h=6 ville de
6 punktene bygget på samme opprinnelse, og det ville trengt 6 måneder mer
historikk. Forenkling: backtesten måler treff én måned fram, mens Kari ser
prognoser 6 måneder fram. F7 og F8 sier derfor noe om kort sikt, ikke om
måned 6. Tas med i kritisk vurdering i rapporten.

**Hva skjer med et produkt med 20 måneder? Hvorfor får det bare sesongnaiv-backtest?**
Sesongnaiv trenger 12 + 6 = 18 måneder, ETS trenger 24 + 6 = 30. Med 20
måneder kan ETS bare trenes på 14 måneder ved første opprinnelse. Uten
ETS-backtest er produktet ikke med i sammenligningen ETS mot baseline.
Med akkurat 18 måneder har første opprinnelse bare 12 punkter, og da blir
P10 = P50 = P90 for sesongnaiv. Spennet er null, akseptert i speccen.

**Hvorfor er ett kall per modell bedre enn ett per produkt?**
Færre kall, samme mønster som prognosen, og lett å teste med spion. Ulempe:
én ugyldig serie stopper hele kjøringen, men det er bevisst (avvist eller
godkjent, aldri en blanding). Claude fant ingen skrevet begrunnelse og ingen
måling i 5.1, så dette er en tolkning. Story 5.5 målte senere 33 s for 200
produkter, som indirekte støtter valget.

### Risikoer
- Prognose og backtest deler avrundingsfunksjonen. En feil der rammer begge.
  Testene for prognosen fra 4.1 er vakten.
- Lekkasje av fremtidige data gir pene tall uten å krasje. Bare lekkasjetesten
  fanger det.
- Utfylte hull teller som «solgte 0» i backtesten og kan gi høyere WAPE enn
  rettferdig. Demodataene har ingen hull, så F7 og F8 er ikke påvirket, men
  med ekte data kan det skje. Kjent begrensning som følger av F14.
- «I spenn» regnes på heltallene. Rå P90 9,6 blir 10, så faktisk 10 regnes som
  innenfor selv om det rå intervallet ikke dekket det. Gjør dekningen litt mer
  optimistisk, men bevisst for at Kari skal kunne regne etter.

### Egen kontroll
- Så backtesten for P-101 i dashbordet under «Vis detaljer per opprinnelse»:
  6 måneder fra 2026-05 til 2026-10 for begge modellene.
- Walkthrough-en foreslo en test med rå P50 11,6 og P90 9,6 i samme rad.
  Det bryter P10 ≤ P50 ≤ P90 og ville gitt KjoringFeil. To separate
  testtilfeller var blandet sammen. Tredje feil i KI-forklaringene i dag.

## Story 5.2: WAPE, intervalldekning og totaler

- WAPE = summen av avvikene ÷ summen av faktisk salg. Lavere er bedre.
- Dekning = hvor ofte faktisk salg havnet innenfor P10–P90. Spennet er 80 %,
  så dekningen bør ligge rundt 80 %. F8 krever 65–95 %.
- Mengden S: produkter med backtest for begge modellene og salg over 0.
  Totalene regnes bare over S, så ETS og baseline sammenlignes på de samme produktene.
- Totalen er Σ avvik ÷ Σ faktisk, ikke snittet av WAPE per produkt.
  Eksempel fra fasiten: A (faktisk 200) og B (faktisk 10) gir total ETS-WAPE
  21/210 = 10 %, mens snittet per produkt ville vært 48 %. Snittet lar små
  produkter dominere.
- Metrikkene leser avvik og «i spenn» slik backtesten lagret dem, og regner
  dem ikke om.

### Spørsmål jeg stilte

**Hvorfor er WAPE None og ikke 0 når salget er 0?**
Med salg 0 deler man på null, så tallet er udefinert. 0 % ville betydd
«perfekt treff», selv om prognosen kanskje bommet helt. None tvinger all
kode som bruker tallet til å håndtere at det mangler, og vises som «–» i
dashbordet. Det er ikke en feil, så kjøringen fortsetter.

**Hva betyr n og m, og hvorfor leses n fra dommeren?**
m er antall produkter i S. n er hvor mange av dem der ETS slår baseline.
n leses fra dommeren slik at regelen for «ETS slår» bare finnes ett sted
(AD-4). Vakten fra 5.3 stopper kjøringen hvis dommeren ikke stemmer med
metrikkene, så n kan ikke bli stille feil.

**Hvorfor er det greit at C (begge modellene, men 0 i salg) er utenfor S?**
C har ingen WAPE og kan ikke sammenlignes. Med faktisk 0 ville C bare lagt
avvik til telleren uten å bidra til nevneren, og gjort totalen urettferdig
høy. Konsekvens: dashbordet viser «14 av 20», ikke av alle 24 produkter.

### Risikoer
- Betingelsen for S styrer m, n og totalene. En feil gir feil tall uten
  feilmelding. Fasittesten med fem håndregnede produkter er vakten.
- Små produkter teller lite i totalen. Riktig for WAPE, men må kunne forklares.
- Reviewfunn: implementeringen påsto at en test var sett rød, men testen
  kunne ikke bli rød. Reviewen fant det, og det førte til regelen om at
  reviewen alltid kjører minst én mutasjon på nytt (Epic 5-retroen).
- Metrikkene regnes én gang ved opplasting og lagres (AD-3/AD-4). API-et
  leser bare lagrede tall, så det finnes ingen ny utregning som kan gi
  avvikende tall. Avrunding til én desimal skjer først i frontend.

### Egen kontroll
- Byttet None med 0.0 på linje 39 i metrikker.py. To tester ble røde:
  test_ingen_salg_gir_wape_none_og_er_utenfor_s (kravet mitt, «0.0 is None»)
  og test_haandregnede_metrikker_per_produkt_og_modell (fasiten).
  Satte koden tilbake med git checkout, og testene ble grønne igjen.
- Walkthrough-en kalte en av kontrollene «Total mot snitt», men den testet
  egentlig medlemskap i S.