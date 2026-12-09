import { expect, test, type Page, type Route } from "@playwright/test";

// Story 6.5: graf med historikk, prognose og spenn. Testene kjører mot ekte
// backend med seed (`syntetisk.csv`). Forventede tall og summer leses fra
// API-et i testen. Tekstene er skrevet ordrett fra EXPERIENCE.md, DESIGN.md og
// beslutningsloggen, ikke lest fra koden. Datoene for P-121 er konstanter fra
// `testdata/syntetisk.csv` (R2).

const HARDT = "\u00a0";
const INGEN_KONTAKT =
  "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.";
const INGEN_PROGNOSE = "Ingen prognose: under 12 måneders historikk";
const PRODUKTDETALJ = /\/api\/datasets\/\d+\/products\/[^/]+$/;

const FARGE_HISTORIKK = "var(--color-chart-history)";
const FARGE_PROGNOSE = "var(--color-chart-forecast)";
const FARGE_BAAND = "var(--color-chart-band)";
const FARGE_KANT = "var(--color-chart-band-edge)";
const FARGE_HORISONT = "var(--color-chart-horizon)";

type Detalj = {
  produkt_id: string;
  historikknivaa: string;
  prognosemodell: string | null;
  historikk: { maaned: string; antall: number; utfylt: boolean }[];
  prognose: { maaned: string; p10: number; p50: number; p90: number }[];
  scenariototal: { p10: number; p50: number; p90: number } | null;
};

/** Uavhengig av `format.ts`: hardt mellomrom som tusenskille. */
const antall = new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 0 });
const maanedFormat = new Intl.DateTimeFormat("nb-NO", {
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
function maaned(iso: string): string {
  const [aar, mnd] = iso.split("-").map(Number);
  return maanedFormat.format(new Date(Date.UTC(aar, mnd - 1, 1)));
}

function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}

function liste(page: Page) {
  return page.getByRole("listbox", { name: "Produkter, svakeste først" });
}

function rad(page: Page, produkt_id: string) {
  return liste(page).locator(`[data-produkt-id="${produkt_id}"]`);
}

function omraade(page: Page) {
  return page.locator('[data-omraade="graf"]');
}

/** Elementet med `role="img"` og navnet. SVG-en inni er bare grafikk. */
function graf(page: Page) {
  return omraade(page).locator('[data-graf][role="img"]');
}

function overskrift(page: Page) {
  return omraade(page).getByRole("heading", { level: 2 });
}

function sti(page: Page, farge: string) {
  return graf(page).locator(`path.recharts-curve[stroke="${farge}"]`);
}

/** Punktene i en `d`-streng fra Recharts («M48,185L64.3,187.5…»). */
function punkter(d: string): [number, number][] {
  const tall = (d.match(/-?\d+(?:\.\d+)?(?:e-?\d+)?/g) ?? []).map(Number);
  const par: [number, number][] = [];
  for (let i = 0; i + 1 < tall.length; i += 2) par.push([tall[i], tall[i + 1]]);
  return par;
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

/** Åpner siden og velger seed-datasettet, uansett hva som er nyest. */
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

async function velgProdukt(page: Page, produkt_id: string) {
  await rad(page, produkt_id).click();
  await expect(overskrift(page)).toHaveText(`Prognose – ${produkt_id}`);
  await expect(omraade(page).locator('[data-graf-panel="klar"]')).toBeVisible();
}

/** Laster opp direkte mot API-et. Det nye datasettet er nyest og blir valgt. */
async function lastOppViaApi(page: Page, navn: string, innhold: string) {
  const svar = await page.request.post("/api/datasets", {
    multipart: { fil: { name: navn, mimeType: "text/csv", buffer: Buffer.from(innhold, "utf8") } },
  });
  expect(svar.status()).toBe(201);
}

test("ets-produkt: linje, stiplet P50, bånd, markør og panelhode (F10)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const detalj = await detaljFraApi(page, await seedId(page), "P-101");
  expect(detalj.historikknivaa).toBe("ets");

  await expect(omraade(page).getByText("ETS · 6 måneder fram", { exact: true })).toBeVisible();

  // Historikken heltrukket 2 px, P50 stiplet 2 px (6 4), kantene 1 px heltrukket.
  await expect(sti(page, FARGE_HISTORIKK)).toHaveCount(1);
  await expect(sti(page, FARGE_HISTORIKK)).toHaveAttribute("stroke-width", "2");
  expect(await sti(page, FARGE_HISTORIKK).getAttribute("stroke-dasharray")).toBeNull();
  await expect(sti(page, FARGE_PROGNOSE)).toHaveCount(1);
  await expect(sti(page, FARGE_PROGNOSE)).toHaveAttribute("stroke-width", "2");
  await expect(sti(page, FARGE_PROGNOSE)).toHaveAttribute("stroke-dasharray", "6 4");
  await expect(sti(page, FARGE_KANT)).toHaveCount(2);
  for (const kant of await sti(page, FARGE_KANT).all()) {
    await expect(kant).toHaveAttribute("stroke-width", "1");
    expect(await kant.getAttribute("stroke-dasharray")).toBeNull();
  }
  const baand = graf(page).locator(`path.recharts-area-area[fill="${FARGE_BAAND}"]`);
  await expect(baand).toHaveCount(1);

  // Historikken har ett punkt per måned, og P50 har siste faktiske + 6.
  const historikk = punkter((await sti(page, FARGE_HISTORIKK).getAttribute("d")) ?? "");
  const p50 = punkter((await sti(page, FARGE_PROGNOSE).getAttribute("d")) ?? "");
  expect(historikk).toHaveLength(detalj.historikk.length);
  expect(detalj.prognose).toHaveLength(6);
  expect(p50).toHaveLength(7);

  // P50 og båndet starter i siste faktiske punkt, så kurven henger sammen.
  const siste = historikk[historikk.length - 1];
  expect(p50[0][0]).toBeCloseTo(siste[0], 1);
  expect(p50[0][1]).toBeCloseTo(siste[1], 1);
  const baandPunkter = punkter((await baand.getAttribute("d")) ?? "");
  expect(baandPunkter[0][0]).toBeCloseTo(siste[0], 1);
  expect(baandPunkter[0][1]).toBeCloseTo(siste[1], 1);
  for (const kant of await sti(page, FARGE_KANT).all()) {
    const start = punkter((await kant.getAttribute("d")) ?? "")[0];
    expect(start[0]).toBeCloseTo(siste[0], 1);
    expect(start[1]).toBeCloseTo(siste[1], 1);
  }

  // Markøren står ved første prognosemåned, med «Prognose →» og → `aria-hidden`.
  const markoer = graf(page).locator(".recharts-reference-line line");
  await expect(markoer).toHaveCount(1);
  await expect(markoer).toHaveAttribute("stroke", FARGE_HORISONT);
  await expect(markoer).toHaveAttribute("stroke-width", "1");
  const markoerX = Number(await markoer.getAttribute("x1"));
  expect(markoerX).toBeCloseTo(p50[1][0], 1);
  const etikett = graf(page).locator(".recharts-reference-line text");
  await expect(etikett).toHaveText("Prognose →");
  await expect(etikett.locator('tspan[aria-hidden="true"]')).toHaveText("→");

  // Y-aksen fra 0 og bare horisontalt rutenett.
  const yVerdier = await graf(page)
    .locator(".recharts-yAxis-tick-labels text")
    .allTextContents();
  expect(yVerdier.length).toBeGreaterThan(1);
  expect(Math.min(...yVerdier.map((t) => Number(t.replace(/\s/g, ""))))).toBe(0);
  await expect(graf(page).locator(".recharts-cartesian-grid-horizontal line").first()).toBeAttached();
  await expect(graf(page).locator(".recharts-cartesian-grid-vertical")).toHaveCount(0);

  // Forklaringen under grafen.
  const forklaring = omraade(page).locator("[data-graf-forklaring]");
  await expect(forklaring).toContainText("Historikk");
  await expect(forklaring).toContainText("Forventet (P50)");
  await expect(forklaring).toContainText("Spenn Pessimistisk–Optimistisk (P10–P90)");
  await expect(forklaring.locator('line[stroke-dasharray="6 4"]')).toHaveCount(1);
});

test("y-aksen har runde verdier: like steg på 1, 2 eller 5 × 10^n fra 0, og toppen rekker over dataene", async ({ page }) => {
  await aapneSeed(page);
  const id = await seedId(page);
  for (const produkt_id of ["P-101", "P-121", "P-122"]) {
    await velgProdukt(page, produkt_id);
    const detalj = await detaljFraApi(page, id, produkt_id);
    const maks = Math.max(...detalj.historikk.map((h) => h.antall), ...detalj.prognose.map((p) => p.p90));
    const verdier = (await graf(page).locator(".recharts-yAxis-tick-labels text").allTextContents()).map((t) =>
      Number(t.replace(/\s/g, "")),
    );
    expect(verdier[0]).toBe(0);
    const steg = verdier[1] - verdier[0];
    for (let i = 1; i < verdier.length; i++) expect(verdier[i] - verdier[i - 1]).toBe(steg);
    const tierpotens = 10 ** Math.floor(Math.log10(steg));
    expect([1, 2, 5]).toContain(steg / tierpotens);
    expect(verdier[verdier.length - 1]).toBeGreaterThanOrEqual(maks);
  }
});

test("sesongnaiv-produkt: panelhodet sier «Sesongnaiv baseline · 6 måneder fram»", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-122");
  const detalj = await detaljFraApi(page, await seedId(page), "P-122");
  expect(detalj.historikk).toHaveLength(15);
  expect(detalj.prognosemodell).toBe("sesongnaiv");
  await expect(omraade(page).getByText("Sesongnaiv baseline · 6 måneder fram", { exact: true })).toBeVisible();
  await expect(omraade(page).getByText("ETS · 6 måneder fram")).toHaveCount(0);
});

test("nivå ingen: bare historikk og den faste teksten, ingen undertekst (FR-20)", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-121");
  await expect(graf(page)).toHaveAttribute(
    "aria-label",
    "Historikk for P-121 fra mars 2026 til okt. 2026. Ingen prognose: under 12 måneders historikk.",
  );
  await expect(omraade(page).getByText(INGEN_PROGNOSE, { exact: true })).toBeVisible();
  await expect(omraade(page).locator("[data-graf-undertekst]")).toHaveCount(0);
  await expect(omraade(page).getByText("6 måneder fram")).toHaveCount(0);
  await expect(sti(page, FARGE_HISTORIKK)).toHaveCount(1);
  expect(punkter((await sti(page, FARGE_HISTORIKK).getAttribute("d")) ?? "")).toHaveLength(8);
  await expect(sti(page, FARGE_PROGNOSE)).toHaveCount(0);
  await expect(sti(page, FARGE_KANT)).toHaveCount(0);
  await expect(graf(page).locator(".recharts-area")).toHaveCount(0);
  await expect(graf(page).locator(".recharts-reference-line")).toHaveCount(0);
  const forklaring = omraade(page).locator("[data-graf-forklaring]");
  await expect(forklaring).toHaveText("Historikk");
});

test("`aria-label` har summene fra `scenariototal` i API-et, og grafen kan ikke fokuseres", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const detalj = await detaljFraApi(page, await seedId(page), "P-101");
  const total = detalj.scenariototal!;
  const fra = maaned(detalj.historikk[0].maaned);
  const til = maaned(detalj.historikk[detalj.historikk.length - 1].maaned);
  expect(fra).toBe("nov. 2023");
  await expect(graf(page)).toHaveAttribute(
    "aria-label",
    `Prognose for P-101: historikk fra ${fra} til ${til}, Forventet ${antall.format(total.p50)} over 6 måneder, spenn ${antall.format(total.p10)}–${antall.format(total.p90)}.`,
  );
  // Ingen tabstopp i grafen, og ingen piltaster. Recharts setter selv
  // `tabindex="-1"` på lagene, og de er ikke tabstopp.
  expect(await graf(page).getAttribute("tabindex")).toBeNull();
  await expect(graf(page).locator('[tabindex]:not([tabindex="-1"])')).toHaveCount(0);
  await page.locator("body").focus();
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press("Tab");
    const inni = await graf(page).evaluate((g) => g.contains(document.activeElement));
    expect(inni).toBe(false);
  }
});

test("`aria-label` bruker `scenariototal`, ikke en sum regnet av prognosen", async ({ page }) => {
  // Summen av prognosemånedene er lik `scenariototal` i ekte data. Her får
  // svaret andre totaler, så en sum regnet i frontend gir feil tekst.
  await page.route(PRODUKTDETALJ, async (route: Route) => {
    const svar = await route.fetch();
    const json = (await svar.json()) as Detalj;
    if (json.scenariototal !== null) json.scenariototal = { p10: 1234, p50: 23456, p90: 345678 };
    await route.fulfill({ response: svar, json });
  });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await expect(graf(page)).toHaveAttribute(
    "aria-label",
    new RegExp(`Forventet 23${HARDT}456 over 6 måneder, spenn 1${HARDT}234–345${HARDT}678\\.$`),
  );
});

test("tooltipen viser «Faktisk» for historikk og scenarioene for prognosen, og Esc skjuler den", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const detalj = await detaljFraApi(page, await seedId(page), "P-101");
  const rute = await graf(page).locator(".recharts-cartesian-grid").boundingBox();
  expect(rute).not.toBeNull();
  const tips = omraade(page).locator("[data-graf-tooltip]");

  // Første måned (historikk).
  await page.mouse.move(rute!.x + 2, rute!.y + rute!.height / 2);
  await expect(tips).toBeVisible();
  const foerste = detalj.historikk[0];
  await expect(tips).toContainText(maaned(foerste.maaned));
  await expect(tips).toContainText(`Faktisk${antall.format(foerste.antall)}`);
  await expect(tips).not.toContainText("Forventet");

  // Siste måned (prognose): tallene uendret fra API-et.
  await page.mouse.move(rute!.x + rute!.width - 2, rute!.y + rute!.height / 2);
  const siste = detalj.prognose[detalj.prognose.length - 1];
  await expect(tips).toContainText(maaned(siste.maaned));
  await expect(tips).toContainText(`Pessimistisk${antall.format(siste.p10)}`);
  await expect(tips).toContainText(`Forventet${antall.format(siste.p50)}`);
  await expect(tips).toContainText(`Optimistisk${antall.format(siste.p90)}`);
  await expect(tips).not.toContainText("Faktisk");

  // Esc skjuler tooltipen til neste pekerbevegelse.
  await page.keyboard.press("Escape");
  await expect(tips).toHaveCount(0);
  await page.waitForTimeout(300);
  await expect(tips).toHaveCount(0);
  await page.mouse.move(rute!.x + rute!.width - 4, rute!.y + rute!.height / 2);
  await expect(tips).toBeVisible();
});

test("grafen har ingen animasjon: P50-banen er lik ved visning og 500 ms senere", async ({ page }) => {
  await aapneSeed(page);
  await rad(page, "P-101").click();
  const p50 = sti(page, FARGE_PROGNOSE);
  await expect(p50).toHaveCount(1);
  // Recharts tegner linjer inn ved å endre `stroke-dasharray`, ikke `d`, så
  // også streken sjekkes: P50 er «6 4» og historikken heltrukket hele tiden.
  const historikk = sti(page, FARGE_HISTORIKK);
  const foer = await p50.getAttribute("d");
  expect(await p50.getAttribute("stroke-dasharray")).toBe("6 4");
  expect(await historikk.getAttribute("stroke-dasharray")).toBeNull();
  await page.waitForTimeout(500);
  expect(await p50.getAttribute("d")).toBe(foer);
  expect(await p50.getAttribute("stroke-dasharray")).toBe("6 4");
  expect(await historikk.getAttribute("stroke-dasharray")).toBeNull();
  // Uten animasjon har banen alle 7 punktene fra første visning.
  expect(punkter(foer ?? "")).toHaveLength(7);
});

test("høyden er 360 px, og 300 px når vinduet er lavere enn 800 px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  expect((await graf(page).boundingBox())!.height).toBe(360);
  await page.setViewportSize({ width: 1280, height: 720 });
  await expect.poll(async () => (await graf(page).boundingBox())!.height).toBe(300);
});

test("historikktabellen: nyeste øverst, «(fylt inn)», og åpen ved bytte av produkt og innlasting", async ({ page }) => {
  // P-H mangler 2025-05 og 2025-09, som fylles inn med 0. P-I er komplett.
  const rader = ["produkt_id,maaned,antall"];
  for (let i = 1; i <= 13; i++) {
    const m = i <= 12 ? `2025-${String(i).padStart(2, "0")}` : "2026-01";
    if (m !== "2025-05" && m !== "2025-09") rader.push(`P-H,${m},${100 + i}`);
    rader.push(`P-I,${m},${200 + i}`);
  }
  await lastOppViaApi(page, unikt("hull"), rader.join("\n") + "\n");

  await page.goto("/");
  await expect(liste(page).getByRole("option")).toHaveCount(2);
  await velgProdukt(page, "P-H");

  const knapp = omraade(page).getByRole("button", { name: "Vis historikk som tabell" });
  await knapp.click();
  await expect(omraade(page).getByRole("button", { name: "Skjul historikktabell" })).toBeVisible();
  const tabell = omraade(page).getByRole("table");
  await expect(tabell.getByRole("columnheader")).toHaveText(["Måned", "Faktisk"]);
  const tabellrader = tabell.locator("tbody tr");
  await expect(tabellrader).toHaveCount(13);
  await expect(tabellrader.first()).toHaveText(/^jan\. 2026\s*113$/);
  await expect(tabellrader.last()).toHaveText(/^jan\. 2025\s*101$/);
  await expect(tabell.getByRole("row", { name: /mai 2025/ }).getByRole("cell")).toHaveText("0 (fylt inn)");
  await expect(tabell.getByRole("row", { name: /sep\. 2025/ }).getByRole("cell")).toHaveText("0 (fylt inn)");
  await expect(tabell.getByRole("row", { name: /juni 2025/ }).getByRole("cell")).toHaveText("106");

  // Bytte av produkt: tabellen er fortsatt åpen.
  await velgProdukt(page, "P-I");
  await expect(omraade(page).getByRole("button", { name: "Skjul historikktabell" })).toBeVisible();
  await expect(omraade(page).getByRole("table").locator("tbody tr").first()).toHaveText(/jan\. 2026\s*213$/);

  // Økten husker den åpne tabellen ved innlasting, og lukket etter «Skjul».
  await page.reload();
  await expect(omraade(page).locator('[data-graf-panel="klar"]')).toBeVisible();
  await expect(omraade(page).getByRole("button", { name: "Skjul historikktabell" })).toBeVisible();
  await expect(omraade(page).getByRole("table")).toBeVisible();
  await omraade(page).getByRole("button", { name: "Skjul historikktabell" }).click();
  await expect(omraade(page).getByRole("table")).toHaveCount(0);
  await page.reload();
  await expect(omraade(page).locator('[data-graf-panel="klar"]')).toBeVisible();
  await expect(omraade(page).getByRole("button", { name: "Vis historikk som tabell" })).toBeVisible();
  await expect(omraade(page).getByRole("table")).toHaveCount(0);
});

test("historikkknappen har pilikonet fra mockupen: ned når lukket, opp når åpen, skjult for skjermleseren", async ({ page }) => {
  // Stiene er de samme som i `key-dashbord.html` (chevron ned og opp, 14 px).
  const NED = "m6 9 6 6 6-6";
  const OPP = "m18 15-6-6-6 6";
  const VIS = "Vis historikk som tabell";
  const SKJUL = "Skjul historikktabell";
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const knapp = omraade(page).locator("button", { hasText: /historikk/ });
  await expect(knapp).toHaveCount(1);

  for (const [tekst, sti] of [
    [VIS, NED],
    [SKJUL, OPP],
  ] as const) {
    await expect(knapp).toHaveText(tekst);
    const ikon = knapp.locator("svg");
    await expect(ikon).toHaveCount(1);
    await expect(ikon).toHaveAttribute("aria-hidden", "true");
    await expect(ikon.locator("path")).toHaveAttribute("d", sti);
    await expect(ikon).toHaveCSS("width", "14px");
    await expect(ikon).toHaveCSS("height", "14px");
    // Ikonet står foran teksten, og navnet er bare teksten.
    expect(await knapp.evaluate((k) => k.firstElementChild?.tagName.toLowerCase())).toBe("svg");
    await expect(knapp).toHaveAccessibleName(tekst);
    if (tekst === VIS) await knapp.click();
  }
  // Lukket igjen, så økten ikke husker en åpen tabell for andre tester.
  await knapp.click();
  await expect(knapp).toHaveText(VIS);
});

test("bytte av produkt: forrige står i minst 150 ms, så `Skeleton` med `aria-busy`", async ({ page }) => {
  let slipp: () => void = () => {};
  const sperre = new Promise<void>((r) => (slipp = r));
  await page.route(/\/api\/datasets\/\d+\/products\/P-122$/, async (route: Route) => {
    await sperre;
    await route.continue();
  });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");

  // Tidspunktene måles i siden: klikket og første `aria-busy` i grafpanelet.
  await page.evaluate(() => {
    const w = window as unknown as { klikk?: number; opptatt?: number };
    document.addEventListener("click", () => (w.klikk ??= performance.now()), { capture: true });
    new MutationObserver(() => {
      if (w.opptatt === undefined && document.querySelector('[data-omraade="graf"] [aria-busy="true"]')) {
        w.opptatt = performance.now();
      }
    }).observe(document.body, { subtree: true, childList: true, attributes: true });
  });
  await rad(page, "P-122").click();
  await expect(overskrift(page)).toHaveText("Prognose – P-101");
  const opptatt = omraade(page).locator('[aria-busy="true"]');
  await expect(opptatt).toBeVisible();
  await expect(opptatt.locator('[data-slot="skeleton"]').first()).toBeVisible();
  await expect(sti(page, FARGE_HISTORIKK)).toHaveCount(0);
  const { klikk, opptatt: tid } = await page.evaluate(
    () => {
      const w = window as unknown as { klikk: number; opptatt: number };
      return { klikk: w.klikk, opptatt: w.opptatt };
    },
  );
  expect(tid - klikk).toBeGreaterThanOrEqual(150);

  slipp();
  await expect(overskrift(page)).toHaveText("Prognose – P-122");
  await expect(opptatt).toHaveCount(0);
  await expect(sti(page, FARGE_HISTORIKK)).toHaveCount(1);
});

test("feil i produktdetaljen: teksten og «Prøv igjen», som henter på nytt", async ({ page }) => {
  const hentet: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "GET" && PRODUKTDETALJ.test(r.url())) hentet.push(r.url());
  });
  await page.route(PRODUKTDETALJ, (route: Route) =>
    route.fulfill({ status: 500, contentType: "application/json", body: '{"detail":"feil"}' }),
  );
  await aapneSeed(page);
  const foerste = (await liste(page).getByRole("option").first().getAttribute("data-produkt-id"))!;

  const feil = omraade(page).locator("[data-graf-feil]");
  await expect(feil).toContainText(`Kunne ikke hente data for ${foerste}`);
  const proevIgjen = omraade(page).getByRole("button", { name: "Prøv igjen" });
  await expect(proevIgjen).toBeVisible();
  // Feilen gir ikke *Ingen kontakt* i rapporten.
  await expect(page.getByText(INGEN_KONTAKT)).toHaveCount(0);
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();

  await page.unroute(PRODUKTDETALJ);
  const foer = hentet.length;
  await proevIgjen.click();
  await expect.poll(() => hentet.length).toBeGreaterThan(foer);
  await expect(omraade(page).locator('[data-graf-panel="klar"]')).toBeVisible();
  await expect(sti(page, FARGE_HISTORIKK)).toHaveCount(1);
  await expect(feil).toHaveCount(0);
  // Knappen er borte, så fokus står på panelets overskrift.
  await expect(overskrift(page)).toBeFocused();
});

test("*Datasett byttes*: grafen viser `Skeleton` med `aria-busy`, så første produkt i det nye datasettet", async ({ page }) => {
  const rader = ["produkt_id,maaned,antall"];
  for (let i = 1; i <= 13; i++) {
    const m = i <= 12 ? `2025-${String(i).padStart(2, "0")}` : "2026-01";
    rader.push(`P-X,${m},${50 + i}`);
  }
  await lastOppViaApi(page, unikt("bytte"), rader.join("\n") + "\n");
  const seed = await seedId(page);
  const svar = await page.request.get(`/api/datasets/${seed}/products`);
  const foerste = ((await svar.json()) as { produkt_id: string }[])[0].produkt_id;

  // Det nye datasettet er nyest og vises først.
  await page.goto("/");
  await expect(overskrift(page)).toHaveText("Prognose – P-X");
  await expect(omraade(page).locator('[data-graf-panel="klar"]')).toBeVisible();

  let slipp: () => void = () => {};
  const sperre = new Promise<void>((r) => (slipp = r));
  await page.route(new RegExp(`/api/datasets/${seed}/products$`), async (route: Route) => {
    await sperre;
    await route.continue();
  });
  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).last().click();

  const opptatt = omraade(page).locator('[aria-busy="true"]');
  await expect(opptatt).toBeVisible();
  await expect(opptatt.locator('[data-slot="skeleton"]')).toHaveCount(2);
  await expect(omraade(page).getByRole("heading")).toHaveCount(0);
  await expect(sti(page, FARGE_HISTORIKK)).toHaveCount(0);

  slipp();
  await expect(overskrift(page)).toHaveText(`Prognose – ${foerste}`);
  await expect(omraade(page).locator('[data-graf-panel="klar"]')).toBeVisible();
  await expect(opptatt).toHaveCount(0);
});

test("grafområdet er tomt når produktlisten ikke kan hentes", async ({ page }) => {
  await page.route(/\/api\/datasets\/\d+\/products$/, (route: Route) =>
    route.fulfill({ status: 500, contentType: "application/json", body: '{"detail":"feil"}' }),
  );
  await page.goto("/");
  await expect(page.getByText(INGEN_KONTAKT)).toBeVisible();
  // `toBeEmpty` sjekker bare tekst, og `Skeleton` har ingen tekst.
  await expect(omraade(page).locator("*")).toHaveCount(0);
});
