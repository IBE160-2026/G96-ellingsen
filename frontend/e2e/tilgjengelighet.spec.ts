import { networkInterfaces } from "node:os";

import { expect, test, type Locator, type Page } from "@playwright/test";

// Story 6.8: tastatur, hopplenke, layout ved 1280 × 720, 1280 × 1080 og
// 320 × 256, utseendet etter mockupen `key-dashbord.html`, norsk tekst
// (NFR-4), forbudte mønstre (UX-DR30), spinneren med `prefers-reduced-motion`
// og vertsadressen til frontend. Testene kjører mot ekte backend med seed
// (`syntetisk.csv`). Farger og mål er skrevet av fra DESIGN.md og mockupen,
// ikke lest fra koden.

const PRIMARY = "rgb(31, 95, 173)";
const PRIMARY_FOREGROUND = "rgb(255, 255, 255)";
const SURFACE_SUBTLE = "rgb(246, 247, 248)";
const BORDER = "rgb(217, 220, 224)";
const BACKGROUND = "rgb(255, 255, 255)";
const FOREGROUND = "rgb(31, 35, 40)";
const VIS_HISTORIKK = "Vis historikk som tabell";
const VIS_DETALJER = "Vis detaljer per opprinnelse (6)";
/** NFR-4: engelske ord som ikke skal finnes i synlig tekst. */
const FORBUDTE_ORD = ["Upload", "Loading", "Error", "Forecast"];

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}

function liste(page: Page) {
  return page.getByRole("listbox", { name: "Produkter, svakeste først" });
}

function rad(page: Page, produkt_id: string) {
  return liste(page).locator(`[data-produkt-id="${produkt_id}"]`);
}

function omraade(page: Page, navn: string) {
  return page.locator(`[data-omraade="${navn}"]`);
}

function hopplenke(page: Page) {
  return page.getByRole("link", { name: "Hopp til produktlisten" });
}

function produktpanel(page: Page) {
  return page.locator('nav[aria-label="Produkter"]');
}

async function seedId(page: Page): Promise<number> {
  const svar = await page.request.get("/api/datasets");
  const alle = (await svar.json()) as { id: number; filnavn: string }[];
  const treff = alle.filter((d) => d.filnavn === "syntetisk.csv");
  expect(treff.length).toBeGreaterThan(0);
  return treff[treff.length - 1].id;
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
  await expect(omraade(page, "graf").getByRole("heading", { level: 2 })).toHaveText(`Prognose – ${produkt_id}`);
  await expect(omraade(page, "graf").locator('[data-graf-panel="klar"]')).toBeVisible();
}

async function boks(l: Locator) {
  const b = await l.boundingBox();
  expect(b).not.toBeNull();
  return b!;
}

/** Beskrivelse av elementet som har fokus, for å sammenligne rekkefølgen. */
async function fokusert(page: Page): Promise<string> {
  return page.evaluate(() => {
    const el = document.activeElement;
    if (el === null || el === document.body) return "body";
    const rolle = el.getAttribute("role") ?? el.tagName.toLowerCase();
    const navn = el.getAttribute("aria-label") ?? (el as HTMLElement).innerText.trim();
    return `${rolle}: ${navn}`;
  });
}

/**
 * Fokusringen fra DESIGN.md: 2 px heltrukken i `ring`, 2 px offset. Med
 * `poll`, fordi `transition-colors` på velgeren også gjelder `outline-color`.
 */
async function forventFokusring(page: Page) {
  const beskrivelse = await fokusert(page);
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const s = getComputedStyle(document.activeElement as HTMLElement);
          return { stil: s.outlineStyle, bredde: s.outlineWidth, farge: s.outlineColor, offset: s.outlineOffset };
        }),
      { message: `fokusringen på ${beskrivelse}` },
    )
    .toEqual({ stil: "solid", bredde: "2px", farge: PRIMARY, offset: "2px" });
}

const godkjentCsv = (() => {
  const rader = ["produkt_id,maaned,antall"];
  for (const produkt of ["P-A", "P-B"]) {
    for (let i = 0; i < 13; i++) {
      rader.push(`${produkt},${2025 + Math.floor(i / 12)}-${String((i % 12) + 1).padStart(2, "0")},10`);
    }
  }
  return rader.join("\n") + "\n";
})();

/** Holder POST /api/datasets til `slipp()` kalles. */
async function holdOpplasting(page: Page) {
  let slipp!: () => void;
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() === "POST") await sluppet;
    await route.fallback();
  });
  return slipp;
}

async function lastOpp(page: Page, navn: string, innhold: string) {
  const valg = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Last opp CSV" }).click();
  await (await valg).setFiles({ name: navn, mimeType: "text/csv", buffer: Buffer.from(innhold, "utf8") });
}

// --- Hopplenke og tab-rekkefølge (UX-DR23, UX-DR25) ------------------------------------------

test("første Tab viser hopplenken som `button-primary`, og Enter gir fokus på produktlisten", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  // Uten klikk: fokus er på `<body>`, som når siden nettopp er lastet.
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(liste(page).getByRole("option").first()).toBeVisible();
  expect(await page.evaluate(() => document.activeElement === document.body)).toBe(true);
  const lenke = hopplenke(page);
  await expect(lenke).toHaveAttribute("href", "#produktliste");
  // Skjult til den får fokus.
  const skjult = await boks(lenke);
  expect(skjult.width).toBeLessThanOrEqual(1);
  expect(skjult.height).toBeLessThanOrEqual(1);

  await page.keyboard.press("Tab");
  await expect(lenke).toBeFocused();
  // Første element i app-roten, vist øverst til venstre som `button-primary`.
  expect(await lenke.evaluate((a) => a.closest("[data-app-rot]")?.firstElementChild === a)).toBe(true);
  const synlig = await boks(lenke);
  expect(synlig.width).toBeGreaterThan(40);
  expect(synlig.x).toBeLessThan(24);
  expect(synlig.y).toBeLessThan(24);
  await expect(lenke).toHaveCSS("background-color", PRIMARY);
  await expect(lenke).toHaveCSS("color", PRIMARY_FOREGROUND);
  await expect(lenke).toHaveCSS("font-weight", "600");
  await expect(lenke).toHaveCSS("border-radius", "4px");
  await forventFokusring(page);

  await page.keyboard.press("Enter");
  const maal = produktpanel(page);
  await expect(maal).toBeFocused();
  await expect(maal).toHaveAttribute("id", "produktliste");
  await expect(maal).toHaveAttribute("tabindex", "-1");
  // Neste Tab går videre fra produktlisten, ikke fra toppen.
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Søk produkt-ID")).toBeFocused();
});

test("tab-rekkefølgen ved 1280 × 720, med synlig fokusring og aldri fokus på `<body>`", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  const svar = await page.request.get(`/api/datasets/${await seedId(page)}`);
  const advarsler = ((await svar.json()) as { rapport: { advarsler: unknown[] } }).rapport.advarsler.length;

  const forventet = [
    "a: Hopp til produktlisten",
    /^combobox: syntetisk\.csv · /,
    "button: Last opp CSV",
    ...(advarsler > 0 ? [/^button: Vis advarsler/] : []),
    "input: ",
    /^option: P-101, WAPE /,
    `button: ${VIS_HISTORIKK}`,
    `button: ${VIS_DETALJER}`,
  ];
  // Tilbake til hopplenken med tastaturet, så fokusringen vises (`:focus-visible`).
  await rad(page, "P-101").focus();
  for (let i = 0; i < 10 && !(await hopplenke(page).evaluate((a) => a === document.activeElement)); i++) {
    await page.keyboard.press("Shift+Tab");
  }
  await expect(hopplenke(page)).toBeFocused();
  const faktisk = [await fokusert(page)];
  await forventFokusring(page);
  for (let i = 1; i < forventet.length; i++) {
    await page.keyboard.press("Tab");
    faktisk.push(await fokusert(page));
    expect(faktisk[i]).not.toBe("body");
    await forventFokusring(page);
  }
  expect(faktisk).toHaveLength(forventet.length);
  forventet.forEach((f, i) => {
    if (typeof f === "string") expect(faktisk[i]).toBe(f);
    else expect(faktisk[i]).toMatch(f);
  });
});

// --- Layout (UX-DR29) -------------------------------------------------------------------------

test("1280 × 720: grafen 300 px, ingen vannrett scroll og ingen regioner som tabstopp", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await page.getByRole("button", { name: VIS_HISTORIKK }).click();
  await page.getByRole("button", { name: VIS_DETALJER }).click();
  await expect(omraade(page, "detaljer").getByRole("table")).toBeVisible();

  expect((await boks(omraade(page, "graf").locator('[data-graf][role="img"]'))).height).toBe(300);
  const html = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  expect(html.scrollWidth).toBeLessThanOrEqual(html.clientWidth);
  // `[role="region"]`, ikke `getByRole`: panelene er `<section>` med navn.
  await expect(page.locator('main [role="region"]')).toHaveCount(0);
  for (const navn of ["graf", "scenario", "backtest", "detaljer"]) {
    await expect(omraade(page, navn).locator('[tabindex="0"]')).toHaveCount(0);
  }
});

test("1280 × 1080: grafen 360 px, og hele dashbordet er synlig uten scrolling", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 1080 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");

  expect((await boks(omraade(page, "graf").locator('[data-graf][role="img"]'))).height).toBe(360);
  const side = await page.evaluate(() => ({
    scrollHeight: document.documentElement.scrollHeight,
    innerHeight: window.innerHeight,
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  expect(side.scrollHeight).toBeLessThanOrEqual(side.innerHeight);
  expect(side.scrollWidth).toBeLessThanOrEqual(side.clientWidth);
  for (const del of [
    page.getByRole("banner"),
    omraade(page, "rapport"),
    produktpanel(page),
    omraade(page, "graf"),
    omraade(page, "scenario"),
    omraade(page, "backtest"),
    omraade(page, "wape"),
  ]) {
    const b = await boks(del);
    expect(b.y).toBeGreaterThanOrEqual(0);
    expect(b.y + b.height).toBeLessThanOrEqual(1080);
  }
});

test("320 × 256: én kolonne i rekkefølgen fra EXPERIENCE.md, og ingen vannrett scroll på siden", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 256 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await page.getByRole("button", { name: VIS_DETALJER }).click();
  await expect(omraade(page, "detaljer").getByRole("table")).toBeAttached();

  const html = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  expect(html.scrollWidth).toBeLessThanOrEqual(html.clientWidth);

  // Topplinje, rapport, produktliste, graf, scenario, backtest, detaljer, WAPE.
  const deler = [
    page.getByRole("banner"),
    omraade(page, "rapport"),
    produktpanel(page),
    omraade(page, "graf"),
    omraade(page, "scenario"),
    omraade(page, "backtest"),
    omraade(page, "detaljer"),
    omraade(page, "wape"),
  ];
  await page.evaluate(() => window.scrollTo(0, 0));
  let forrigeBunn = -1;
  for (const del of deler) {
    const b = await boks(del);
    expect(b.x).toBeGreaterThanOrEqual(0);
    expect(b.x + b.width).toBeLessThanOrEqual(320);
    expect(b.y).toBeGreaterThanOrEqual(forrigeBunn);
    forrigeBunn = b.y + b.height;
  }

  // Listen er ikke sticky og har `max-height: max(50vh, 240px)`. WAPE-linjen er
  // ikke festet.
  await expect(produktpanel(page)).toHaveCSS("position", "static");
  await expect(produktpanel(page)).toHaveCSS("max-height", "240px");
  await expect(omraade(page, "wape")).toHaveCSS("position", "static");
  await page.setViewportSize({ width: 320, height: 600 });
  await expect(produktpanel(page)).toHaveCSS("max-height", "300px");
  await page.setViewportSize({ width: 320, height: 256 });
});

test("320 × 256: grafen og tabellene som scroller vannrett, er fokuserbare regioner med navn", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 256 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await page.getByRole("button", { name: VIS_HISTORIKK }).click();
  await page.getByRole("button", { name: VIS_DETALJER }).click();
  await expect(omraade(page, "detaljer").getByRole("table")).toBeAttached();

  // Grafen er bredere enn 320 px og scroller i en region.
  const grafRegion = omraade(page, "graf").locator('[role="region"]');
  await expect(grafRegion).toHaveCount(1);
  await expect(grafRegion).toHaveAttribute("tabindex", "0");
  await expect(grafRegion).toHaveAttribute("aria-label", /\S/);
  await expect(grafRegion.locator('[data-graf][role="img"]')).toHaveCount(1);
  const detaljRegion = omraade(page, "detaljer").locator('[role="region"]');
  await expect(detaljRegion).toHaveCount(1);
  await expect(detaljRegion).toHaveAttribute("aria-label", /\S/);

  // Alt som scroller vannrett, er en region med navn og tabstopp, og hver
  // region scroller.
  const funn = await page.evaluate(() => {
    const feil: string[] = [];
    for (const el of document.querySelectorAll<HTMLElement>("[data-app-rot] *")) {
      const ox = getComputedStyle(el).overflowX;
      const scroller = (ox === "auto" || ox === "scroll") && el.scrollWidth > el.clientWidth;
      const region = el.getAttribute("role") === "region";
      if (scroller && !(region && el.tabIndex === 0 && (el.getAttribute("aria-label") ?? "") !== "")) {
        feil.push(`scroller uten region: ${el.outerHTML.slice(0, 80)}`);
      }
      if (region && !scroller) feil.push(`region uten scroll: ${el.outerHTML.slice(0, 80)}`);
    }
    return feil;
  });
  expect(funn).toEqual([]);

  // Regionene er med i tab-rekkefølgen, etter produktlisten.
  await rad(page, "P-101").focus();
  const naadd = new Set<string>();
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press("Tab");
    const navn = await page.evaluate(() =>
      document.activeElement?.getAttribute("role") === "region"
        ? (document.activeElement.getAttribute("aria-label") ?? "")
        : null,
    );
    if (navn !== null) naadd.add(navn);
  }
  expect(naadd.has((await grafRegion.getAttribute("aria-label"))!)).toBe(true);
  expect(naadd.has((await detaljRegion.getAttribute("aria-label"))!)).toBe(true);
});

test("320 × 256: lasteboksen er høyst 100vw − 32 px bred", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 256 });
  await aapneSeed(page);
  const slipp = await holdOpplasting(page);
  await lastOpp(page, `bred-${Date.now()}.csv`, godkjentCsv);
  const lasteboks = page.locator("[data-lasteboks]");
  await expect(lasteboks.getByRole("status")).not.toBeEmpty();
  await expect(lasteboks).toHaveCSS("max-width", "288px");
  const b = await boks(lasteboks);
  expect(b.x).toBeGreaterThanOrEqual(16 - 1);
  expect(b.x + b.width).toBeLessThanOrEqual(320 - 16 + 1);
  slipp();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
});

// --- Utseendet etter mockupen `key-dashbord.html` -------------------------------------------

test("1280 × 720: panelene har ramme og grå overskriftslinje som `panel` og `panel-header`", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");

  const paneler = [
    { panel: produktpanel(page), overskrift: "Produkter" },
    { panel: omraade(page, "graf").locator("section"), overskrift: "Prognose – P-101" },
    { panel: omraade(page, "scenario").locator("section"), overskrift: "Scenarioer" },
    { panel: omraade(page, "backtest").locator("section"), overskrift: "Backtest (siste 6 måneder)" },
  ];
  for (const { panel, overskrift } of paneler) {
    await expect(panel).toHaveCount(1);
    await expect(panel).toHaveCSS("border-top", `1px solid ${BORDER}`);
    await expect(panel).toHaveCSS("border-bottom", `1px solid ${BORDER}`);
    await expect(panel).toHaveCSS("border-left", `1px solid ${BORDER}`);
    await expect(panel).toHaveCSS("border-right", `1px solid ${BORDER}`);
    await expect(panel).toHaveCSS("border-radius", "4px");
    await expect(panel).toHaveCSS("overflow", "hidden");
    await expect(panel).toHaveCSS("background-color", BACKGROUND);

    const hode = panel.locator(":scope > :first-child");
    await expect(hode).toHaveCSS("background-color", SURFACE_SUBTLE);
    await expect(hode).toHaveCSS("border-bottom", `1px solid ${BORDER}`);
    await expect(hode).toHaveCSS("padding", "8px 16px");
    const h2 = hode.getByRole("heading", { level: 2 });
    await expect(h2).toHaveText(overskrift);
    await expect(h2).toHaveCSS("font-size", "14px");
    await expect(h2).toHaveCSS("font-weight", "600");
  }
  // Kroppen har 16 px innvendig luft i graf og tabeller.
  for (const navn of ["graf", "scenario", "backtest"]) {
    await expect(omraade(page, navn).locator("section > :nth-child(2)")).toHaveCSS("padding", "16px");
  }
  // Grafens undertekst står i overskriftslinjen, som i mockupen.
  await expect(
    omraade(page, "graf").locator("section > :first-child").getByText("ETS · 6 måneder fram", { exact: true }),
  ).toBeVisible();

  // Detaljene er et panel uten overskriftslinje.
  await page.getByRole("button", { name: VIS_DETALJER }).click();
  const tabell = omraade(page, "detaljer").getByRole("table");
  await expect(tabell).toBeVisible();
  const detaljpanel = await tabell.evaluate((t) => {
    for (let el = t.parentElement; el !== null && !el.hasAttribute("data-omraade"); el = el.parentElement) {
      const s = getComputedStyle(el);
      if (s.borderTopWidth === "1px" && s.borderTopStyle === "solid") {
        return { ramme: `${s.borderTopWidth} ${s.borderTopStyle} ${s.borderTopColor}`, radius: s.borderRadius };
      }
    }
    return null;
  });
  expect(detaljpanel).toEqual({ ramme: `1px solid ${BORDER}`, radius: "4px" });
  await expect(omraade(page, "detaljer").getByRole("heading")).toHaveCount(0);
});

test("produktlisten har kolonneoverskriftene «Produkt» og «WAPE» mellom søket og radene", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  const panel = produktpanel(page);
  const hode = panel.locator('[aria-hidden="true"]', { hasText: /^ProduktWAPE$/ });
  await expect(hode).toHaveCount(1);
  await expect(hode.locator(":scope > *")).toHaveText(["Produkt", "WAPE"]);
  await expect(hode).toHaveCSS("background-color", SURFACE_SUBTLE);
  await expect(hode).toHaveCSS("font-size", "12px");
  const [soek, h, rader] = await Promise.all([
    boks(page.getByLabel("Søk produkt-ID")),
    boks(hode),
    boks(liste(page)),
  ]);
  expect(h.y).toBeGreaterThanOrEqual(soek.y + soek.height);
  expect(rader.y).toBeGreaterThanOrEqual(h.y + h.height - 1);
  // «WAPE» står over tallene, høyrejustert.
  const wape = await boks(hode.getByText("WAPE", { exact: true }));
  const tall = await boks(liste(page).getByRole("option").first().locator("[data-wape]"));
  expect(Math.abs(wape.x + wape.width - (tall.x + tall.width))).toBeLessThanOrEqual(1);
});

test("lenkeknappene «Vis historikk som tabell» og «Vis detaljer per opprinnelse» har aksentfargen", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await expect(page.getByRole("button", { name: VIS_HISTORIKK })).toHaveCSS("color", PRIMARY);
  await expect(page.getByRole("button", { name: VIS_DETALJER })).toHaveCSS("color", PRIMARY);
});

test("innholdet har maksbredden 1280 px og står midt i et bredere vindu", async ({ page }) => {
  await page.setViewportSize({ width: 1600, height: 900 });
  await aapneSeed(page);
  const rot = await boks(page.locator("[data-app-rot]"));
  expect(rot.width).toBe(1280);
  expect(rot.x).toBe(160);
  for (const del of [page.getByRole("banner"), page.getByRole("main"), omraade(page, "wape")]) {
    const b = await boks(del);
    expect(b.x).toBeGreaterThanOrEqual(160);
    expect(b.x + b.width).toBeLessThanOrEqual(1440);
  }
  await page.setViewportSize({ width: 1280, height: 720 });
  await expect.poll(async () => (await boks(page.locator("[data-app-rot]"))).width).toBe(1280);
});

// --- Norsk tekst (NFR-4) og forbudte mønstre (UX-DR30) ---------------------------------------

test("overskriftene og scenarionavnene er norske, og ingen forbudte engelske ord står i synlig tekst", async ({ page }) => {
  await aapneSeed(page);
  await velgProdukt(page, "P-101");
  await page.getByRole("button", { name: VIS_HISTORIKK }).click();
  await page.getByRole("button", { name: VIS_DETALJER }).click();
  const advarsler = page.getByRole("button", { name: /^Vis advarsler/ });
  if ((await advarsler.count()) > 0) await advarsler.click();

  await expect(page.locator("html")).toHaveAttribute("lang", "nb");
  await expect(produktpanel(page).getByRole("heading", { level: 2 })).toHaveText("Produkter");
  await expect(omraade(page, "scenario").getByRole("heading", { level: 2 })).toHaveText("Scenarioer");
  await expect(omraade(page, "backtest").getByRole("heading", { level: 2 })).toHaveText("Backtest (siste 6 måneder)");
  const kolonner = omraade(page, "scenario").getByRole("columnheader");
  await expect(kolonner).toHaveText(["Måned", "PessimistiskP10", "ForventetP50", "OptimistiskP90"]);

  const tekst = await page.evaluate(() => document.body.innerText);
  for (const ord of FORBUDTE_ORD) {
    expect(tekst, `«${ord}» i synlig tekst`).not.toMatch(new RegExp(`\\b${ord}\\b`, "i"));
  }
});

test("ingen modaler, dialoger, toast, uendelig scrolling, trafikklysfarger eller mørk modus", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await aapneSeed(page);
  await velgProdukt(page, "P-101");

  await expect(page.locator('dialog, [role="dialog"], [role="alertdialog"], [aria-modal="true"]')).toHaveCount(0);
  // Resultatet står i rapporten: ingen toast og ingen `role="alert"`. Next sin
  // egen rutevarsler (`next-route-announcer`) står utenfor app-roten.
  for (const del of [page.locator("[data-app-rot]"), page.locator("[data-lasteboks]")]) {
    await expect(del.locator('[role="alert"], [data-sonner-toaster], [data-toast], [role="log"]')).toHaveCount(0);
  }
  // Alle produktene står i listen med en gang.
  const produkter = await page.request.get(`/api/datasets/${await seedId(page)}/products`);
  await expect(liste(page).getByRole("option")).toHaveCount(((await produkter.json()) as unknown[]).length);
  // Bare lys modus, også når systemet ber om mørk.
  await expect(page.locator("body")).toHaveCSS("background-color", BACKGROUND);
  await expect(page.locator("body")).toHaveCSS("color", FOREGROUND);
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme)).not.toContain("dark");

  // Ingen mettede røde, gule eller grønne farger i godkjent tilstand.
  const trafikklys = await page.evaluate(() => {
    function tone(farge: string): [number, number] | null {
      const m = farge.match(/rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)/);
      if (m === null || (m[4] !== undefined && Number(m[4]) === 0)) return null;
      const [r, g, b] = [m[1], m[2], m[3]].map((v) => Number(v) / 255);
      const maks = Math.max(r, g, b);
      const min = Math.min(r, g, b);
      if (maks === min) return null;
      const d = maks - min;
      const l = (maks + min) / 2;
      const s = d / (1 - Math.abs(2 * l - 1));
      let h = maks === r ? ((g - b) / d) % 6 : maks === g ? (b - r) / d + 2 : (r - g) / d + 4;
      h = (h * 60 + 360) % 360;
      return [h, s];
    }
    const funn: string[] = [];
    for (const el of document.querySelectorAll<Element>("[data-app-rot] *")) {
      const s = getComputedStyle(el);
      for (const farge of [s.color, s.backgroundColor, s.borderTopColor, s.fill, s.stroke]) {
        const t = tone(farge);
        if (t !== null && t[1] > 0.4 && (t[0] < 70 || (t[0] > 80 && t[0] < 170) || t[0] > 340)) {
          funn.push(`${el.tagName} ${farge}`);
        }
      }
    }
    return funn;
  });
  expect(trafikklys).toEqual([]);
});

// --- Bevegelse --------------------------------------------------------------------------------

test.describe("med `prefers-reduced-motion: reduce`", () => {
  test.use({ reducedMotion: "reduce" });

  test("spinneren i lasteboksen står stille", async ({ page }) => {
    await aapneSeed(page);
    const slipp = await holdOpplasting(page);
    await lastOpp(page, `stille-${Date.now()}.csv`, godkjentCsv);
    const spinner = page.locator("[data-lasteboks] svg");
    await expect(spinner).toBeVisible();
    await expect(spinner).toHaveCSS("animation-name", "none");
    slipp();
    await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  });
});

test("uten `prefers-reduced-motion` går spinneren rundt", async ({ page }) => {
  await aapneSeed(page);
  const slipp = await holdOpplasting(page);
  await lastOpp(page, `rundt-${Date.now()}.csv`, godkjentCsv);
  const spinner = page.locator("[data-lasteboks] svg");
  await expect(spinner).toBeVisible();
  await expect(spinner).not.toHaveCSS("animation-name", "none");
  slipp();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
});

// --- Vertsadressen ----------------------------------------------------------------------------

/** En IPv4-adresse på maskinen som ikke er loopback. Lenkelokale adresser sist. */
function annenAdresse(): string | null {
  const adresser = Object.values(networkInterfaces())
    .flat()
    .filter((a) => a !== undefined && a.family === "IPv4" && !a.internal)
    .map((a) => a!.address);
  return adresser.find((a) => !a.startsWith("169.254.")) ?? adresser[0] ?? null;
}

test("frontend svarer på 127.0.0.1:3000 og avviser maskinens andre adresser", async () => {
  const adresse = annenAdresse();
  test.skip(
    adresse === null,
    "Maskinen har ingen IPv4-adresse utenom loopback, så det finnes ingen annen adresse å koble til.",
  );
  const lokal = await fetch("http://127.0.0.1:3000/api/health");
  expect(lokal.status).toBe(200);
  const feil = await fetch(`http://${adresse}:3000/`, { signal: AbortSignal.timeout(10_000) }).then(
    () => null,
    (e: unknown) => e as Error & { cause?: { code?: string } },
  );
  expect(feil, `${adresse}:3000 svarte`).not.toBeNull();
  // Avvist, ikke bare tidsavbrudd.
  expect(feil?.cause?.code).toBe("ECONNREFUSED");
});
