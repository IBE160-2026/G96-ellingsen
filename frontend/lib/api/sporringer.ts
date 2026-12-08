// Spørringer med TanStack Query (AD-12). Lagrede datasett endres aldri, så
// dataene blir aldri gamle (`staleTime: Infinity`). Backend kjører lokalt, så
// hentingene settes ikke på pause når nettleseren melder at den er frakoblet
// (`networkMode: "always"`, NFR-1, beslutningsloggen 2026-12-08).
import {
  type QueryClient,
  queryOptions,
  skipToken,
  useQuery,
} from "@tanstack/react-query";

import {
  hentDatasett,
  hentDatasettDetalj,
  hentProdukt,
  hentProdukter,
  type IkkeOk,
  type Utfall,
} from "./klient";
import type {
  DatasettElement,
  DatasettSvar,
  ProduktDetaljSvar,
  ProduktElement,
} from "./skjema";

export const noekler = {
  datasett: () => ["datasett"] as const,
  datasettDetalj: (id: number) => ["datasett", id] as const,
  produkter: (id: number) => ["produkter", id] as const,
  produkt: (id: number, produkt_id: string) => ["produkt", id, produkt_id] as const,
};

/** Kastes når utfallet ikke er `ok`. Komponentene leser utfallet fra `error`. */
export class UtfallFeil extends Error {
  readonly utfall: IkkeOk;

  constructor(utfall: IkkeOk) {
    super(utfall.utfall);
    this.name = "UtfallFeil";
    this.utfall = utfall;
  }
}

/**
 * Regelen for nye forsøk i GET-spørringene (beslutningsloggen 2026-12-08).
 * Nettverksfeil og 5xx prøves én gang til. 404 og andre 4xx er deterministiske
 * og prøves ikke på nytt, og heller ikke tidsavbrudd (klientens 120 s), slik at
 * Kari venter høyst 120 s. `antall` er antall feil før dette forsøket (0 først).
 */
export function skalProeveIgjen(antall: number, feil: unknown): boolean {
  if (antall >= 1 || !(feil instanceof UtfallFeil)) return false;
  const utfall = feil.utfall;
  switch (utfall.utfall) {
    case "ingen_kontakt":
      return true;
    case "feil":
    case "rapport":
      return utfall.status >= 500;
    case "tidsavbrudd":
      return false;
  }
}

/**
 * Etter godkjent opplasting: bare lista `['datasett']` er utdatert. Uten
 * `exact: true` ville prefiksen også treffe `['datasett', id]`.
 */
export function invaliderDatasettListe(klient: QueryClient) {
  return klient.invalidateQueries({ queryKey: noekler.datasett(), exact: true });
}

async function pakkUt<T>(utfall: Promise<Utfall<T>>): Promise<T> {
  const svar = await utfall;
  if (svar.utfall === "ok") return svar.data;
  throw new UtfallFeil(svar);
}

export const datasettSporring = () =>
  queryOptions<DatasettElement[], UtfallFeil>({
    queryKey: noekler.datasett(),
    queryFn: () => pakkUt(hentDatasett()),
    staleTime: Infinity,
    retry: skalProeveIgjen,
    networkMode: "always",
  });

export const datasettDetaljSporring = (id: number) =>
  queryOptions<DatasettSvar, UtfallFeil>({
    queryKey: noekler.datasettDetalj(id),
    queryFn: () => pakkUt(hentDatasettDetalj(id)),
    staleTime: Infinity,
    retry: skalProeveIgjen,
    networkMode: "always",
  });

export const produkterSporring = (id: number) =>
  queryOptions<ProduktElement[], UtfallFeil>({
    queryKey: noekler.produkter(id),
    queryFn: () => pakkUt(hentProdukter(id)),
    staleTime: Infinity,
    retry: skalProeveIgjen,
    networkMode: "always",
  });

export const produktSporring = (id: number, produkt_id: string) =>
  queryOptions<ProduktDetaljSvar, UtfallFeil>({
    queryKey: noekler.produkt(id, produkt_id),
    queryFn: () => pakkUt(hentProdukt(id, produkt_id)),
    staleTime: Infinity,
    retry: skalProeveIgjen,
    networkMode: "always",
  });

export function useDatasett() {
  return useQuery(datasettSporring());
}

// Uten id brukes `skipToken`: da henter heller ikke `refetch()` noe, og ingen
// plassholder-id havner i en sti.

/** `null` henter ingenting, for eksempel før et datasett er valgt. */
export function useDatasettDetalj(id: number | null) {
  return useQuery({
    ...datasettDetaljSporring(id ?? -1),
    ...(id === null && { queryFn: skipToken }),
  });
}

export function useProdukter(id: number | null) {
  return useQuery({
    ...produkterSporring(id ?? -1),
    ...(id === null && { queryFn: skipToken }),
  });
}

export function useProdukt(id: number | null, produkt_id: string | null) {
  const mangler = id === null || !produkt_id;
  return useQuery({
    ...produktSporring(id ?? -1, produkt_id ?? ""),
    ...(mangler && { queryFn: skipToken }),
  });
}
