// Hva graf og tabeller viser mens produktdetaljen hentes (Story 6.5 og 6.6,
// UX-DR22): detaljen når den er hentet, forrige detalj de første 150 ms, og så
// `Skeleton`. Etter en feil og under *Datasett byttes* (`produkt_id === null`)
// finnes det ingen forrige, så `Skeleton` vises med en gang. Hvert panel kaller
// hooken med de samme inputene, så timerne går likt.
import { useEffect, useState } from "react";

import type { ProduktDetaljSvar } from "@/lib/api/skjema";

/** Forrige produkt står så lenge før `Skeleton` vises (EXPERIENCE.md). */
const FORRIGE_STAAR_MS = 150;

export type DetaljInn = {
  /** Produktet som hentes. `null` når ingen detalj skal vises. */
  produkt_id: string | null;
  /** Detaljen for `produkt_id`, når den er hentet. */
  detalj: ProduktDetaljSvar | undefined;
  /** Hentingen feilet etter nye forsøk, og det finnes ingen data. */
  feilet: boolean;
  /** Detaljen hentes, eller produktet er ikke kjent ennå (*Datasett byttes*). */
  laster: boolean;
};

export type VistDetalj = {
  /** Detaljen som vises, eller `null` når `Skeleton` eller feilen vises. */
  vist: ProduktDetaljSvar | null;
  /** `Skeleton` med `aria-busy="true"`. */
  skjelett: boolean;
  feilet: boolean;
};

export function useVistDetalj({ produkt_id, detalj, feilet, laster }: DetaljInn): VistDetalj {
  // Forrige detalj som ble vist. Den står i 150 ms mens et nytt produkt hentes.
  const [forrige, setForrige] = useState<ProduktDetaljSvar | null>(null);
  const [skjelettFor, setSkjelettFor] = useState<string | null>(null);

  if (detalj !== undefined && detalj !== forrige) setForrige(detalj);
  if ((feilet || produkt_id === null) && forrige !== null) setForrige(null);

  const noekkel = produkt_id ?? "";
  const venter = detalj === undefined && !feilet && laster;
  useEffect(() => {
    // Ventingen er over: neste venting på samme produkt starter med forrige
    // i 150 ms igjen.
    if (!venter) {
      setSkjelettFor(null);
      return;
    }
    const timer = setTimeout(() => setSkjelettFor(noekkel), FORRIGE_STAAR_MS);
    return () => clearTimeout(timer);
  }, [venter, noekkel]);

  const vist: ProduktDetaljSvar | null =
    detalj ?? (venter && skjelettFor !== noekkel ? forrige : null);
  return { vist, skjelett: vist === null && !feilet, feilet };
}
