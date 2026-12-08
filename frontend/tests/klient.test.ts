import { afterEach, describe, expect, it, vi } from "vitest";

import {
  hentDatasett,
  hentDatasettDetalj,
  hentHelse,
  hentProdukt,
  hentProdukter,
  KLIENTFRIST_MS,
  lastOpp,
} from "../lib/api/klient";

const rapport = {
  status: "avvist",
  feil: [{ kode: "duplikat", melding: "Duplikat: P-1, 2025-03 (rad 3 og 4)", rader: [3, 4] }],
  advarsler: [],
  antall_produkter: 0,
  per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
  antall_kort_historikk: 0,
};

const datasett = [{ id: 1, filnavn: "salg.csv", opplastet: "2026-11-13T08:42:00.123456Z" }];

function svar(status: number, kropp: unknown): typeof fetch {
  return vi.fn(async () =>
    new Response(typeof kropp === "string" ? kropp : JSON.stringify(kropp), {
      status,
      headers: { "content-type": "application/json" },
    }),
  ) as unknown as typeof fetch;
}

function fil() {
  return new File(["produkt_id,maaned,antall\n"], "salg.csv", { type: "text/csv" });
}

afterEach(() => {
  vi.useRealTimers();
});

describe("klient.ts", () => {
  it("gyldig data gir ok", async () => {
    expect(await hentDatasett(svar(200, datasett))).toEqual({ utfall: "ok", data: datasett });
    expect(await hentHelse(svar(200, { status: "ok" }))).toEqual({
      utfall: "ok",
      data: { status: "ok" },
    });
  });

  it.each([400, 409, 413, 422, 500])("%s med gyldig rapport gir rapport", async (status) => {
    expect(await lastOpp(fil(), svar(status, { rapport }))).toEqual({
      utfall: "rapport",
      status,
      rapport,
      datasett_id: null,
    });
  });

  it("201 gir rapport med datasett_id", async () => {
    const godkjent = { ...rapport, status: "godkjent", feil: [] };
    expect(await lastOpp(fil(), svar(201, { datasett_id: 7, rapport: godkjent }))).toEqual({
      utfall: "rapport",
      status: 201,
      rapport: godkjent,
      datasett_id: 7,
    });
  });

  it.each([
    ["rapport uten datasett_id", { rapport: { ...rapport, status: "godkjent", feil: [] } }],
    ["ukjent kropp", { melding: "noe" }],
  ])("201 med %s gir ingen_kontakt", async (_navn, kropp) => {
    expect(await lastOpp(fil(), svar(201, kropp))).toEqual({ utfall: "ingen_kontakt" });
  });

  it("opplastingen sender fila som multipart i feltet fil", async () => {
    const hent = svar(422, { rapport });
    await lastOpp(fil(), hent);
    const [sti, init] = vi.mocked(hent).mock.calls[0];
    expect(sti).toBe("/api/datasets");
    expect(init?.method).toBe("POST");
    expect((init?.body as FormData).get("fil")).toBeInstanceOf(File);
  });

  it("404 med detail gir feil", async () => {
    expect(await hentDatasettDetalj(99, svar(404, { detail: "Fant ikke datasettet." }))).toEqual({
      utfall: "feil",
      status: 404,
      detail: "Fant ikke datasettet.",
    });
  });

  it.each([
    ["fetch kaster", (async () => {
      throw new TypeError("Failed to fetch");
    }) as unknown as typeof fetch],
    ["ikke-JSON", svar(200, "<html>Internal Server Error</html>")],
    ["skjemafeil", svar(200, [{ id: 1, filnavn: "salg.csv" }])],
    ["ekstra felt", svar(200, [{ ...datasett[0], nytt: 1 }])],
    ["502", svar(502, { detail: "Bad Gateway" })],
    ["503", svar(503, { detail: "Service Unavailable" })],
    ["504", svar(504, { rapport })],
    ["500 uten kjent kropp", svar(500, { melding: "noe" })],
  ])("%s gir ingen_kontakt", async (_navn, hent) => {
    expect(await hentDatasett(hent)).toEqual({ utfall: "ingen_kontakt" });
  });

  it("ingen svar etter 120 s gir tidsavbrudd og avbryter forespørselen", async () => {
    vi.useFakeTimers();
    let signal: AbortSignal | undefined;
    const hent = ((_sti: string, init?: RequestInit) =>
      new Promise((_ok, avvis) => {
        signal = init?.signal ?? undefined;
        signal?.addEventListener("abort", () =>
          avvis(new DOMException("Avbrutt", "AbortError")),
        );
      })) as unknown as typeof fetch;

    const utfall = lastOpp(fil(), hent);
    await vi.advanceTimersByTimeAsync(KLIENTFRIST_MS - 1);
    expect(signal?.aborted).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    expect(signal?.aborted).toBe(true);
    expect(await utfall).toEqual({ utfall: "tidsavbrudd" });
  });

  it("grensen er 120 s", () => {
    expect(KLIENTFRIST_MS).toBe(120_000);
  });

  it.each([
    ["P/1", "/api/datasets/3/products/P%2F1"],
    ["P 1", "/api/datasets/3/products/P%201"],
    ["Kjøttboller", "/api/datasets/3/products/Kj%C3%B8ttboller"],
  ])("produkt-ID %s kodes i stien", async (produkt_id, sti) => {
    const hent = svar(404, { detail: "Fant ikke produktet." });
    await hentProdukt(3, produkt_id, hent);
    expect(vi.mocked(hent).mock.calls[0][0]).toBe(sti);
  });

  it("bare relative stier", async () => {
    const hent = svar(200, []);
    await hentDatasett(hent);
    await hentProdukter(3, hent);
    await hentDatasettDetalj(3, hent);
    await hentHelse(hent);
    expect(vi.mocked(hent).mock.calls.map(([sti]) => sti)).toEqual([
      "/api/datasets",
      "/api/datasets/3/products",
      "/api/datasets/3",
      "/api/health",
    ]);
  });
});
