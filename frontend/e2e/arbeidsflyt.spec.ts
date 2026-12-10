import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { expect, test, type Page } from "@playwright/test";

// Story 6.8: hele arbeidsflyten i nettleseren, UJ-1 til UJ-4 (PRD). Testene
// kjører mot ekte backend og laster opp gjennom **Last opp CSV**, som Kari.
// Forventede tekster er skrevet ordrett fra EXPERIENCE.md og backendens
// meldingsmaler, og tallene sammenlignes med API-et, ikke med koden.

const ETS_TAPER_CSV = resolve(import.meta.dirname, "../../backend/tests/data/ets_taper.csv");
const AVVIST = "Filen ble avvist. Ingenting er lagret.";
const KJORING_PAAGAAR = "Kjører validering og prognose – dette kan ta opptil ett minutt";

/** Teksten som regex, med alle metategn escapet. */
function somRegex(tekst: string): string {
  return tekst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}

/** `antall` måneder som slutter i 2026-10. */
function maaneder(antall: number): string[] {
  return Array.from({ length: antall }, (_, i) => {
    const indeks = 2026 * 12 + 9 - (antall - 1) + i;
    return `${Math.floor(indeks / 12)}-${String((indeks % 12) + 1).padStart(2, "0")}`;
  });
}

/** UJ-1: Karis egen fil, tre produkter med 36 måneder og sesong. */
function karisCsv(): string {
  const rader = ["produkt_id,maaned,antall"];
  ["K-1", "K-2", "K-3"].forEach((produkt, p) => {
    maaneder(36).forEach((maaned, i) => {
      const sesong = Math.round(20 * Math.sin(((i % 12) / 12) * 2 * Math.PI));
      rader.push(`${produkt},${maaned},${100 + 30 * p + sesong + (i % 5)}`);
    });
  });
  return rader.join("\n") + "\n";
}

/** UJ-2: et duplikat og `12,5` i en fil med semikolon. */
const UJ2_FEIL_CSV = [
  "produkt_id;maaned;antall",
  "P-104;2025-01;5",
  "P-104;2025-02;5",
  "P-104;2025-03;5",
  "P-104;2025-03;6",
  "P-105;2025-01;12,5",
].join("\n");
const UJ2_FEIL = ["Duplikat: P-104, 2025-03 (rad 4 og 5)", "Rad 6: antall må være et heltall ≥ 0"];

/** UJ-2 rettet: duplikatet fjernet og `12,5` rettet til et heltall. */
function uj2RettetCsv(): string {
  const rader = ["produkt_id;maaned;antall"];
  for (const produkt of ["P-104", "P-105"]) {
    for (const maaned of maaneder(14)) rader.push(`${produkt};${maaned};12`);
  }
  return rader.join("\n") + "\n";
}

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}

function liste(page: Page) {
  return page.getByRole("listbox", { name: "Produkter, svakeste først" });
}

function omraade(page: Page, navn: string) {
  return page.locator(`[data-omraade="${navn}"]`);
}

function rapportOverskrift(page: Page) {
  return omraade(page, "rapport").getByRole("heading", { level: 2 });
}

async function lastOpp(page: Page, navn: string, innhold: string | Buffer) {
  const valg = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Last opp CSV" }).click();
  await (await valg).setFiles({
    name: navn,
    mimeType: "text/csv",
    buffer: typeof innhold === "string" ? Buffer.from(innhold, "utf8") : innhold,
  });
}

async function datasettMedNavn(page: Page, filnavn: string): Promise<number> {
  const svar = await page.request.get("/api/datasets");
  const treff = ((await svar.json()) as { id: number; filnavn: string }[]).filter((d) => d.filnavn === filnavn);
  expect(treff).toHaveLength(1);
  return treff[0].id;
}

async function lastOppViaApi(page: Page, navn: string, innhold: string): Promise<number> {
  const svar = await page.request.post("/api/datasets", {
    multipart: { fil: { name: navn, mimeType: "text/csv", buffer: Buffer.from(innhold, "utf8") } },
  });
  expect(svar.status()).toBe(201);
  return ((await svar.json()) as { datasett_id: number }).datasett_id;
}

/** Feil i nettleserkonsollen og ufangede unntak i siden. */
function konsollfeil(page: Page): string[] {
  const feil: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error") feil.push(m.text());
  });
  page.on("pageerror", (e) => feil.push(e.message));
  return feil;
}

test("UJ-1: opplasting av en egen fil gir rapport, liste, graf og scenariotabell uten konsollfeil (F10)", async ({ page }) => {
  const feil = konsollfeil(page);
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();

  const navn = unikt("karis-salg");
  await lastOpp(page, navn, karisCsv());
  await expect(page.locator("[data-lasteboks]").getByRole("status")).toHaveText(KJORING_PAAGAAR);

  // Godkjent rapport med fokus, og det nye datasettet er valgt.
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible({ timeout: 60_000 });
  await expect(rapportOverskrift(page)).toBeFocused();
  await expect(rapportOverskrift(page)).toHaveText("✓ 3 produkter godkjent");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));

  // Listen i rekkefølgen fra API-et, første rad valgt.
  const id = await datasettMedNavn(page, navn);
  const produkter = (await (await page.request.get(`/api/datasets/${id}/products`)).json()) as {
    produkt_id: string;
  }[];
  const ider = produkter.map((p) => p.produkt_id);
  expect([...ider].sort()).toEqual(["K-1", "K-2", "K-3"]);
  const rader = liste(page).getByRole("option");
  await expect(rader).toHaveCount(3);
  expect(await rader.evaluateAll((r) => r.map((e) => e.getAttribute("data-produkt-id")))).toEqual(ider);
  await expect(rader.first()).toHaveAttribute("aria-selected", "true");

  // Graf og scenariotabell for valgt produkt, med tallene fra API-et.
  for (const produkt_id of [ider[0], ider[2]]) {
    if (produkt_id !== ider[0]) await liste(page).locator(`[data-produkt-id="${produkt_id}"]`).click();
    const detalj = (await (
      await page.request.get(`/api/datasets/${id}/products/${encodeURIComponent(produkt_id)}`)
    ).json()) as { scenariototal: { p50: number } };
    const graf = omraade(page, "graf");
    await expect(graf.getByRole("heading", { level: 2 })).toHaveText(`Prognose – ${produkt_id}`);
    await expect(graf.locator('[data-graf][role="img"]')).toHaveAttribute(
      "aria-label",
      new RegExp(`^Prognose for ${produkt_id}: historikk fra `),
    );
    await expect(graf.locator('[data-graf] path.recharts-curve').first()).toBeVisible();
    const tabell = omraade(page, "scenario").getByRole("table");
    await expect(tabell.locator("tbody tr")).toHaveCount(6);
    await expect(tabell.locator("tfoot th")).toHaveText("Sum");
    const p50 = new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 0 }).format(detalj.scenariototal.p50);
    await expect(tabell.locator("tfoot td").nth(1)).toHaveText(p50);
  }
  await expect(omraade(page, "backtest").getByRole("table")).toBeVisible();
  expect(feil).toEqual([]);
});

test("UJ-2: avvist fil, retting og ny opplasting", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  const foer = (await velger(page).textContent()) ?? "";

  await lastOpp(page, unikt("uj2-feil"), UJ2_FEIL_CSV);
  const rapport = omraade(page, "rapport");
  await expect(rapportOverskrift(page)).toBeFocused();
  await expect(rapportOverskrift(page)).toHaveText(`${AVVIST} · 2 feil`);
  await expect(rapport.locator("li")).toHaveText(UJ2_FEIL);
  // Forrige datasett står i hele dashbordet.
  await expect(velger(page)).toHaveText(foer);
  await expect(liste(page).getByRole("option").first()).toBeVisible();

  const rettet = unikt("uj2-rettet");
  await lastOpp(page, rettet, uj2RettetCsv());
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible({ timeout: 60_000 });
  await expect(rapportOverskrift(page)).toBeFocused();
  await expect(rapportOverskrift(page)).toHaveText("✓ 2 produkter godkjent · 2 flagget (kort historikk)");
  await expect(rapport.getByText(AVVIST)).toHaveCount(0);
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(rettet)} · `));
  await expect(liste(page).getByRole("option")).toHaveCount(2);
});

test("UJ-3: ETS taper står øverst, med detaljtabellen og WAPE-oversikten", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  const navn = unikt("uj3-ets-taper");
  await lastOpp(page, navn, readFileSync(ETS_TAPER_CSV));
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible({ timeout: 60_000 });
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));

  // Øverst i listen, valgt, med flagget.
  const foerste = liste(page).getByRole("option").first();
  await expect(foerste).toHaveAttribute("data-produkt-id", "ETS-TAPER");
  await expect(foerste).toHaveAttribute("aria-selected", "true");
  await expect(foerste.locator("[data-flagg]")).toHaveText("ETS taper");

  // Backtest med dommerlinjen, og detaljtabellen med Σ fra `metrikk`.
  const id = await datasettMedNavn(page, navn);
  const d = (await (await page.request.get(`/api/datasets/${id}/products/ETS-TAPER`)).json()) as {
    dommer: string;
    backtest: { sesongnaiv: { metrikk: { sum_faktisk: number; sum_avvik: number } } };
  };
  expect(d.dommer).toBe("ets_taper");
  await expect(omraade(page, "backtest").locator("[data-dommer]")).toHaveText("ETS taper mot baseline");
  await page.getByRole("button", { name: "Vis detaljer per opprinnelse (6)" }).click();
  const tabell = omraade(page, "detaljer").getByRole("table");
  await expect(tabell).toBeVisible();
  await expect(tabell.locator("tbody tr")).toHaveCount(6);
  const antall = new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 0 });
  await expect(tabell.locator("tfoot td").first()).toHaveText(
    antall.format(d.backtest.sesongnaiv.metrikk.sum_faktisk),
  );

  // WAPE-oversikten: ETS slår ikke baseline for det ene produktet.
  await expect(omraade(page, "wape")).toHaveText(/^Total WAPE: Sesongnaiv baseline .+ · ETS slår baseline for 0 av 1 produkter$/);
});

test("UJ-4: bytte til et eldre datasett viser det lagrede resultatet uten lasteboks og uten ny kjøring", async ({ page }) => {
  const eldre = unikt("uj4-eldre");
  const nyere = unikt("uj4-nyere");
  const eldreCsv = karisCsv().replace(/K-/g, "E-");
  await lastOppViaApi(page, eldre, eldreCsv);
  await lastOppViaApi(page, nyere, karisCsv());

  await page.goto("/");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(nyere)} · `));
  await expect(liste(page).getByRole("option").first()).toHaveAttribute("data-produkt-id", /^K-/);

  // Lasteboksen og en ny kjøring skal aldri vises under byttet.
  const poster: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST") poster.push(r.url());
  });
  await page.evaluate(() => {
    const status = document.querySelector("[data-lasteboks] [role=status]")!;
    new MutationObserver(() => {
      if ((status.textContent ?? "") !== "") document.documentElement.dataset.lasteboksSett = "ja";
    }).observe(status, { childList: true, characterData: true, subtree: true });
  });

  await velger(page).click();
  await page.getByRole("option", { name: new RegExp(`^${somRegex(eldre)} · `) }).click();
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(eldre)} · `));
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(rapportOverskrift(page)).toHaveText("✓ 3 produkter godkjent");
  await expect(liste(page).getByRole("option")).toHaveCount(3);
  await expect(liste(page).getByRole("option").first()).toHaveAttribute("data-produkt-id", /^E-/);
  await expect(liste(page).getByRole("option").first()).toHaveAttribute("aria-selected", "true");
  await expect(omraade(page, "graf").getByRole("heading", { level: 2 })).toHaveText(/^Prognose – E-/);
  await expect(omraade(page, "scenario").getByRole("table").locator("tbody tr")).toHaveCount(6);
  await expect(omraade(page, "wape")).toHaveText(/^Total WAPE: /);

  expect(poster).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.dataset.lasteboksSett ?? "nei")).toBe("nei");
  await expect(page.locator("[data-app-rot]")).not.toHaveAttribute("inert", /.*/);
});
