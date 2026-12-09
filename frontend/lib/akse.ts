// Runde verdier på y-aksen i grafen (Story 6.5). Recharts velger selv steg med
// to gjeldende sifre (0, 55, 110). Her er steget alltid 1, 2 eller 5 × 10^n,
// minst 1 (hele stykk), og aksen starter på 0.

/** Omtrent så mange intervaller mellom 0 og toppen. */
const INTERVALLER = 4;

/**
 * Verdiene på y-aksen fra 0 til første runde verdi som er minst `maks`.
 * Steget er det minste av 1, 2, 5 eller 10 × 10^n som gir høyst fire intervaller,
 * men aldri under 1.
 */
export function rundeAkseverdier(maks: number): number[] {
  const grov = Math.max(maks, 0) / INTERVALLER;
  let steg = 1;
  if (grov > 1) {
    const stoerrelse = 10 ** Math.floor(Math.log10(grov));
    steg = [1, 2, 5, 10].map((faktor) => faktor * stoerrelse).find((s) => s >= grov) ?? 10 * stoerrelse;
  }
  const topp = Math.max(Math.ceil(maks / steg), 1) * steg;
  const verdier: number[] = [];
  for (let verdi = 0; verdi <= topp; verdi += steg) verdier.push(verdi);
  return verdier;
}
