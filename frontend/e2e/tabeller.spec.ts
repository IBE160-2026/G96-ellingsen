import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test, type Locator, type Page, type Route } from "@playwright/test";

// Story 6.6: scenariotabell, backtest-tabell og detaljer per opprinnelse.
// Testene kjører mot ekte backend med seed (`syntetisk.csv`). Forventede tall
// leses fra API-et i testen og formateres her, uavhengig av `format.ts`.
// Tekstene er skrevet ordrett fra EXPERIENCE.md, DESIGN.md og
// beslutningsloggen, ikke lest fra koden (R2). Historikklengdene er konstanter
// fra `testdata/syntetisk.csv`: P-121 = 8, P-122 = 15, P-123 = 20 og
// P-101–P-120 = 36 måneder.

const INGEN_KONTAKT =
  "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.";
const SCENARIO_MERKNAD =
  "Totalene er summer av månedlige verdier. Det reelle spennet mellom Pessimistisk og Optimistisk er smalere enn det som vises.";
const INGEN_PROGNOSE = "Ingen prognose: under 12 måneders historikk";
const ETS_IKKE_BACKTESTET = "ETS er ikke backtestet (under 30 måneders historikk)";
const INGEN_BACKTEST_TABELL = "Ingen backtest (under 18 måneders historikk)";
const VIS_DETALJER = "Vis detaljer per opprinnelse (6)";
const SKJUL_DETALJER = "Skjul detaljer per opprinnelse";
const DOMMER: Record<string, string> = {
  ets_slaar: "ETS slår baseline",
  ets_taper: "ETS taper mot baseline",
  lik: "ETS og baseline har lik WAPE",
  kan_ikke_sammenlignes: "Kan ikke sammenlignes (WAPE er udefinert når faktisk salg er 0)",
};
const PRODUKTDETALJ = /\/api\/datasets\/\d+\/products\/[^/]+$/;
const ETS_TAPER_CSV = resolve(import.meta.dirname, "../../backend/tests/data/ets_taper.csv");

// Fargene fra DESIGN.md (*Colors*) som `rgb(...)`.
const SURFACE_SUBTLE = "rgb(246, 247, 248)";
const MUTED_FOREGROUND = "rgb(91, 98, 107)";
const FOREGROUND = "rgb(31, 35, 40)";
const BORDER = "rgb(217, 220, 224)";
const GRIDLINE = "rgb(236, 238, 240)";

type Metrikk = {
  antall_punkt: number;
  sum_faktisk: number;
  sum_avvik: number;
  wape: number | null;
  antall_treff: number;
  dekning: number;
};
type Punkt = {
  maaned: string;
  opprinnelse: string;
  faktisk: number;
  p10: number;
  p50: number;
  p90: number;
  avvik: number;
  i_spenn: boolean;
};
type Modell = { metrikk: Metrikk; punkter: Punkt[] };
type Detalj = {
  produkt_id: string;
  historikklengde: number;
  historikknivaa: string;
  prognosemodell: string | null;
  backtest_nivaa: "ingen" | "sesongnaiv" | "begge";
  dommer: string | null;
  prognose: { maaned: string; p10: number; p50: number; p90: number }[];
  scenariototal: { p10: number; p50: number; p90: number } | null;
  backtest: { sesongnaiv: Modell | null; ets: Modell | null };
};

// --- Uavhengig formatering --------------------------------------------------------

const antallFormat = new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 0 });
const wapeFormat = new Intl.NumberFormat("nb-NO", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});
const dekningFormat = new Intl.NumberFormat("nb-NO", { style: "percent", maximumFractionDigits: 0 });
const maanedFormat = new Intl.DateTimeFormat("nb-NO", { month: "short", year: "numeric", timeZone: "UTC" });

function antall(n: number): string {
  return antallFormat.format(n);
}
/** Udefinert WAPE er «–» med den skjulte teksten «udefinert». */
function wape(w: number | null): string {
  return w === null ? "–udefinert" : wapeFormat.format(w);
}
function dekning(d: number): string {
  return dekningFormat.format(d);
}
function maaned(iso: string): string {
  const [aar, mnd] = iso.split("-").map(Number);
  return maanedFormat.format(new Date(Date.UTC(aar, mnd - 1, 1)));
}
/** «1 234» → 1234. */
function tall(tekst: string): number {
  return Number(tekst.replace(/\s/g, ""));
}
function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}
function somRegex(tekst: string): string {
  return tekst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// --- Sider og områder ---------------------------------------------------------------

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}
function liste(page: Page) {
  return page.getByRole("listbox", { name: "Produkter, svakeste først" });
}
function rad(page: Page, produkt_id: string) {
  return liste(page).locator(`[data-produkt-id="${produkt_id}"]`);
}
function soek(page: Page) {
  return page.getByRole("textbox", { name: "Søk produkt-ID" });
}
function graf(page: Page) {
  return page.locator('[data-omraade="graf"]');
}
function grafOverskrift(page: Page) {
  return graf(page).getByRole("heading", { level: 2 });
}
function scenario(page: Page) {
  return page.locator('[data-omraade="scenario"]');
}
function backtest(page: Page) {
  return page.locator('[data-omraade="backtest"]');
}
function detaljer(page: Page) {
  return page.locator('[data-omraade="detaljer"]');
}
function detaljknapp(page: Page) {
  return backtest(page).getByRole("button", { name: /detaljer per opprinnelse/ });
}

/** Tekstene i hver rad (`th` og `td`) i en del av tabellen. */
async function celler(rader: Locator): Promise<string[][]> {
  const ut: string[][] = [];
  for (const r of await rader.all()) ut.push(await r.locator("th, td").allTextContents());
  return ut;
}

async function seedId(page: Page): Promise<number> {
  const svar = await page.request.get("/api/datasets");
  const alle = (await svar.json()) as { id: number; filnavn: string }[];
  const treff = alle.filter((d) => d.filnavn === "syntetisk.csv");
  expect(treff.length).toBeGreaterThan(0);
  return treff[treff.length - 1].id;
}

async function detaljFraApi(page: Page, id: number, produkt_id: string): Promise<Detalj> {
  const svar = await page.request.get(`/api/datasets/${id}/products/${encodeURIComponent(produkt_id)}`);
  expect(svar.status()).toBe(200);
  return (await svar.json()) as Detalj;
}

async function aapneSeed(page: Page) {
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  if (!((await velger(page).textContent()) ?? "").startsWith("syntetisk.csv · ")) {
    await velger(page).click();
    await page.getByRole("option", { name: /^syntetisk\.csv · / }).last().click();
  }
  await expect(velger(page)).toHaveText(/^syntetisk\.csv · /);
  await expect(liste(page).getByRole("option")).toHaveCount(24);
}

/** Klikker produktet og venter til graf og tabeller viser det. */
async function velgProdukt(page: Page, produkt_id: string) {
  await rad(page, produkt_id).click();
  await forventVist(page, produkt_id);
}

async function forventVist(page: Page, produkt_id: string) {
  await expect(grafOverskrift(page)).toHaveText(`Prognose – ${produkt_id}`);
  await expect(graf(page).locator('[data-graf-panel="klar"]')).toBeVisible();
  await expect(scenario(page).locator('[data-tilstand="klar"]')).toBeVisible();
  await expect(backtest(page).locator('[data-tilstand="klar"]')).toBeVisible();
}

// --- Forventede tabeller fra API-et -----------------------------------------------------

function scenarioRader(d: Detalj): string[][] {
  return d.prognose.map((p) => [maaned(p.maaned), antall(p.p10), antall(p.p50), antall(p.p90)]);
}
function scenarioSum(d: Detalj): string[] {
  return ["Sum", antall(d.scenariototal!.p10), antall(d.scenariototal!.p50), antall(d.scenariototal!.p90)];
}

/** Scenariotabellen viser produktet: caption, rader og sum fra API-et. */
async function forventScenario(page: Page, d: Detalj) {
  const tabell = scenario(page).getByRole("table");
  await expect(tabell.locator("caption")).toHaveText(`Scenarioer for ${d.produkt_id} per måned, med sum`);
  expect(await celler(tabell.locator("tbody tr"))).toEqual(scenarioRader(d));
  expect(await celler(tabell.locator("tfoot tr"))).toEqual([scenarioSum(d)]);
}

/** Backtest-tabellen for *begge*: caption, verdiene og dommerlinjen fra API-et. */
async function forventBacktestBegge(page: Page, d: Detalj) {
  expect(d.backtest_nivaa).toBe("begge");
  const tabell = backtest(page).getByRole("table");
  await expect(tabell.locator("caption")).toHaveText(
    `Backtest for ${d.produkt_id}, siste 6 måneder: sesongnaiv baseline og ETS`,
  );
  const b = d.backtest.sesongnaiv!.metrikk;
  const e = d.backtest.ets!.metrikk;
  expect(await celler(tabell.locator("tbody tr"))).toEqual([
    ["WAPE", wape(b.wape), wape(e.wape)],
    ["Intervalldekning", dekning(b.dekning), dekning(e.dekning)],
  ]);
  await expect(backtest(page).locator("[data-dommer]")).toHaveText(DOMMER[d.dommer!]);
}

// --- Scenariotabellen --------------------------------------------------------------------

test("scenariotabellen: navnene, P10/P50/P90 som undertekst, 6 rader, sum lik `scenariototal` og merknaden (F10, FR-12)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const d = await detaljFraApi(page, await seedId(page), "P-101");
  expect(d.prognose).toHaveLength(6);

  await expect(scenario(page).getByRole("heading", { level: 2 })).toHaveText("Scenarioer");
  const tabell = scenario(page).getByRole("table");
  await expect(tabell.getByRole("columnheader")).toHaveText([
    "Måned",
    "PessimistiskP10",
    "ForventetP50",
    "OptimistiskP90",
  ]);
  // Underteksten er 12 px og dempet. Scenarionavnet er hovedordet.
  for (const [i, p] of ["P10", "P50", "P90"].entries()) {
    const under = tabell.locator("thead th").nth(i + 1).locator("span");
    await expect(under).toHaveText(p);
    await expect(under).toHaveCSS("font-size", "12px");
    await expect(under).toHaveCSS("color", MUTED_FOREGROUND);
    await expect(under).toHaveCSS("display", "block");
  }
  await expect(tabell.locator("tbody tr")).toHaveCount(6);
  await forventScenario(page, d);

  // Sumraden i vekt 600 med kantlinje over.
  const sum = tabell.locator("tfoot tr");
  for (const celle of await sum.locator("th, td").all()) await expect(celle).toHaveCSS("font-weight", "600");
  await expect(sum).toHaveCSS("border-top-width", "1px");
  await expect(sum).toHaveCSS("border-top-color", BORDER);

  // Merknaden står under tabellen og er koblet med `aria-describedby`.
  const merknad = scenario(page).getByText(SCENARIO_MERKNAD, { exact: true });
  await expect(merknad).toBeVisible();
  const merknadId = await merknad.getAttribute("id");
  expect(merknadId).toBeTruthy();
  await expect(tabell).toHaveAttribute("aria-describedby", merknadId!);
  await expect(tabell).toHaveAccessibleDescription(SCENARIO_MERKNAD);
  const etter = await tabell.evaluate(
    (t, id) => !!(t.compareDocumentPosition(document.getElementById(id)!) & Node.DOCUMENT_POSITION_FOLLOWING),
    merknadId!,
  );
  expect(etter).toBe(true);
  await expect(merknad).toHaveCSS("font-size", "12px");
});

test("sumraden er `scenariototal` fra API-et, ikke summen av radene", async ({ page }) => {
  // I ekte data er summen av radene lik `scenariototal`. Her får svaret andre
  // totaler, så en sum regnet i frontend gir feil tall.
  await page.route(PRODUKTDETALJ, async (route: Route) => {
    const svar = await route.fetch();
    const json = (await svar.json()) as Detalj;
    if (json.scenariototal !== null) json.scenariototal = { p10: 1234, p50: 23456, p90: 345678 };
    await route.fulfill({ response: svar, json });
  });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const sum = scenario(page).getByRole("table").locator("tfoot tr");
  expect(await celler(sum)).toEqual([["Sum", antall(1234), antall(23456), antall(345678)]]);
});

test("nivå ingen: den faste teksten i stedet for radene, merknaden står, og ingen backtest", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-121");
  const d = await detaljFraApi(page, await seedId(page), "P-121");
  expect(d.historikknivaa).toBe("ingen");
  expect(d.historikklengde).toBe(8);

  await expect(scenario(page).getByRole("heading", { level: 2 })).toHaveText("Scenarioer");
  await expect(scenario(page).getByText(INGEN_PROGNOSE, { exact: true })).toBeVisible();
  await expect(scenario(page).getByText(SCENARIO_MERKNAD, { exact: true })).toBeVisible();
  await expect(scenario(page).getByRole("table")).toHaveCount(0);

  await expect(backtest(page).getByText(INGEN_BACKTEST_TABELL, { exact: true })).toBeVisible();
  await expect(backtest(page).getByRole("table")).toHaveCount(0);
  await expect(backtest(page).locator("[data-dommer]")).toHaveCount(0);
  await expect(detaljknapp(page)).toHaveCount(0);
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
});

// --- Backtest-tabellen --------------------------------------------------------------------

test("backtest for et *begge*-produkt: baseline før ETS, WAPE og Intervalldekning, «Mål» skjult og dommerlinjen", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const d = await detaljFraApi(page, await seedId(page), "P-101");

  await expect(backtest(page).getByRole("heading", { level: 2 })).toHaveText("Backtest (siste 6 måneder)");
  const tabell = backtest(page).getByRole("table");
  await expect(tabell.getByRole("columnheader")).toHaveText(["Mål", "Sesongnaiv baseline", "ETS"]);
  const maal = tabell.locator("thead th").first().locator("span");
  await expect(maal).toHaveText("Mål");
  await expect(maal).toHaveClass(/\bsr-only\b/);
  await expect(tabell.getByRole("rowheader")).toHaveText(["WAPE", "Intervalldekning"]);
  await forventBacktestBegge(page, d);

  // Dommerlinjen er tekst uten farge, under tabellen, og knappen står under den.
  const dommer = backtest(page).locator("[data-dommer]");
  await expect(dommer).toHaveCSS("color", FOREGROUND);
  const [tabellBoks, dommerBoks, knappBoks] = await Promise.all([
    tabell.boundingBox(),
    dommer.boundingBox(),
    detaljknapp(page).boundingBox(),
  ]);
  expect(dommerBoks!.y).toBeGreaterThanOrEqual(tabellBoks!.y + tabellBoks!.height);
  expect(knappBoks!.y).toBeGreaterThanOrEqual(dommerBoks!.y + dommerBoks!.height);
  await expect(detaljknapp(page)).toHaveText(VIS_DETALJER);
});

test("dommerlinjen velges fra `dommer`, ikke fra WAPE-tallene, og udefinert WAPE er «–» med «udefinert»", async ({ page }) => {
  await page.route(PRODUKTDETALJ, async (route: Route) => {
    const svar = await route.fetch();
    const json = (await svar.json()) as Detalj;
    if (json.produkt_id === "P-101") {
      // ETS har lavere WAPE enn baseline, men dommeren sier «lik».
      json.backtest.sesongnaiv!.metrikk.wape = 0.5;
      json.backtest.ets!.metrikk.wape = 0.1;
      json.dommer = "lik";
    }
    if (json.produkt_id === "P-102") {
      json.backtest.sesongnaiv!.metrikk.wape = null;
      json.backtest.ets!.metrikk.wape = null;
      json.dommer = "kan_ikke_sammenlignes";
    }
    await route.fulfill({ response: svar, json });
  });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const dommer = backtest(page).locator("[data-dommer]");
  await expect(dommer).toHaveText("ETS og baseline har lik WAPE");

  await velgProdukt(page, "P-102");
  await expect(dommer).toHaveText("Kan ikke sammenlignes (WAPE er udefinert når faktisk salg er 0)");
  const wapeRad = backtest(page).getByRole("table").locator("tbody tr").first();
  for (const celle of await wapeRad.locator("td").all()) {
    await expect(celle.locator('[aria-hidden="true"]')).toHaveText("–");
    await expect(celle.locator(".sr-only")).toHaveText("udefinert");
    await expect(celle).toHaveCSS("text-align", "right");
  }
});

test("bare baseline (20 mnd): baseline-kolonnen, ETS-kolonnen med teksten, ingen dommerlinje, detaljer bare med baseline (FR-21)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-123");
  const d = await detaljFraApi(page, await seedId(page), "P-123");
  expect(d.historikklengde).toBe(20);
  expect(d.backtest_nivaa).toBe("sesongnaiv");

  const tabell = backtest(page).getByRole("table");
  await expect(tabell.locator("caption")).toHaveText("Backtest for P-123, siste 6 måneder: sesongnaiv baseline");
  await expect(tabell.locator('thead th[scope="col"]')).toHaveText(["Mål", "Sesongnaiv baseline", "ETS"]);
  const b = d.backtest.sesongnaiv!.metrikk;
  expect(await celler(tabell.locator("tbody tr"))).toEqual([
    ["WAPE", wape(b.wape), ETS_IKKE_BACKTESTET],
    ["Intervalldekning", dekning(b.dekning)],
  ]);
  // Teksten spenner over begge cellene i ETS-kolonnen.
  await expect(tabell.getByRole("cell", { name: ETS_IKKE_BACKTESTET })).toHaveAttribute("rowspan", "2");
  await expect(backtest(page).locator("[data-dommer]")).toHaveCount(0);
  for (const tekst of Object.values(DOMMER)) await expect(backtest(page).getByText(tekst)).toHaveCount(0);

  await detaljknapp(page).click();
  const detalj = detaljer(page).getByRole("table");
  await expect(detalj.getByRole("columnheader")).toHaveText([
    "Måned",
    "Faktisk",
    "Baseline P50",
    "Baseline avvik",
    "Baseline i spenn",
  ]);
  const punkter = d.backtest.sesongnaiv!.punkter;
  expect(await celler(detalj.locator("tbody tr"))).toEqual(
    punkter.map((p) => [maaned(p.maaned), antall(p.faktisk), antall(p.p50), antall(p.avvik), p.i_spenn ? "ja" : "nei"]),
  );
  expect(await celler(detalj.locator("tfoot tr"))).toEqual([["Sum", antall(b.sum_faktisk), "", antall(b.sum_avvik), ""]]);
});

test("ingen backtest (15 mnd): scenariotabellen har rader, og backtest-panelet har bare den faste teksten (FR-21)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-122");
  const d = await detaljFraApi(page, await seedId(page), "P-122");
  expect(d.historikklengde).toBe(15);
  expect(d.backtest_nivaa).toBe("ingen");

  await forventScenario(page, d);
  await expect(scenario(page).getByRole("table").locator("tbody tr")).toHaveCount(6);
  await expect(backtest(page).getByText(INGEN_BACKTEST_TABELL, { exact: true })).toBeVisible();
  await expect(backtest(page).getByRole("table")).toHaveCount(0);
  await expect(backtest(page).locator("[data-dommer]")).toHaveCount(0);
  await expect(detaljknapp(page)).toHaveCount(0);
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
});

test("ETS taper: begge WAPE-tallene og «ETS taper mot baseline», og grafen viser fortsatt ETS (FR-17)", async ({ page }) => {
  const navn = unikt("ets_taper");
  const svar = await page.request.post("/api/datasets", {
    multipart: { fil: { name: navn, mimeType: "text/csv", buffer: readFileSync(ETS_TAPER_CSV) } },
  });
  expect(svar.status()).toBe(201);
  const { datasett_id } = (await svar.json()) as { datasett_id: number };

  await page.goto("/");
  if (!((await velger(page).textContent()) ?? "").startsWith(`${navn} · `)) {
    await velger(page).click();
    await page.getByRole("option", { name: new RegExp(`^${somRegex(navn)} · `) }).click();
  }
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await velgProdukt(page, "ETS-TAPER");
  const d = await detaljFraApi(page, datasett_id, "ETS-TAPER");
  expect(d.dommer).toBe("ets_taper");
  expect(d.prognosemodell).toBe("ets");

  await forventBacktestBegge(page, d);
  const wapeRad = backtest(page).getByRole("table").locator("tbody tr").first();
  expect(await wapeRad.locator("td").allTextContents()).toEqual([
    wape(d.backtest.sesongnaiv!.metrikk.wape),
    wape(d.backtest.ets!.metrikk.wape),
  ]);
  await expect(backtest(page).locator("[data-dommer]")).toHaveText("ETS taper mot baseline");
  await expect(graf(page).getByText("ETS · 6 måneder fram", { exact: true })).toBeVisible();
});

// --- Detaljer per opprinnelse ----------------------------------------------------------------

test("detaljer per opprinnelse: knappen, synlig caption, kolonnene, radene og summene fra `metrikk` (UX-DR19)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const d = await detaljFraApi(page, await seedId(page), "P-101");
  const b = d.backtest.sesongnaiv!;
  const e = d.backtest.ets!;

  const knapp = detaljknapp(page);
  await expect(knapp).toHaveText(VIS_DETALJER);
  await expect(knapp).toHaveAttribute("aria-expanded", "false");
  // Målet for `aria-controls` finnes i detaljområdet også før tabellen åpnes.
  const maalId = await knapp.getAttribute("aria-controls");
  expect(maalId).toBeTruthy();
  await expect(detaljer(page).locator(`[id="${maalId}"]`)).toHaveCount(1);
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
  await knapp.click();
  await expect(knapp).toHaveText(SKJUL_DETALJER);
  await expect(knapp).toHaveAttribute("aria-expanded", "true");
  const kontrollerer = await knapp.getAttribute("aria-controls");
  expect(kontrollerer).toBeTruthy();
  const tabell = page.locator(`[id="${kontrollerer}"]`).getByRole("table");
  await expect(tabell).toBeVisible();
  await expect(detaljer(page).getByRole("table")).toHaveCount(1);

  // Full bredde under begge tabellene.
  const [scenarioBoks, backtestBoks, detaljBoks, grafBoks] = await Promise.all([
    scenario(page).boundingBox(),
    backtest(page).boundingBox(),
    tabell.boundingBox(),
    graf(page).boundingBox(),
  ]);
  expect(detaljBoks!.y).toBeGreaterThanOrEqual(Math.max(scenarioBoks!.y + scenarioBoks!.height, backtestBoks!.y + backtestBoks!.height));
  // Story 6.8: detaljene er et panel med ramme og 16 px luft, som grafen. Panelet
  // har grafens bredde, og tabellen fyller kroppen.
  const panelBoks = (await detaljer(page).boundingBox())!;
  expect(panelBoks.width).toBeCloseTo(grafBoks!.width, 0);
  expect(detaljBoks!.width).toBeCloseTo(grafBoks!.width - 2 * 16 - 2 * 1, 0);

  // Den synlige overskriften, uten egen `<h2>`.
  const caption = tabell.locator("caption");
  await expect(caption).toHaveText(
    "Detaljer per opprinnelse – P-101. Avvik = |faktisk − P50|. WAPE = Σ avvik / Σ faktisk.",
  );
  await expect(caption).toBeVisible();
  await expect(caption).not.toHaveClass(/\bsr-only\b/);
  await expect(detaljer(page).getByRole("heading")).toHaveCount(0);

  await expect(tabell.getByRole("columnheader")).toHaveText([
    "Måned",
    "Faktisk",
    "Baseline P50",
    "Baseline avvik",
    "Baseline i spenn",
    "ETS P50",
    "ETS avvik",
    "ETS i spenn",
  ]);
  expect(b.punkter).toHaveLength(6);
  expect(await celler(tabell.locator("tbody tr"))).toEqual(
    b.punkter.map((p, i) => {
      const ep = e.punkter[i];
      expect(ep.maaned).toBe(p.maaned);
      return [
        maaned(p.maaned),
        antall(p.faktisk),
        antall(p.p50),
        antall(p.avvik),
        p.i_spenn ? "ja" : "nei",
        antall(ep.p50),
        antall(ep.avvik),
        ep.i_spenn ? "ja" : "nei",
      ];
    }),
  );
  expect(await celler(tabell.locator("tfoot tr"))).toEqual([
    ["Sum", antall(b.metrikk.sum_faktisk), "", antall(b.metrikk.sum_avvik), "", "", antall(e.metrikk.sum_avvik), ""],
  ]);

  // Knappen lukker igjen.
  await knapp.click();
  await expect(knapp).toHaveText(VIS_DETALJER);
  await expect(knapp).toHaveAttribute("aria-expanded", "false");
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
});

test("detaljknappen har pilikonet fra mockupen: ned når lukket, opp når åpen, skjult for skjermleseren", async ({ page }) => {
  // Stiene er de samme som i `key-dashbord.html` (chevron ned og opp, 14 px).
  const NED = "m6 9 6 6 6-6";
  const OPP = "m18 15-6-6-6 6";
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const knapp = detaljknapp(page);

  for (const [tekst, sti] of [
    [VIS_DETALJER, NED],
    [SKJUL_DETALJER, OPP],
  ] as const) {
    const ikon = knapp.locator("svg");
    await expect(ikon).toHaveCount(1);
    await expect(ikon).toHaveAttribute("aria-hidden", "true");
    await expect(ikon.locator("path")).toHaveAttribute("d", sti);
    await expect(ikon).toHaveCSS("width", "14px");
    await expect(ikon).toHaveCSS("height", "14px");
    // Ikonet står foran teksten, og navnet er bare teksten.
    expect(await knapp.evaluate((k) => k.firstElementChild?.tagName.toLowerCase())).toBe("svg");
    await expect(knapp).toHaveAccessibleName(tekst);
    await expect(knapp).toHaveText(tekst);
    if (tekst === VIS_DETALJER) await knapp.click();
  }
});

test("sumraden i detaljene er Σ fra `metrikk`, ikke summen av punktene", async ({ page }) => {
  await page.route(PRODUKTDETALJ, async (route: Route) => {
    const svar = await route.fetch();
    const json = (await svar.json()) as Detalj;
    if (json.backtest.sesongnaiv !== null) {
      json.backtest.sesongnaiv.metrikk.sum_faktisk = 98765;
      json.backtest.sesongnaiv.metrikk.sum_avvik = 4321;
    }
    if (json.backtest.ets !== null) json.backtest.ets.metrikk.sum_avvik = 5432;
    await route.fulfill({ response: svar, json });
  });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();
  const sum = detaljer(page).getByRole("table").locator("tfoot tr");
  expect(await celler(sum)).toEqual([["Sum", antall(98765), "", antall(4321), "", "", antall(5432), ""]]);
});

test("NFR-5: Σ avvik / Σ faktisk fra de viste cellene gir WAPE i backtest-tabellen", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();
  const tabell = detaljer(page).getByRole("table");
  const rader = await celler(tabell.locator("tbody tr"));
  const [sum] = await celler(tabell.locator("tfoot tr"));
  expect(rader).toHaveLength(6);

  // Sumraden stemmer med radene som vises.
  const sumFaktisk = rader.reduce((s, r) => s + tall(r[1]), 0);
  const sumBaseline = rader.reduce((s, r) => s + tall(r[3]), 0);
  const sumEts = rader.reduce((s, r) => s + tall(r[6]), 0);
  expect(tall(sum[1])).toBe(sumFaktisk);
  expect(tall(sum[3])).toBe(sumBaseline);
  expect(tall(sum[6])).toBe(sumEts);
  expect(sumFaktisk).toBeGreaterThan(0);

  // WAPE regnet etter, avrundet til én desimal, er lik cellen i backtest-tabellen.
  const wapeCeller = await backtest(page).getByRole("table").locator("tbody tr").first().locator("td").allTextContents();
  expect(wapeCeller).toEqual([wapeFormat.format(sumBaseline / sumFaktisk), wapeFormat.format(sumEts / sumFaktisk)]);
  // Dekningen er antall «ja» delt på 6.
  const dekningCeller = await backtest(page).getByRole("table").locator("tbody tr").nth(1).locator("td").allTextContents();
  expect(dekningCeller).toEqual([
    dekning(rader.filter((r) => r[4] === "ja").length / 6),
    dekning(rader.filter((r) => r[7] === "ja").length / 6),
  ]);
});

test("detaljtabellen forblir åpen ved bytte av produkt, og økten husker valget", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();
  await expect(detaljer(page).locator("caption")).toContainText("– P-101.");

  await velgProdukt(page, "P-102");
  await expect(detaljknapp(page)).toHaveText(SKJUL_DETALJER);
  await expect(detaljer(page).locator("caption")).toContainText("– P-102.");

  // Uten backtest er det ingen tabell og ingen knapp, men valget står.
  await velgProdukt(page, "P-122");
  await expect(detaljknapp(page)).toHaveCount(0);
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
  await velgProdukt(page, "P-103");
  await expect(detaljknapp(page)).toHaveText(SKJUL_DETALJER);
  await expect(detaljer(page).locator("caption")).toContainText("– P-103.");

  // Ved innlasting: åpen, og lukket etter «Skjul».
  await page.reload();
  await expect(detaljknapp(page)).toHaveText(SKJUL_DETALJER);
  await expect(detaljer(page).getByRole("table")).toBeVisible();
  await detaljknapp(page).click();
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
  await page.reload();
  await expect(detaljknapp(page)).toHaveText(VIS_DETALJER);
  await expect(detaljer(page).getByRole("table")).toHaveCount(0);
});

// --- Valg, søk, lasting og feil ------------------------------------------------------------

test("nytt valg med klikk og med pil ned oppdaterer grafens panelhode, scenariotabellen og backtest-tabellen (FR-19)", async ({ page }) => {
  await aapneSeed(page);
  const id = await seedId(page);
  await velgProdukt(page, "P-101");
  await forventScenario(page, await detaljFraApi(page, id, "P-101"));

  // Klikk.
  await velgProdukt(page, "P-102");
  const p102 = await detaljFraApi(page, id, "P-102");
  await forventScenario(page, p102);
  await forventBacktestBegge(page, p102);

  // Pil ned fra P-102 velger neste rad i listen.
  const ider = await liste(page).getByRole("option").evaluateAll((r) => r.map((e) => e.getAttribute("data-produkt-id")!));
  const neste = ider[ider.indexOf("P-102") + 1];
  expect(neste).toBeDefined();
  await expect(rad(page, "P-102")).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(rad(page, neste)).toHaveAttribute("aria-selected", "true");
  await forventVist(page, neste);
  const nesteDetalj = await detaljFraApi(page, id, neste);
  await forventScenario(page, nesteDetalj);
  await expect(backtest(page).getByRole("table").locator("caption")).toContainText(`Backtest for ${neste},`);
});

test("valgt produkt som søket fjerner fra listen, står i graf og tabeller, også ved *Søk uten treff* (FR-26)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();
  const d = await detaljFraApi(page, await seedId(page), "P-101");

  for (const sok of ["P-11", "xyz"]) {
    await soek(page).fill(sok);
    await expect(rad(page, "P-101")).toHaveCount(0);
    if (sok === "xyz") await expect(page.getByText("Ingen produkter matcher «xyz».", { exact: true })).toBeVisible();
    await expect(grafOverskrift(page)).toHaveText("Prognose – P-101");
    await forventScenario(page, d);
    await forventBacktestBegge(page, d);
    await expect(detaljer(page).locator("caption")).toContainText("– P-101.");
  }
});

test("feil i produktdetaljen gir tomme tabeller, feilen i grafen og ingen *Ingen kontakt*", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();
  await expect(detaljer(page).getByRole("table")).toBeVisible();

  await page.route(PRODUKTDETALJ, (route: Route) =>
    route.fulfill({ status: 500, contentType: "application/json", body: '{"detail":"feil"}' }),
  );
  await rad(page, "P-102").click();
  await expect(graf(page).locator("[data-graf-feil]")).toContainText("Kunne ikke hente data for P-102");
  // Panelhodene står, og området under er tomt (beslutningsloggen 2026-12-09).
  // Teksten i området er nøyaktig overskriften, og det finnes ingen tabell,
  // `Skeleton`, `aria-busy`, knapp eller egen feiltekst.
  for (const [omraade, overskrift] of [
    [scenario(page), "Scenarioer"],
    [backtest(page), "Backtest (siste 6 måneder)"],
  ] as const) {
    await expect(omraade.getByRole("heading", { level: 2 })).toHaveText(overskrift);
    await expect(omraade).toHaveText(overskrift);
    await expect(omraade.getByRole("table")).toHaveCount(0);
    await expect(omraade.locator('[data-slot="skeleton"]')).toHaveCount(0);
    await expect(omraade.locator('[aria-busy="true"]')).toHaveCount(0);
    await expect(omraade.getByRole("button")).toHaveCount(0);
  }
  // Detaljområdet har ingen overskrift, så det er helt tomt.
  await expect(detaljer(page).locator("*")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Prøv igjen" })).toHaveCount(1);
  await expect(graf(page).getByRole("button", { name: "Prøv igjen" })).toHaveCount(1);
  await expect(page.getByText(INGEN_KONTAKT)).toHaveCount(0);
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
});

test("treg detalj: forrige produkt står i minst 150 ms, så `Skeleton` med `aria-busy` i tabellene", async ({ page }) => {
  let slipp: () => void = () => {};
  const sperre = new Promise<void>((r) => (slipp = r));
  await page.route(/\/api\/datasets\/\d+\/products\/P-102$/, async (route: Route) => {
    await sperre;
    await route.continue();
  });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();

  // Fra klikket til `aria-busy` registreres caption-teksten i hvert område ved
  // hver endring i siden, så et panel som er tomt eller viser noe annet enn
  // forrige produkt i de 150 ms, blir oppdaget.
  await page.evaluate(() => {
    const w = window as unknown as { klikk?: number; opptatt?: Record<string, number>; foer?: Record<string, string[]> };
    w.opptatt = {};
    w.foer = { scenario: [], backtest: [], detaljer: [] };
    document.addEventListener("click", () => (w.klikk ??= performance.now()), { capture: true });
    new MutationObserver(() => {
      if (w.klikk === undefined) return;
      for (const omraade of ["scenario", "backtest", "detaljer"]) {
        if (w.opptatt![omraade] !== undefined) continue;
        if (document.querySelector(`[data-omraade="${omraade}"] [aria-busy="true"]`)) {
          w.opptatt![omraade] = performance.now();
          continue;
        }
        const tekst = document.querySelector(`[data-omraade="${omraade}"] caption`)?.textContent ?? "(ingen caption)";
        if (!w.foer![omraade].includes(tekst)) w.foer![omraade].push(tekst);
      }
    }).observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
  });
  await rad(page, "P-102").click();

  for (const omraade of [scenario(page), backtest(page), detaljer(page)]) {
    const opptatt = omraade.locator('[aria-busy="true"]');
    await expect(opptatt).toBeVisible();
    await expect(opptatt.locator('[data-slot="skeleton"]').first()).toBeVisible();
    await expect(omraade.getByRole("table")).toHaveCount(0);
  }
  const { klikk, opptatt, foer } = await page.evaluate(() => {
    const w = window as unknown as { klikk: number; opptatt: Record<string, number>; foer: Record<string, string[]> };
    return { klikk: w.klikk, opptatt: w.opptatt, foer: w.foer };
  });
  for (const omraade of ["scenario", "backtest", "detaljer"]) {
    expect(opptatt[omraade] - klikk).toBeGreaterThanOrEqual(150);
  }
  // Fram til `aria-busy` viste tabellene forrige produkt, P-101.
  expect(foer).toEqual({
    scenario: ["Scenarioer for P-101 per måned, med sum"],
    backtest: ["Backtest for P-101, siste 6 måneder: sesongnaiv baseline og ETS"],
    detaljer: ["Detaljer per opprinnelse – P-101. Avvik = |faktisk − P50|. WAPE = Σ avvik / Σ faktisk."],
  });

  slipp();
  await forventVist(page, "P-102");
  await expect(page.locator('main [aria-busy="true"]')).toHaveCount(0);
  await expect(scenario(page).locator("caption")).toHaveText("Scenarioer for P-102 per måned, med sum");
  await expect(detaljer(page).locator("caption")).toContainText("– P-102.");
});

test("*Datasett byttes*: tabellene viser `Skeleton` med `aria-busy`, så første produkt i det nye datasettet", async ({ page }) => {
  // 20 måneder (2024-06–2026-01) gir baseline-backtest, så detaljene kan åpnes.
  const rader = ["produkt_id,maaned,antall"];
  for (let i = 0; i < 20; i++) {
    const indeks = 2024 * 12 + 5 + i;
    rader.push(`P-X,${Math.floor(indeks / 12)}-${String((indeks % 12) + 1).padStart(2, "0")},${50 + i}`);
  }
  const svar = await page.request.post("/api/datasets", {
    multipart: { fil: { name: unikt("bytte"), mimeType: "text/csv", buffer: Buffer.from(rader.join("\n") + "\n", "utf8") } },
  });
  expect(svar.status()).toBe(201);
  const seed = await seedId(page);
  const foerste = ((await (await page.request.get(`/api/datasets/${seed}/products`)).json()) as { produkt_id: string }[])[0]
    .produkt_id;

  await page.goto("/");
  await forventVist(page, "P-X");
  await detaljknapp(page).click();
  await expect(detaljer(page).getByRole("table")).toBeVisible();

  let slipp: () => void = () => {};
  const sperre = new Promise<void>((r) => (slipp = r));
  await page.route(new RegExp(`/api/datasets/${seed}/products$`), async (route: Route) => {
    await sperre;
    await route.continue();
  });
  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).last().click();

  for (const omraade of [scenario(page), backtest(page), detaljer(page)]) {
    const opptatt = omraade.locator('[aria-busy="true"]');
    await expect(opptatt).toBeVisible();
    await expect(opptatt.locator('[data-slot="skeleton"]')).toHaveCount(1);
    await expect(omraade.getByRole("table")).toHaveCount(0);
    await expect(omraade.getByText(INGEN_BACKTEST_TABELL)).toHaveCount(0);
  }

  slipp();
  await forventVist(page, foerste);
  await expect(scenario(page).locator('[aria-busy="true"]')).toHaveCount(0);
  await expect(backtest(page).locator('[aria-busy="true"]')).toHaveCount(0);
  await expect(detaljer(page).locator('[aria-busy="true"]')).toHaveCount(0);
  await expect(detaljer(page).locator("caption")).toContainText(`– ${foerste}.`);
});

// --- Tabellenes oppbygning (UX-DR26) og stil (DESIGN.md) ---------------------------------------

test("tabellene har `<caption>`, riktige `scope`, høyrejusterte tall med `tabular-nums`, og er ikke tabstopp", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await detaljknapp(page).click();

  const tabeller = [
    scenario(page).getByRole("table"),
    backtest(page).getByRole("table"),
    detaljer(page).getByRole("table"),
  ];
  for (const tabell of tabeller) {
    await expect(tabell.locator("caption")).toHaveCount(1);
    await expect(tabell.locator("caption")).not.toBeEmpty();
    // Hodet: bare `scope="col"`. Radene og «Sum»: første celle er `th scope="row"`.
    const hode = tabell.locator("thead th");
    expect(await hode.count()).toBeGreaterThan(0);
    await expect(tabell.locator('thead th:not([scope="col"])')).toHaveCount(0);
    await expect(tabell.locator("thead td")).toHaveCount(0);
    for (const r of await tabell.locator("tbody tr, tfoot tr").all()) {
      await expect(r.locator("> :first-child")).toHaveJSProperty("tagName", "TH");
      await expect(r.locator("> :first-child")).toHaveAttribute("scope", "row");
      await expect(r.locator("th")).toHaveCount(1);
    }
    // Tall høyrejustert med `tabular-nums`, 13 px, hode i `surface-subtle`.
    await expect(tabell).toHaveCSS("font-size", "13px");
    await expect(tabell).toHaveCSS("font-variant-numeric", "tabular-nums");
    await expect(tabell.locator("thead tr")).toHaveCSS("background-color", SURFACE_SUBTLE);
    for (const celle of await tabell.locator("tbody td").all()) {
      if (/^[\d\s%,–]+$|udefinert$/.test((await celle.textContent()) ?? "")) {
        await expect(celle).toHaveCSS("text-align", "right");
      }
    }
    // Ikke tabstopp.
    expect(await tabell.getAttribute("tabindex")).toBeNull();
    await expect(tabell.locator("[tabindex]")).toHaveCount(0);
  }
  // `gridline` mellom radene.
  await expect(scenario(page).getByRole("table").locator("tbody tr").first()).toHaveCSS("border-bottom-color", GRIDLINE);
  await expect(scenario(page).locator("caption")).toHaveClass(/\bsr-only\b/);
  await expect(backtest(page).locator("caption")).toHaveClass(/\bsr-only\b/);
  await expect(scenario(page).getByRole("table").locator("tfoot th")).toHaveText("Sum");
  await expect(detaljer(page).getByRole("table").locator("tfoot th")).toHaveText("Sum");

  // Tab fra knappen for detaljer går aldri inn i en tabell, heller ikke i
  // detaljtabellen rett etter knappen.
  await detaljknapp(page).focus();
  await expect(detaljknapp(page)).toBeFocused();
  for (let i = 0; i < 20; i++) {
    await page.keyboard.press("Tab");
    const iTabell = await page.evaluate(() => document.activeElement?.closest("table") !== null);
    expect(iTabell).toBe(false);
  }
});
