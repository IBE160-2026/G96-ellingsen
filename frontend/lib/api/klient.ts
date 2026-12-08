// Eneste vei til API-et (AD-12). Bare relative /api/*-stier, svarene parses med
// zod, og klienten kaster aldri: alt blir et `Utfall`.
import type { z } from "zod";

import {
  DatasettListe,
  DatasettSvar,
  DetaljSvar,
  HelseSvar,
  OpplastingSvar,
  ProduktDetaljSvar,
  ProduktListe,
  RapportSvar,
  type Valideringsrapport,
} from "./skjema";

/** Klientens grense for ett kall. Backend gir selv opp etter 110 s (AD-10). */
export const KLIENTFRIST_MS = 120_000;

/** Statuskoder fra proxyen når backend ikke svarer. */
const INGEN_KONTAKT_STATUS = new Set([502, 503, 504]);

export type Utfall<T> =
  | { utfall: "ok"; data: T }
  | {
      utfall: "rapport";
      status: number;
      rapport: Valideringsrapport;
      /** Bare ved 201 fra opplastingen, ellers `null`. */
      datasett_id: number | null;
    }
  | { utfall: "ingen_kontakt" }
  | { utfall: "tidsavbrudd" }
  | { utfall: "feil"; status: number; detail: string };

export type IkkeOk = Exclude<Utfall<unknown>, { utfall: "ok" }>;

type Hent = typeof fetch;

async function kall<T>(
  sti: string,
  skjema: z.ZodType<T>,
  hent: Hent,
  init: RequestInit = {},
): Promise<Utfall<T>> {
  const kontroller = new AbortController();
  let utloept = false;
  const tidsur = setTimeout(() => {
    utloept = true;
    kontroller.abort();
  }, KLIENTFRIST_MS);

  try {
    let svar: Response;
    let kropp: unknown;
    try {
      svar = await hent(sti, { ...init, signal: kontroller.signal });
      if (INGEN_KONTAKT_STATUS.has(svar.status)) return { utfall: "ingen_kontakt" };
      kropp = await svar.json();
    } catch {
      return utloept ? { utfall: "tidsavbrudd" } : { utfall: "ingen_kontakt" };
    }

    // Godkjent opplasting (201) har både `datasett_id` og `rapport`.
    if (svar.status === 201) {
      const opplasting = OpplastingSvar.safeParse(kropp);
      if (!opplasting.success) return { utfall: "ingen_kontakt" };
      return {
        utfall: "rapport",
        status: 201,
        rapport: opplasting.data.rapport,
        datasett_id: opplasting.data.datasett_id,
      };
    }

    if (svar.ok) {
      const data = skjema.safeParse(kropp);
      return data.success ? { utfall: "ok", data: data.data } : { utfall: "ingen_kontakt" };
    }

    const rapport = RapportSvar.safeParse(kropp);
    if (rapport.success) {
      return {
        utfall: "rapport",
        status: svar.status,
        rapport: rapport.data.rapport,
        datasett_id: null,
      };
    }

    const detalj = DetaljSvar.safeParse(kropp);
    if (detalj.success) {
      return { utfall: "feil", status: svar.status, detail: detalj.data.detail };
    }

    return { utfall: "ingen_kontakt" };
  } finally {
    clearTimeout(tidsur);
  }
}

export function hentHelse(hent: Hent = fetch) {
  return kall("/api/health", HelseSvar, hent);
}

/**
 * `POST /api/datasets`. Utfallet er alltid `rapport` når backend svarer med en
 * rapport, også ved 201. Da har det `datasett_id`.
 */
export function lastOpp(fil: File, hent: Hent = fetch) {
  const skjema = new FormData();
  skjema.append("fil", fil, fil.name);
  return kall("/api/datasets", RapportSvar, hent, { method: "POST", body: skjema });
}

export function hentDatasett(hent: Hent = fetch) {
  return kall("/api/datasets", DatasettListe, hent);
}

export function hentDatasettDetalj(id: number, hent: Hent = fetch) {
  return kall(`/api/datasets/${id}`, DatasettSvar, hent);
}

export function hentProdukter(id: number, hent: Hent = fetch) {
  return kall(`/api/datasets/${id}/products`, ProduktListe, hent);
}

export function hentProdukt(id: number, produkt_id: string, hent: Hent = fetch) {
  return kall(
    `/api/datasets/${id}/products/${encodeURIComponent(produkt_id)}`,
    ProduktDetaljSvar,
    hent,
  );
}
