// Eneste stedet som formaterer tall og datoer for visning
// (EXPERIENCE.md, «Tall- og datoformat»). Ingen beregning her.

/** Tankestrek for udefinert verdi. Aldri «0». */
export const UDEFINERT_TEGN = "–";

const antallFormat = new Intl.NumberFormat("nb-NO", {
  maximumFractionDigits: 0,
});

const wapeFormat = new Intl.NumberFormat("nb-NO", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

const dekningFormat = new Intl.NumberFormat("nb-NO", {
  style: "percent",
  maximumFractionDigits: 0,
});

// Måneden er en kalendermåned, ikke et tidspunkt: UTC hindrer at tidssonen
// flytter den til måneden før.
const maanedFormat = new Intl.DateTimeFormat("nb-NO", {
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

const tidspunktFormat = new Intl.DateTimeFormat("nb-NO", {
  timeZone: "Europe/Oslo",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

/** Heltall med hardt mellomrom som tusenskille: 1110 → «1 110». */
export function formaterAntall(antall: number): string {
  return antallFormat.format(antall);
}

/** WAPE med én desimal: 0,074 → «7,4 %». `null` → «–». */
export function formaterWape(wape: number | null): string {
  return wape === null ? UDEFINERT_TEGN : wapeFormat.format(wape);
}

/** Intervalldekning i hele prosent: 0,8333 → «83 %». */
export function formaterDekning(dekning: number | null): string {
  return dekning === null ? UDEFINERT_TEGN : dekningFormat.format(dekning);
}

/** «2026-11» → «nov. 2026». */
export function formaterMaaned(maaned: string): string {
  const [aar, mnd] = maaned.split("-").map(Number);
  return maanedFormat.format(new Date(Date.UTC(aar, mnd - 1, 1)));
}

/** UTC med `Z` → «13.11.2026 kl. 09.42» i Europe/Oslo. */
export function formaterTidspunkt(iso: string): string {
  const deler: Partial<Record<Intl.DateTimeFormatPartTypes, string>> = {};
  for (const del of tidspunktFormat.formatToParts(new Date(iso))) {
    deler[del.type] = del.value;
  }
  return `${deler.day}.${deler.month}.${deler.year} kl. ${deler.hour}.${deler.minute}`;
}
