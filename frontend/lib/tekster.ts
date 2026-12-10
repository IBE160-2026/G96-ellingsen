// Faste brukertekster, ordrett fra EXPERIENCE.md («Faste tekster» og «Øvrige
// faste tekster»). Malene er funksjoner. Tall formateres med `format.ts`.
// Tekstene backend eier (avvisningsmalene, advarselslinjen om nullutfylling og
// 409-teksten) står ikke her: de vises uendret fra rapporten.
import type { Dommer, Historikknivaa } from "./api/skjema";
import { formaterAntall } from "./format";

// --- Landemerker og skjulte tekster -------------------------------------------

export const ORDMERKE = "PROGNOS";
export const DATASETT_ETIKETT = "Datasett";
export const LAST_OPP_CSV = "Last opp CSV";
/** `aria-label` på feillisten når den scroller. */
export const FEIL_I_FILA = "Feil i filen";
export const DASHBORD_OVERSKRIFT = "PROGNOS – dashbord";
/** Skjult tekst bak «–» for udefinert WAPE. */
export const UDEFINERT = "udefinert";
/** Skjult tekst bak «–» når produktet ikke har backtest. */
export const INGEN_BACKTEST = "ingen backtest";

// --- Faste tekster (PRD §11.2) -------------------------------------------------

export const SCENARIO_MERKNAD =
  "Totalene er summer av månedlige verdier. Det reelle spennet mellom Pessimistisk og Optimistisk er smalere enn det som vises.";
export const INGEN_PROGNOSE = "Ingen prognose: under 12 måneders historikk";
export const ETS_IKKE_BACKTESTET = "ETS er ikke backtestet (under 30 måneders historikk)";
export const INGEN_BACKTEST_TABELL = "Ingen backtest (under 18 måneders historikk)";
export const KJORING_PAAGAAR = "Kjører validering og prognose – dette kan ta opptil ett minutt";

/** «✓ {n} produkter godkjent · {k} flagget (kort historikk)». */
export function oppsummering(n: number, k: number): string {
  const godkjent = `✓ ${formaterAntall(n)} ${n === 1 ? "produkt" : "produkter"} godkjent`;
  return k === 0 ? godkjent : `${godkjent} · ${formaterAntall(k)} flagget (kort historikk)`;
}

/** «Fordeling: ingen {a} · sesongnaiv {b} · ets {c}». */
export function fordeling(ingen: number, sesongnaiv: number, ets: number): string {
  return `Fordeling: ingen ${formaterAntall(ingen)} · sesongnaiv ${formaterAntall(sesongnaiv)} · ets ${formaterAntall(ets)}`;
}

// --- Panelhoder ----------------------------------------------------------------

export const PANEL_PRODUKTER = "Produkter";
export const PANEL_SCENARIOER = "Scenarioer";
export const PANEL_BACKTEST = "Backtest (siste 6 måneder)";

export function prognoseOverskrift(produkt_id: string): string {
  return `Prognose – ${produkt_id}`;
}

/** Underteksten under prognosehodet. Nivå *ingen* har ingen undertekst. */
export const PROGNOSE_UNDERTEKST: Record<Historikknivaa, string | null> = {
  ets: "ETS · 6 måneder fram",
  sesongnaiv: "Sesongnaiv baseline · 6 måneder fram",
  ingen: null,
};

// --- Dommerlinjen --------------------------------------------------------------

const DOMMER_TEKST: Record<Dommer, string> = {
  ets_slaar: "ETS slår baseline",
  ets_taper: "ETS taper mot baseline",
  lik: "ETS og baseline har lik WAPE",
  kan_ikke_sammenlignes: "Kan ikke sammenlignes (WAPE er udefinert når faktisk salg er 0)",
};

export function dommerTekst(dommer: Dommer): string {
  return DOMMER_TEKST[dommer];
}

// --- WAPE-oversikten -----------------------------------------------------------

/** `x` og `y` kommer ferdig formatert fra `formaterWape`, med prosenttegn. */
export function wapeOversikt(x: string, y: string, n: number, m: number): string {
  if (m === 0) return "Total WAPE: ingen produkter har backtest for begge modellene";
  return `Total WAPE: Sesongnaiv baseline ${x} · ETS ${y} · ETS slår baseline for ${formaterAntall(n)} av ${formaterAntall(m)} produkter`;
}

// --- Øvrige faste tekster ------------------------------------------------------

export const AVVIST_OVERSKRIFT = "Filen ble avvist. Ingenting er lagret.";
export function antallFeil(n: number): string {
  return `${formaterAntall(n)} feil`;
}
/**
 * Frontend sjekker filstørrelsen før opplasting og sender da ingen forespørsel.
 * Meldingen er en ordrett kopi av backendens `FIL_FOR_STOR_MELDING`
 * (beslutningsloggen 2026-12-03), som ellers kommer i rapporten ved 413.
 */
export const FIL_FOR_STOR =
  "Filen er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen.";
export const KJORING_FEILET_OVERSKRIFT = "Prognosen kunne ikke kjøres. Ingenting er lagret.";
export const TIDSAVBRUDD = "Kjøringen tok mer enn to minutter og ble stoppet.";
export const INGEN_KONTAKT =
  "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.";

export function kunneIkkeHente(produkt_id: string): string {
  return `Kunne ikke hente data for ${produkt_id}`;
}
export const PROEV_IGJEN = "Prøv igjen";

export function ingenTreff(sok: string): string {
  return `Ingen produkter matcher «${sok}».`;
}
export const TOEM_SOEK = "Tøm søk";

// --- Produktlisten -------------------------------------------------------------

/** Synlig etikett på søkefeltet. */
export const SOEK_ETIKETT = "Søk produkt-ID";
/** `aria-label` på `listbox`. */
export const PRODUKTER_LISTE = "Produkter, svakeste først";
/** Kolonneoverskriften over produkt-ID-ene i listen (mockupen, `.plist-head`). */
export const PRODUKT_KOLONNE = "Produkt";
export const FLAGG_KORT_HISTORIKK = "kort historikk";
export const FLAGG_ETS_TAPER = "ETS taper";

/**
 * Tilgjengelig navn på en rad: «P-109, WAPE 24,0 %, flagg: ETS taper». `verdi`
 * er formatert WAPE, «udefinert» eller «ingen backtest». Flaggene skilles med
 * «, », og flagg-delen utelates når raden ikke har flagg.
 */
export function produktNavn(produkt_id: string, verdi: string, flagg: readonly string[]): string {
  const navn = `${produkt_id}, WAPE ${verdi}`;
  return flagg.length > 0 ? `${navn}, flagg: ${flagg.join(", ")}` : navn;
}

export function viserAv(x: number, n: number): string {
  return `Viser ${formaterAntall(x)} av ${formaterAntall(n)}`;
}

export function visAdvarsler(n: number): string {
  return `Vis advarsler (${formaterAntall(n)})`;
}
export const SKJUL_ADVARSLER = "Skjul advarsler";

export const VIS_HISTORIKK = "Vis historikk som tabell";
export const SKJUL_HISTORIKK = "Skjul historikktabell";
export const VIS_DETALJER = "Vis detaljer per opprinnelse (6)";
export const SKJUL_DETALJER = "Skjul detaljer per opprinnelse";

export const LUKK = "Lukk";
export const HOPP_TIL_PRODUKTLISTEN = "Hopp til produktlisten";
export const KOLONNEKRAV = "CSV med kolonnene produkt_id, maaned, antall";

// --- Grafen (Story 6.5) ----------------------------------------------------------

/** Forklaringen under grafen (EXPERIENCE.md, «Graf»). */
export const FORKLARING_HISTORIKK = "Historikk";
export const FORKLARING_FORVENTET = "Forventet (P50)";
export const FORKLARING_SPENN = "Spenn Pessimistisk–Optimistisk (P10–P90)";

/** Navnene i tooltipen og kolonnen i historikktabellen. */
export const FAKTISK = "Faktisk";
export const PESSIMISTISK = "Pessimistisk";
export const FORVENTET = "Forventet";
export const OPTIMISTISK = "Optimistisk";
export const MAANED = "Måned";

/** Etiketten ved horisontmarkøren. Pila «→» står for seg, `aria-hidden`. */
export const PROGNOSE_MARKOER = "Prognose";
export const PIL = "→";

/** Står etter tallet for utfylte måneder i historikktabellen (FR-4). */
export const FYLT_INN = "(fylt inn)";

/** Skjult `<caption>` på historikktabellen. */
export function historikkTabellTekst(produkt_id: string): string {
  return `Historikk for ${produkt_id} per måned`;
}

/**
 * `aria-label` på grafen ved nivå *ingen* (beslutningsloggen 2026-12-09).
 * `fra` og `til` kommer ferdig formatert fra `formaterMaaned`.
 */
export function grafAriaLabelIngen(produkt_id: string, fra: string, til: string): string {
  return `Historikk for ${produkt_id} fra ${fra} til ${til}. ${INGEN_PROGNOSE}.`;
}

/**
 * `aria-label` på grafen. `fra` og `til` kommer ferdig formatert fra
 * `formaterMaaned`. Summene er `scenariototal` fra API-et.
 */
export function grafAriaLabel(
  produkt_id: string,
  fra: string,
  til: string,
  sum: number,
  p10Sum: number,
  p90Sum: number,
): string {
  return `Prognose for ${produkt_id}: historikk fra ${fra} til ${til}, Forventet ${formaterAntall(sum)} over 6 måneder, spenn ${formaterAntall(p10Sum)}–${formaterAntall(p90Sum)}.`;
}

// --- Scenario-, backtest- og detaljtabellen (Story 6.6) --------------------------

/** Underteksten under scenarionavnene. Scenarionavnene er hovedordene. */
export const P10 = "P10";
export const P50 = "P50";
export const P90 = "P90";
export const SUM = "Sum";

/** Kolonnene i backtest-tabellen, med baseline først. */
export const SESONGNAIV_BASELINE = "Sesongnaiv baseline";
export const ETS = "ETS";
/** Radene i backtest-tabellen. */
export const WAPE = "WAPE";
export const INTERVALLDEKNING = "Intervalldekning";
/** Skjult tekst i øverste venstre celle i backtest-tabellen. */
export const MAAL = "Mål";

/** Kolonnene i detaljtabellen per opprinnelse (EXPERIENCE.md). */
export const BASELINE_P50 = "Baseline P50";
export const BASELINE_AVVIK = "Baseline avvik";
export const BASELINE_I_SPENN = "Baseline i spenn";
export const ETS_P50 = "ETS P50";
export const ETS_AVVIK = "ETS avvik";
export const ETS_I_SPENN = "ETS i spenn";
/** «i spenn»: P10 ≤ faktisk ≤ P90. */
export const JA = "ja";
export const NEI = "nei";

/** Skjult `<caption>` på scenariotabellen (beslutningsloggen 2026-12-09). */
export function scenarioTabellTekst(produkt_id: string): string {
  return `Scenarioer for ${produkt_id} per måned, med sum`;
}

/**
 * Skjult `<caption>` på backtest-tabellen (beslutningsloggen 2026-12-09).
 * `medEts` er `false` når ETS ikke er backtestet.
 */
export function backtestTabellTekst(produkt_id: string, medEts: boolean): string {
  const modeller = medEts ? "sesongnaiv baseline og ETS" : "sesongnaiv baseline";
  return `Backtest for ${produkt_id}, siste 6 måneder: ${modeller}`;
}

/** Synlig `<caption>` på detaljtabellen (beslutningsloggen 2026-12-09). */
export function detaljTabellTekst(produkt_id: string): string {
  return `Detaljer per opprinnelse – ${produkt_id}. Avvik = |faktisk − P50|. WAPE = Σ avvik / Σ faktisk.`;
}
