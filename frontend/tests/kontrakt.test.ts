// Kontrakttest mot ekte backend (AD-9). Testen starter selv backend på port 8001
// mot en midlertidig database med seed, så `npm test` krever ikke at backend
// kjører fra før. Port 8001, så en backend på 8000 ikke er i veien.
import { type ChildProcess, spawn, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import type { z } from "zod";

import {
  hentDatasett,
  hentDatasettDetalj,
  hentHelse,
  hentProdukt,
  hentProdukter,
  lastOpp,
} from "../lib/api/klient";
import {
  DatasettListe,
  DatasettSvar,
  DetaljSvar,
  HelseSvar,
  OpplastingSvar,
  ProduktDetaljSvar,
  ProduktListe,
  RapportSvar,
} from "../lib/api/skjema";

const PORT = 8001;
const BASIS = `http://127.0.0.1:${PORT}`;
const OPPSTARTSFRIST_MS = 180_000;
const rot = resolve(import.meta.dirname, "..", "..");
const backendMappe = join(rot, "backend");
const seedFil = join(rot, "testdata", "syntetisk.csv");
// Egen mappe per kjøring, slettet i sin helhet etterpå.
const mappe = mkdtempSync(join(tmpdir(), "prognos-kontrakt-"));
const db = join(mappe, "prognos.db");

let backend: ChildProcess | undefined;
let utskrift = "";
let startfeil: Error | undefined;
let datasettId: number;

/** Relative /api-stier sendes til backend på 8001, slik proxyen gjør i nettleseren. */
const hent: typeof fetch = (sti, init) => fetch(`${BASIS}${sti as string}`, init);

async function raa(sti: string, init?: RequestInit) {
  const svar = await fetch(`${BASIS}${sti}`, init);
  return { status: svar.status, kropp: (await svar.json()) as unknown };
}

/** Parser med zod og kaster med feltdetaljer hvis kontrakten er brutt. */
function parse<T>(skjema: z.ZodType<T>, kropp: unknown): T {
  return skjema.parse(kropp);
}

function stoppBackend() {
  if (!backend?.pid || backend.exitCode !== null) return;
  if (process.platform === "win32") {
    // uv starter python som barneprosess: hele treet må stoppes.
    spawnSync("taskkill", ["/PID", String(backend.pid), "/T", "/F"]);
  } else {
    process.kill(-backend.pid, "SIGKILL");
  }
}

async function svarerPaaHelse(): Promise<boolean> {
  try {
    return (await fetch(`${BASIS}/api/health`)).ok;
  } catch {
    return false;
  }
}

beforeAll(async () => {
  // En foreldreløs backend på 8001 ville gitt test mot feil database.
  if (await svarerPaaHelse()) {
    throw new Error(
      `Port ${PORT} svarer allerede på /api/health. Stopp prosessen som lytter der, og kjør testen på nytt.`,
    );
  }
  backend = spawn("uv", ["run", "python", "-m", "prognos", "--db", db, "--port", String(PORT)], {
    cwd: backendMappe,
    detached: process.platform !== "win32",
    stdio: ["ignore", "pipe", "pipe"],
  });
  backend.on("error", (feil) => (startfeil = feil));
  backend.stdout?.setEncoding("utf8");
  backend.stderr?.setEncoding("utf8");
  backend.stdout?.on("data", (d: string) => (utskrift += d));
  backend.stderr?.on("data", (d: string) => (utskrift += d));

  const slutt = Date.now() + OPPSTARTSFRIST_MS;
  while (Date.now() < slutt) {
    if (startfeil) {
      throw new Error(`Kunne ikke starte backend med uv: ${startfeil.message}`);
    }
    if (backend.exitCode !== null) {
      throw new Error(`Backend stoppet under oppstart:\n${utskrift}`);
    }
    if (await svarerPaaHelse()) {
      // Seed-datasettet hentes her, så hver test kan kjøres alene.
      datasettId = parse(DatasettListe, (await raa("/api/datasets")).kropp)[0].id;
      return;
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`Backend svarte ikke på /api/health innen fristen:\n${utskrift}`);
}, OPPSTARTSFRIST_MS + 10_000);

afterAll(() => {
  stoppBackend();
  rmSync(mappe, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
});

describe("kontrakten mot backend", () => {
  it("GET /api/health", async () => {
    parse(HelseSvar, (await raa("/api/health")).kropp);
    expect(await hentHelse(hent)).toEqual({ utfall: "ok", data: { status: "ok" } });
  });

  it("GET /api/datasets har seed-datasettet", async () => {
    const liste = parse(DatasettListe, (await raa("/api/datasets")).kropp);
    expect(liste.map((d) => d.id)).toContain(datasettId);
    expect((await hentDatasett(hent)).utfall).toBe("ok");
  });

  it("GET /api/datasets/{id}", async () => {
    parse(DatasettSvar, (await raa(`/api/datasets/${datasettId}`)).kropp);
    expect((await hentDatasettDetalj(datasettId, hent)).utfall).toBe("ok");
  });

  it("GET /api/datasets/{id} for ukjent id gir {detail}", async () => {
    const { status, kropp } = await raa("/api/datasets/999999");
    expect(status).toBe(404);
    parse(DetaljSvar, kropp);
    expect((await hentDatasettDetalj(999999, hent)).utfall).toBe("feil");
  });

  it(
    "GET /api/datasets/{id}/products og hvert produkt, med alle tre backtest-nivåene",
    async () => {
      const produkter = parse(ProduktListe, (await raa(`/api/datasets/${datasettId}/products`)).kropp);
      expect((await hentProdukter(datasettId, hent)).utfall).toBe("ok");
      expect(new Set(produkter.map((p) => p.backtest_nivaa))).toEqual(
        new Set(["ingen", "sesongnaiv", "begge"]),
      );

      const nivaaSett = new Set<string>();
      for (const { produkt_id } of produkter) {
        const sti = `/api/datasets/${datasettId}/products/${encodeURIComponent(produkt_id)}`;
        const detalj = parse(ProduktDetaljSvar, (await raa(sti)).kropp);
        nivaaSett.add(detalj.backtest_nivaa);
      }
      expect(nivaaSett).toEqual(new Set(["ingen", "sesongnaiv", "begge"]));

      const forste = await hentProdukt(datasettId, produkter[0].produkt_id, hent);
      expect(forste.utfall).toBe("ok");
    },
    60_000,
  );

  it(
    "POST /api/datasets med syntetisk.csv gir 201",
    async () => {
      const innhold = readFileSync(seedFil);
      const skjema = new FormData();
      skjema.append("fil", new File([innhold], "syntetisk.csv", { type: "text/csv" }));
      const { status, kropp } = await raa("/api/datasets", { method: "POST", body: skjema });
      expect(status).toBe(201);
      parse(OpplastingSvar, kropp);
    },
    150_000,
  );

  it(
    "POST gjennom lastOpp med en hullmåned gir 201 med advarsler",
    async () => {
      let kopi: Response | undefined;
      const hentMedKopi: typeof fetch = async (sti, init) => {
        const svar = await hent(sti, init);
        kopi = svar.clone();
        return svar;
      };
      const fil = new File(
        ["produkt_id,maaned,antall\nA,2025-01,1\nA,2025-03,2\n"],
        "hull.csv",
        { type: "text/csv" },
      );

      const utfall = await lastOpp(fil, hentMedKopi);
      const raatt = parse(OpplastingSvar, await kopi!.json());
      expect(raatt.rapport.advarsler.length).toBeGreaterThan(0);

      expect(utfall).toMatchObject({ utfall: "rapport", status: 201 });
      if (utfall.utfall !== "rapport") throw new Error("ikke rapport");
      expect(utfall.datasett_id).toBeTypeOf("number");
      expect(utfall.datasett_id).toBe(raatt.datasett_id);

      parse(DatasettSvar, (await raa(`/api/datasets/${utfall.datasett_id}`)).kropp);
    },
    60_000,
  );

  it("POST /api/datasets med avvist fil gir 422", async () => {
    const fil = new File(["a;b\n1;2\n"], "feil.csv", { type: "text/csv" });
    const skjema = new FormData();
    skjema.append("fil", fil);
    const { status, kropp } = await raa("/api/datasets", { method: "POST", body: skjema });
    expect(status).toBe(422);
    parse(RapportSvar, kropp);

    const utfall = await lastOpp(fil, hent);
    expect(utfall).toMatchObject({ utfall: "rapport", status: 422, datasett_id: null });
  });
});
