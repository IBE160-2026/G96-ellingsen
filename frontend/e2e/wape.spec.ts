import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test, type Locator, type Page } from "@playwright/test";

// Story 6.7: WAPE-oversikt for alle produkter. Testene kjører mot ekte backend
// med seed (`syntetisk.csv`). Forventede tall leses fra `sammendrag` i
// `GET /api/datasets/{id}` og formateres her med `Intl`, uavhengig av
// `format.ts`. Malene er skrevet ordrett fra EXPERIENCE.md og epics.md, ikke
// lest fra koden. Fargene er DESIGN.md-tokens (`surface-subtle`, `border`).

/** Ett produkt med 36 måneder der ETS taper (Story 5.3): n = 0, m = 1. */
const ETS_TAPER_CSV = resolve(import.meta.dirname, "../../backend/tests/data/ets_taper.csv");
const M_NULL = "Total WAPE: ingen produkter har backtest for begge modellene";
const SURFACE_SUBTLE = "rgb(246, 247, 248)";
const BORDER = "rgb(217, 220, 224)";

type Sammendrag = {
  total_wape: { sesongnaiv: number | null; ets: number | null };
  n: number;
  m: number;
};

const antall = new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 0 });
const prosent = new Intl.NumberFormat("nb-NO", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

function forventet(s: Sammendrag): string {
  if (s.m === 0) return M_NULL;
  return (
    `Total WAPE: Sesongnaiv baseline ${prosent.format(s.total_wape.sesongnaiv!)} · ` +
    `ETS ${prosent.format(s.total_wape.ets!)} · ` +
    `ETS slår baseline for ${antall.format(s.n)} av ${antall.format(s.m)} produkter`
  );
}

function somRegex(tekst: string): string {
  return tekst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}

/** `antall` måneder som slutter i 2026-01. */
function maaneder(antallMnd: number): string[] {
  return Array.from({ length: antallMnd }, (_, i) => {
    const indeks = 2026 * 12 + 0 - (antallMnd - 1) + i;
    return `${Math.floor(indeks / 12)}-${String((indeks % 12) + 1).padStart(2, "0")}`;
  });
}

/** To produkter med 13 måneder: ingen backtest for begge modellene, m = 0. */
function toProdukterCsv(): string {
  const rader = ["produkt_id,maaned,antall"];
  for (const produkt of ["P-A", "P-B"]) {
    for (const maaned of maaneder(13)) rader.push(`${produkt},${maaned},10`);
  }
  return rader.join("\n") + "\n";
}

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}

function liste(page: Page) {
  return page.getByRole("listbox", { name: "Produkter, svakeste først" });
}

function linje(page: Page) {
  return page.locator('footer[data-omraade="wape"]');
}

async function lastOppViaApi(page: Page, navn: string, innhold: string): Promise<number> {
  const svar = await page.request.post("/api/datasets", {
    multipart: { fil: { name: navn, mimeType: "text/csv", buffer: Buffer.from(innhold, "utf8") } },
  });
  expect(svar.status()).toBe(201);
  return ((await svar.json()) as { datasett_id: number }).datasett_id;
}

async function seedId(page: Page): Promise<number> {
  const svar = await page.request.get("/api/datasets");
  const alle = (await svar.json()) as { id: number; filnavn: string }[];
  const treff = alle.filter((d) => d.filnavn === "syntetisk.csv");
  expect(treff.length).toBeGreaterThan(0);
  return treff[treff.length - 1].id;
}

async function sammendragFraApi(page: Page, id: number): Promise<Sammendrag> {
  const svar = await page.request.get(`/api/datasets/${id}`);
  expect(svar.status()).toBe(200);
  return ((await svar.json()) as { sammendrag: Sammendrag }).sammendrag;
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

async function boks(l: Locator) {
  const b = await l.boundingBox();
  expect(b).not.toBeNull();
  return b!;
}

test("seed: teksten er `sammendrag` fra API-et, med baseline før ETS (FR-22)", async ({ page }) => {
  const s = await sammendragFraApi(page, await seedId(page));
  // Seed har produkter med backtest for begge modellene.
  expect(s.m).toBeGreaterThan(0);
  await aapneSeed(page);
  await expect(linje(page)).toHaveText(forventet(s));
  await expect(linje(page)).not.toHaveAttribute("aria-busy", /.*/);
  const tekst = (await linje(page).textContent()) ?? "";
  expect(tekst.indexOf("Sesongnaiv baseline")).toBeLessThan(tekst.indexOf("ETS"));
});

test("m = 0: et opplastet datasett uten produkter med 30 måneder gir malen for m = 0", async ({ page }) => {
  const navn = unikt("wape-m0");
  const id = await lastOppViaApi(page, navn, toProdukterCsv());
  expect((await sammendragFraApi(page, id)).m).toBe(0);
  await page.goto("/");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(linje(page)).toHaveText(M_NULL);
});

test("n = 0 og m > 0: hovedmalen med «0 av 1», ikke malen for m = 0", async ({ page }) => {
  const navn = unikt("wape-ets-taper");
  const id = await lastOppViaApi(page, navn, readFileSync(ETS_TAPER_CSV, "utf8"));
  const s = await sammendragFraApi(page, id);
  expect([s.n, s.m]).toEqual([0, 1]);
  await page.goto("/");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(linje(page)).toHaveText(forventet(s));
  await expect(linje(page)).toHaveText(/ · ETS slår baseline for 0 av 1 produkter$/);
});

test("linjen er statisk og har stilen fra mockupen, festet nederst fra 1024 px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  const l = linje(page);
  await expect(l).toHaveText(/^Total WAPE: /);
  await expect(l).toHaveCSS("position", "sticky");
  await expect(l).toHaveCSS("bottom", "0px");
  await expect(l).toHaveCSS("min-height", "36px");
  await expect(l).toHaveCSS("padding", "9px 16px");
  await expect(l).toHaveCSS("font-size", "13px");
  await expect(l).toHaveCSS("background-color", SURFACE_SUBTLE);
  await expect(l).toHaveCSS("border-top", `1px solid ${BORDER}`);
  await expect(l).toHaveCSS("border-bottom-width", "0px");
  // Ikke klikkbar og ingen annonsering.
  await expect(l).not.toHaveAttribute("tabindex", /.*/);
  await expect(l).not.toHaveAttribute("aria-live", /.*/);
  await expect(l.locator("a, button, input, [tabindex]")).toHaveCount(0);
  expect(await l.evaluate((e) => getComputedStyle(e).cursor)).toBe("auto");

  // Linjen står nederst i vinduet, og `scroll-padding-bottom` er høyden dens,
  // rundet opp til hele piksler.
  const b = await boks(l);
  expect(Math.abs(b.y + b.height - 720)).toBeLessThanOrEqual(1);
  const padding = await page.evaluate(() => getComputedStyle(document.documentElement).scrollPaddingBottom);
  expect(parseFloat(padding)).toBe(Math.ceil(b.height));
});

test("under 1024 px er linjen ikke festet, og står sist i flyten", async ({ page }) => {
  await page.setViewportSize({ width: 1000, height: 720 });
  await aapneSeed(page);
  const l = linje(page);
  await expect(l).toHaveText(/^Total WAPE: /);
  await expect(l).toHaveCSS("position", "static");
  const padding = await page.evaluate(() => getComputedStyle(document.documentElement).scrollPaddingBottom);
  expect(padding).toBe("auto");
  // Øverst på siden står linjen under bretten, ikke nederst i vinduet.
  expect((await boks(l)).y).toBeGreaterThan(720);
});

test("bytte av datasett: `Skeleton` med `aria-busy`, ingen tekst fra forrige datasett, så det nye", async ({ page }) => {
  // Det opplastede datasettet er ikke det nyeste, så siden henter det først når
  // det velges. Forrige datasett er seed.
  const navn = unikt("wape-bytte");
  const id = await lastOppViaApi(page, navn, toProdukterCsv());
  await lastOppViaApi(page, unikt("wape-nyest"), toProdukterCsv());
  const seed = await sammendragFraApi(page, await seedId(page));

  for (const holdt of [new RegExp(`/api/datasets/${id}$`), new RegExp(`/api/datasets/${id}/products$`)]) {
    await aapneSeed(page);
    await expect(linje(page)).toHaveText(forventet(seed));

    let slipp!: () => void;
    const sluppet = new Promise<void>((r) => (slipp = r));
    await page.route(holdt, async (route) => {
      await sluppet;
      await route.fallback();
    });

    await velger(page).click();
    await page.getByRole("option", { name: new RegExp(`^${somRegex(navn)} · `) }).click();
    await expect(linje(page)).toHaveAttribute("aria-busy", "true");
    await expect(linje(page).locator('[data-slot="skeleton"]')).toBeVisible();
    await expect(linje(page)).toHaveText("");
    slipp();

    await expect(linje(page)).toHaveText(M_NULL);
    await expect(linje(page)).not.toHaveAttribute("aria-busy", /.*/);
    await page.unroute(holdt);
  }
});

test("første innlasting: `Skeleton` med `aria-busy` mens lista og så detaljen hentes, så teksten", async ({ page }) => {
  const alle = (await (await page.request.get("/api/datasets")).json()) as { id: number }[];
  const forventetTekst = forventet(await sammendragFraApi(page, alle[0].id));

  for (const holdt of [/\/api\/datasets$/, /\/api\/datasets\/\d+$/]) {
    let slipp!: () => void;
    const sluppet = new Promise<void>((r) => (slipp = r));
    await page.route(holdt, async (route) => {
      if (route.request().method() === "GET") await sluppet;
      return route.fallback();
    });

    await page.goto("/");
    await expect(linje(page)).toHaveAttribute("aria-busy", "true");
    await expect(linje(page).locator('[data-slot="skeleton"]')).toBeVisible();
    await expect(linje(page)).toHaveText("");
    slipp();

    await expect(linje(page)).toHaveText(forventetTekst);
    await expect(linje(page)).not.toHaveAttribute("aria-busy", /.*/);
    await page.unroute(holdt);
  }
});

test("lista feilet ved første innlasting: *Ingen kontakt*, og linjen er tom uten `aria-busy`", async ({ page }) => {
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() === "GET") return route.abort("connectionrefused");
    return route.fallback();
  });

  await page.goto("/");
  await expect(page.locator('[data-omraade="rapport"]')).toContainText(
    "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.",
  );
  await expect(linje(page)).toHaveText("");
  await expect(linje(page)).not.toHaveAttribute("aria-busy", /.*/);
  await expect(linje(page).locator('[data-slot="skeleton"]')).toHaveCount(0);
});

test("detaljen feilet: linjen er tom uten `aria-busy`, og «Lukk» gir `Skeleton`, så teksten", async ({ page }) => {
  // Datasettet som vises først, er det nyeste i lista fra API-et.
  const alle = (await (await page.request.get("/api/datasets")).json()) as { id: number }[];
  const forventetTekst = forventet(await sammendragFraApi(page, alle[0].id));

  let feil = true;
  let slipp!: () => void;
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route(/\/api\/datasets\/\d+$/, async (route) => {
    if (feil) return route.fulfill({ status: 502, body: "" });
    await sluppet;
    return route.fallback();
  });

  await page.goto("/");
  // *Ingen kontakt* eies av rapporten. Linjen er tom.
  await expect(page.locator('[data-omraade="rapport"]')).toContainText(
    "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.",
  );
  await expect(linje(page)).toHaveText("");
  await expect(linje(page)).not.toHaveAttribute("aria-busy", /.*/);
  await expect(linje(page).locator('[data-slot="skeleton"]')).toHaveCount(0);

  // «Lukk» henter detaljen på nytt: *Datasett byttes* i linjen.
  feil = false;
  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(linje(page)).toHaveAttribute("aria-busy", "true");
  await expect(linje(page).locator('[data-slot="skeleton"]')).toBeVisible();
  await expect(linje(page)).toHaveText("");
  slipp();

  await expect(linje(page)).toHaveText(forventetTekst);
  await expect(linje(page)).not.toHaveAttribute("aria-busy", /.*/);
});

test("ved 1280 × 720 dekker linjen aldri et fokusert element nederst på siden", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  const l = linje(page);
  await expect(l).toHaveText(/^Total WAPE: /);

  // Tab fra produktlisten til detaljknappen, som står under linjen eller
  // bretten før den får fokus.
  const detaljknapp = page.getByRole("button", { name: "Vis detaljer per opprinnelse (6)" });
  const foer = await boks(detaljknapp);
  expect(foer.y + foer.height).toBeGreaterThan((await boks(l)).y);
  await liste(page).getByRole("option", { selected: true }).focus();
  for (let i = 0; i < 5 && !(await detaljknapp.evaluate((k) => k === document.activeElement)); i++) {
    await page.keyboard.press("Tab");
  }
  await expect(detaljknapp).toBeFocused();
  let knappBoks = await boks(detaljknapp);
  let linjeBoks = await boks(l);
  expect(knappBoks.y + knappBoks.height).toBeLessThanOrEqual(linjeBoks.y);

  // End i produktlisten: siste rad står over linjen. Historikktabellen er
  // åpen, så siden er så høy at listen er festet øverst og ikke skyves opp av
  // slutten på rutenettet når siden er scrollet helt ned.
  await page.getByRole("button", { name: "Vis historikk som tabell" }).click();
  await expect(page.getByRole("button", { name: "Skjul historikktabell" })).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 0));
  await liste(page).getByRole("option", { selected: true }).focus();
  await page.keyboard.press("End");
  const siste = liste(page).getByRole("option").last();
  await expect(siste).toBeFocused();
  // Målt etter at detaljen for siste rad er hentet, så sidens høyde ikke
  // endres etterpå.
  const sisteId = (await siste.getAttribute("data-produkt-id")) ?? "";
  const graf = page.locator('[data-omraade="graf"]');
  await expect(graf.getByRole("heading", { level: 2 })).toHaveText(`Prognose – ${sisteId}`);
  await expect(graf.locator('[data-graf-panel="klar"]')).toBeVisible();
  knappBoks = await boks(siste);
  linjeBoks = await boks(l);
  expect(knappBoks.y + knappBoks.height).toBeLessThanOrEqual(linjeBoks.y);
});
