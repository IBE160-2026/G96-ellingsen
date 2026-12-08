import { QueryClient } from "@tanstack/react-query";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  UtfallFeil,
  datasettDetaljSporring,
  datasettSporring,
  invaliderDatasettListe,
  noekler,
  produktSporring,
  produkterSporring,
} from "../lib/api/sporringer";

// Uavhengig rapport i formen backend sender (api/skjema.py).
const RAPPORT = {
  status: "avvist",
  feil: [{ kode: "mangler_kolonne", melding: "Mangler påkrevd kolonne: antall", rader: [] }],
  advarsler: [],
  antall_produkter: 0,
  per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
  antall_kort_historikk: 0,
};

function json(kropp: unknown, status: number): Response {
  return new Response(JSON.stringify(kropp), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

type Svar = (sti: string, init?: RequestInit) => Promise<Response>;

// Alle fire fabrikkene skal ha regelen for nye forsøk.
const SPORRINGER = [
  ["datasettSporring", () => datasettSporring()],
  ["datasettDetaljSporring", () => datasettDetaljSporring(1)],
  ["produkterSporring", () => produkterSporring(1)],
  ["produktSporring", () => produktSporring(1, "P-1")],
] as const;

type Sporring = (typeof SPORRINGER)[number][1];

/** Henter med en falsk `fetch` og gir antall kall og feilen. Lista er standard. */
async function hent(svar: Svar, sporring: Sporring = () => datasettSporring()) {
  const kall = vi.fn(svar);
  vi.stubGlobal("fetch", kall);
  const klient = new QueryClient();
  const loefte = klient.fetchQuery(sporring() as ReturnType<typeof datasettSporring>).then(
    () => null,
    (feil: unknown) => feil,
  );
  await vi.runAllTimersAsync();
  return { kall, feil: await loefte };
}

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("noekler", () => {
  it("har formen fra AD-12", () => {
    expect(noekler.datasett()).toEqual(["datasett"]);
    expect(noekler.datasettDetalj(7)).toEqual(["datasett", 7]);
    expect(noekler.produkter(7)).toEqual(["produkter", 7]);
    expect(noekler.produkt(7, "P/1")).toEqual(["produkt", 7, "P/1"]);
    expect(datasettDetaljSporring(7).queryKey).toEqual(["datasett", 7]);
    expect(produkterSporring(7).queryKey).toEqual(["produkter", 7]);
    expect(produktSporring(7, "P 1").queryKey).toEqual(["produkt", 7, "P 1"]);
  });
});

describe("nye forsøk i GET-spørringene", () => {
  it("404 gir ett kall og `feil` i `error.utfall`", async () => {
    const { kall, feil } = await hent(async () => json({ detail: "Fant ikke datasettet." }, 404));
    expect(kall).toHaveBeenCalledTimes(1);
    expect(feil).toBeInstanceOf(UtfallFeil);
    expect((feil as UtfallFeil).utfall).toEqual({
      utfall: "feil",
      status: 404,
      detail: "Fant ikke datasettet.",
    });
  });

  it("422 med `{rapport}` gir ett kall", async () => {
    const { kall, feil } = await hent(async () => json({ rapport: RAPPORT }, 422));
    expect(kall).toHaveBeenCalledTimes(1);
    expect((feil as UtfallFeil).utfall).toMatchObject({ utfall: "rapport", status: 422 });
  });

  it("tidsavbrudd gir ett kall", async () => {
    const { kall, feil } = await hent(
      (_sti, init) =>
        new Promise((_, avvis) => {
          init?.signal?.addEventListener("abort", () => avvis(new DOMException("", "AbortError")));
        }),
    );
    expect(kall).toHaveBeenCalledTimes(1);
    expect((feil as UtfallFeil).utfall).toEqual({ utfall: "tidsavbrudd" });
  });

  it("503 gir to kall og `ingen_kontakt`", async () => {
    const { kall, feil } = await hent(async () => new Response("", { status: 503 }));
    expect(kall).toHaveBeenCalledTimes(2);
    expect(feil).toBeInstanceOf(UtfallFeil);
    expect((feil as UtfallFeil).utfall).toEqual({ utfall: "ingen_kontakt" });
  });

  it("nettverksfeil gir to kall", async () => {
    const { kall, feil } = await hent(async () => {
      throw new TypeError("Failed to fetch");
    });
    expect(kall).toHaveBeenCalledTimes(2);
    expect((feil as UtfallFeil).utfall).toEqual({ utfall: "ingen_kontakt" });
  });

  it("500 med `{detail}` gir to kall", async () => {
    const { kall, feil } = await hent(async () => json({ detail: "Internal Server Error" }, 500));
    expect(kall).toHaveBeenCalledTimes(2);
    expect((feil as UtfallFeil).utfall).toEqual({
      utfall: "feil",
      status: 500,
      detail: "Internal Server Error",
    });
  });

  it("500 med `{rapport}` gir to kall og `rapport` i `error.utfall`", async () => {
    const { kall, feil } = await hent(async () =>
      json({ rapport: { ...RAPPORT, status: "feilet" } }, 500),
    );
    expect(kall).toHaveBeenCalledTimes(2);
    expect(feil).toBeInstanceOf(UtfallFeil);
    expect((feil as UtfallFeil).utfall).toMatchObject({ utfall: "rapport", status: 500 });
  });

  it.each(SPORRINGER)("%s: 404 gir ett kall", async (_navn, sporring) => {
    const { kall, feil } = await hent(
      async () => json({ detail: "Fant ikke datasettet." }, 404),
      sporring,
    );
    expect(kall).toHaveBeenCalledTimes(1);
    expect((feil as UtfallFeil).utfall).toMatchObject({ utfall: "feil", status: 404 });
  });

  it.each(SPORRINGER)("%s: 503 gir to kall", async (_navn, sporring) => {
    const { kall, feil } = await hent(async () => new Response("", { status: 503 }), sporring);
    expect(kall).toHaveBeenCalledTimes(2);
    expect((feil as UtfallFeil).utfall).toEqual({ utfall: "ingen_kontakt" });
  });

  it("nytt forsøk som lykkes, gir data", async () => {
    let n = 0;
    const kall = vi.fn(async () =>
      ++n === 1
        ? new Response("", { status: 502 })
        : json([{ id: 1, filnavn: "a.csv", opplastet: "2026-11-13T08:42:00.123456Z" }], 200),
    );
    vi.stubGlobal("fetch", kall);
    const loefte = new QueryClient().fetchQuery(datasettSporring());
    await vi.runAllTimersAsync();
    expect(await loefte).toEqual([
      { id: 1, filnavn: "a.csv", opplastet: "2026-11-13T08:42:00.123456Z" },
    ]);
    expect(kall).toHaveBeenCalledTimes(2);
  });
});

describe("invaliderDatasettListe", () => {
  it("treffer bare `['datasett']`", async () => {
    vi.useRealTimers();
    const klient = new QueryClient();
    klient.setQueryData(["datasett"], []);
    klient.setQueryData(["datasett", 1], { id: 1 });
    klient.setQueryData(["produkter", 1], []);

    await invaliderDatasettListe(klient);

    expect(klient.getQueryState(["datasett"])?.isInvalidated).toBe(true);
    expect(klient.getQueryState(["datasett", 1])?.isInvalidated).toBe(false);
    expect(klient.getQueryState(["produkter", 1])?.isInvalidated).toBe(false);
  });
});
