// Spørringer med TanStack Query (AD-12). Lagrede datasett endres aldri, så
// dataene blir aldri gamle (`staleTime: Infinity`).
import { queryOptions, skipToken, useQuery } from "@tanstack/react-query";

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
  });

export const datasettDetaljSporring = (id: number) =>
  queryOptions<DatasettSvar, UtfallFeil>({
    queryKey: noekler.datasettDetalj(id),
    queryFn: () => pakkUt(hentDatasettDetalj(id)),
    staleTime: Infinity,
  });

export const produkterSporring = (id: number) =>
  queryOptions<ProduktElement[], UtfallFeil>({
    queryKey: noekler.produkter(id),
    queryFn: () => pakkUt(hentProdukter(id)),
    staleTime: Infinity,
  });

export const produktSporring = (id: number, produkt_id: string) =>
  queryOptions<ProduktDetaljSvar, UtfallFeil>({
    queryKey: noekler.produkt(id, produkt_id),
    queryFn: () => pakkUt(hentProdukt(id, produkt_id)),
    staleTime: Infinity,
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
