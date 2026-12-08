import { expect, test, type Page, type Request, type Response } from "@playwright/test";

// Story 6.4: produktliste med de svakeste øverst og søk. Testene kjører mot
// ekte backend med seed (`syntetisk.csv`). Forventede tekster er skrevet ordrett
// fra EXPERIENCE.md og fasiten for seed, ikke lest fra koden. Rekkefølgen
// sammenlignes med svaret fra API-et, som er kilden for `rang`.

/** Hardt mellomrom (U+00A0) mellom tall og prosenttegn. */
const HARDT = " ";
const INGEN_KONTAKT =
  "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.";
const PRODUKTDETALJ = /\/api\/datasets\/\d+\/products\/[^/]+$/;
const PRODUKTER = /\/api\/datasets\/\d+\/products$/;

type Produkt = {
  produkt_id: string;
  liste_wape: number | null;
  flagg_kort_historikk: boolean;
  flagg_ets_taper: boolean;
  rang: number;
};

/** Teksten som regex, med alle metategn escapet. */
function somRegex(tekst: string): string {
  return tekst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}

/** `antall` måneder som slutter i 2026-01. */
function maaneder(antall: number): string[] {
  return Array.from({ length: antall }, (_, i) => {
    const indeks = 2026 * 12 + 0 - (antall - 1) + i;
    return `${Math.floor(indeks / 12)}-${String((indeks % 12) + 1).padStart(2, "0")}`;
  });
}

/** To produkter med 13 måneder: godkjent, nivå *sesongnaiv*. */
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

function rader(page: Page) {
  return liste(page).getByRole("option");
}

function rad(page: Page, produkt_id: string) {
  return liste(page).locator(`[data-produkt-id="${produkt_id}"]`);
}

function soek(page: Page) {
  return page.getByLabel("Søk produkt-ID");
}

function teller(page: Page) {
  return page.locator('nav[aria-label="Produkter"] [aria-live="polite"]');
}

async function radIder(page: Page): Promise<string[]> {
  return rader(page).evaluateAll((el) => el.map((e) => e.getAttribute("data-produkt-id") ?? ""));
}

/**
 * Laster opp direkte mot API-et, så produktene ikke er hentet i siden ennå.
 * Det nye datasettet er nyest og blir valgt når siden åpnes.
 */
async function lastOppViaApi(page: Page, navn: string, innhold: string): Promise<number> {
  const svar = await page.request.post("/api/datasets", {
    multipart: { fil: { name: navn, mimeType: "text/csv", buffer: Buffer.from(innhold, "utf8") } },
  });
  expect(svar.status()).toBe(201);
  return ((await svar.json()) as { datasett_id: number }).datasett_id;
}

async function lastOpp(page: Page, navn: string, innhold: string) {
  const valg = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Last opp CSV" }).click();
  await (await valg).setFiles({
    name: navn,
    mimeType: "text/csv",
    buffer: Buffer.from(innhold, "utf8"),
  });
}

async function datasettId(page: Page, filnavn: string): Promise<number> {
  const svar = await page.request.get("/api/datasets");
  const alle = (await svar.json()) as { id: number; filnavn: string }[];
  const treff = alle.filter((d) => d.filnavn === filnavn);
  expect(treff.length).toBeGreaterThan(0);
  // Lista er sortert nyeste først. Seed er det eldste med navnet.
  return treff[treff.length - 1].id;
}

async function produkterFraApi(page: Page, id: number): Promise<Produkt[]> {
  const svar = await page.request.get(`/api/datasets/${id}/products`);
  expect(svar.status()).toBe(200);
  return (await svar.json()) as Produkt[];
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
  await expect(rader(page)).toHaveCount(24);
}

/** Samler GET-forespørsler mot produktdetaljen med tidspunkt. */
function samleDetaljer(page: Page) {
  const hentet: { url: string; tid: number }[] = [];
  page.on("request", (r: Request) => {
    if (r.method() === "GET" && PRODUKTDETALJ.test(r.url())) {
      hentet.push({ url: r.url(), tid: Date.now() });
    }
  });
  return hentet;
}

function detaljUrl(id: number, kodet: string): string {
  return `/api/datasets/${id}/products/${kodet}`;
}

/** Henting av detaljen for `produkt_id` som starter under 200 ms etter `tid`. */
async function forventUmiddelbarHenting(
  hentet: { url: string; tid: number }[],
  id: number,
  produkt_id: string,
  tid: number,
) {
  const sti = detaljUrl(id, encodeURIComponent(produkt_id));
  await expect.poll(() => hentet.some((h) => new URL(h.url).pathname === sti)).toBe(true);
  const foerste = hentet.find((h) => new URL(h.url).pathname === sti)!;
  expect(foerste.tid - tid).toBeLessThan(200);
}

// --- Rekkefølge og autovalg -------------------------------------------------------

test("rekkefølgen er lik `rang` fra API-et, og de flaggede står øverst", async ({ page }) => {
  await aapneSeed(page);
  const fraApi = await produkterFraApi(page, await datasettId(page, "syntetisk.csv"));

  expect(await radIder(page)).toEqual(fraApi.map((p) => p.produkt_id));
  expect(fraApi.map((p) => p.rang)).toEqual(fraApi.map((_, i) => i + 1));
  // Fasiten for seed: P-123 (kort historikk) er svakest, og de ni flaggede står
  // øverst (FR-19).
  expect((await radIder(page))[0]).toBe("P-123");
  const flagget = fraApi.map((p) => p.flagg_kort_historikk || p.flagg_ets_taper);
  expect(flagget.slice(0, 9)).toEqual(Array(9).fill(true));
  expect(flagget.slice(9)).toEqual(Array(15).fill(false));
  await expect(rader(page).nth(0).locator("[data-flagg]")).toHaveCount(1);
  await expect(rader(page).nth(9).locator("[data-flagg]")).toHaveCount(0);
  // Linje 1: `produkt_id` til venstre og WAPE høyrejustert.
  await expect(rader(page).nth(0)).toContainText("P-123");
  await expect(rader(page).nth(0)).toContainText(`20,9${HARDT}%`);
});

test("første rad er valgt etter innlasting, og detaljen hentes med en gang", async ({ page }) => {
  const hentet = samleDetaljer(page);
  await page.goto("/");
  await expect(rader(page).first()).toBeVisible();

  const svar = await page.request.get("/api/datasets");
  const id = ((await svar.json()) as { id: number }[])[0].id;
  const fraApi = await produkterFraApi(page, id);
  const foerste = fraApi[0].produkt_id;

  await expect(rader(page).first()).toHaveAttribute("aria-selected", "true");
  await expect(rader(page).first()).toHaveAttribute("data-produkt-id", foerste);
  await expect(liste(page).locator('[aria-selected="true"]')).toHaveCount(1);
  await expect
    .poll(() => hentet.map((h) => new URL(h.url).pathname))
    .toContain(detaljUrl(id, encodeURIComponent(foerste)));
});

// --- Tastatur ---------------------------------------------------------------------

test("pil ned velger neste rad og gir én forespørsel etter 200 ms, Home og End virker", async ({ page }) => {
  await aapneSeed(page);
  const id = await datasettId(page, "syntetisk.csv");
  const ider = await radIder(page);
  await expect(rad(page, ider[0])).toHaveAttribute("aria-selected", "true");

  // Tab fra søket: valgt rad får fokus (ett tabstopp).
  await soek(page).focus();
  await page.keyboard.press("Tab");
  await expect(rad(page, ider[0])).toBeFocused();
  await expect(liste(page).locator('[tabindex="0"]')).toHaveCount(1);

  const hentet = samleDetaljer(page);
  const trykket = Date.now();
  await page.keyboard.press("ArrowDown");
  await expect(rad(page, ider[1])).toHaveAttribute("aria-selected", "true");
  await expect(rad(page, ider[1])).toBeFocused();
  await expect(rad(page, ider[0])).toHaveAttribute("aria-selected", "false");

  const neste = detaljUrl(id, encodeURIComponent(ider[1]));
  await expect.poll(() => hentet.filter((h) => new URL(h.url).pathname === neste).length).toBe(1);
  const foersteHenting = hentet.find((h) => new URL(h.url).pathname === neste)!;
  expect(foersteHenting.tid - trykket).toBeGreaterThanOrEqual(200);
  // Naboen som ikke er hentet, hentes på forhånd.
  const nabo = detaljUrl(id, encodeURIComponent(ider[2]));
  await expect.poll(() => hentet.some((h) => new URL(h.url).pathname === nabo)).toBe(true);
  await page.waitForTimeout(400);
  expect(hentet.filter((h) => new URL(h.url).pathname === neste)).toHaveLength(1);

  await page.keyboard.press("End");
  const siste = ider[ider.length - 1];
  await expect(rad(page, siste)).toHaveAttribute("aria-selected", "true");
  await expect(rad(page, siste)).toBeFocused();
  await expect(rad(page, siste)).toBeInViewport();

  await page.keyboard.press("ArrowUp");
  const nestSiste = ider[ider.length - 2];
  await expect(rad(page, nestSiste)).toHaveAttribute("aria-selected", "true");
  await expect(rad(page, nestSiste)).toBeFocused();
  await expect(rad(page, siste)).toHaveAttribute("aria-selected", "false");

  await page.keyboard.press("Home");
  await expect(rad(page, ider[0])).toHaveAttribute("aria-selected", "true");
  await expect(rad(page, ider[0])).toBeFocused();
  await expect(liste(page).locator('[aria-selected="true"]')).toHaveCount(1);
});

test("tre raske piltaster henter bare raden etter siste tastetrykk", async ({ page }) => {
  await aapneSeed(page);
  const id = await datasettId(page, "syntetisk.csv");
  const ider = await radIder(page);
  await soek(page).focus();
  await page.keyboard.press("Tab");
  await expect(rad(page, ider[0])).toBeFocused();

  const hentet = samleDetaljer(page);
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await expect(rad(page, ider[3])).toHaveAttribute("aria-selected", "true");

  const stier = () => hentet.map((h) => new URL(h.url).pathname);
  const maal = detaljUrl(id, encodeURIComponent(ider[3]));
  await expect.poll(() => stier().includes(maal)).toBe(true);
  await page.waitForTimeout(400);
  expect(stier().filter((s) => s === maal)).toHaveLength(1);
  // Ingen henting for radene det ble trykket forbi, før raden etter siste
  // tastetrykk. Naboene kan hentes etterpå.
  const foer = stier().slice(0, stier().indexOf(maal));
  expect(foer).not.toContain(detaljUrl(id, encodeURIComponent(ider[1])));
  expect(foer).not.toContain(detaljUrl(id, encodeURIComponent(ider[2])));
});

// --- Rad, navn og flagg -------------------------------------------------------------

test("det tilgjengelige navnet på en flagget rad", async ({ page }) => {
  await aapneSeed(page);

  await expect(rad(page, "P-109")).toHaveAttribute(
    "aria-label",
    `P-109, WAPE 17,9${HARDT}%, flagg: ETS taper`,
  );
  await expect(rad(page, "P-121")).toHaveAttribute(
    "aria-label",
    "P-121, WAPE ingen backtest, flagg: kort historikk",
  );
  await expect(rad(page, "P-117")).toHaveAttribute("aria-label", `P-117, WAPE 45,7${HARDT}%`);
  await expect(liste(page).getByRole("option", { name: `P-109, WAPE 17,9${HARDT}%, flagg: ETS taper` })).toHaveCount(1);

  // «–» med den skjulte teksten «ingen backtest».
  const wape = rad(page, "P-121").locator("[data-wape]");
  await expect(wape.locator('[aria-hidden="true"]')).toHaveText("–");
  await expect(wape.locator(".sr-only")).toHaveText("ingen backtest");
});

test("flagget har ikon og tekst, ikonet er `aria-hidden`, og flagget er ikke rødt", async ({ page }) => {
  await aapneSeed(page);

  for (const [produkt_id, tekst, ikon] of [
    ["P-109", "ETS taper", "lucide-arrow-down"],
    ["P-123", "kort historikk", "lucide-clock"],
  ] as const) {
    const flagg = rad(page, produkt_id).locator("[data-flagg]");
    await expect(flagg).toHaveCount(1);
    await expect(flagg).toHaveText(tekst);
    const svg = flagg.locator("svg");
    await expect(svg).toHaveCount(1);
    await expect(svg).toHaveClass(new RegExp(ikon));
    await expect(svg).toHaveAttribute("aria-hidden", "true");
    // `flag-badge`: tekst i `foreground`, bakgrunn `surface-subtle`, ikke interaktiv.
    await expect(flagg).toHaveCSS("color", "rgb(31, 35, 40)");
    await expect(flagg).toHaveCSS("background-color", "rgb(246, 247, 248)");
    await expect(flagg.locator("button, a, [tabindex]")).toHaveCount(0);
  }
});

// --- Søk ------------------------------------------------------------------------------

test("søk på små bokstaver gir treff på store, rekkefølgen beholdes, telleren oppdateres, og Esc tømmer", async ({ page }) => {
  await aapneSeed(page);
  const fraApi = await produkterFraApi(page, await datasettId(page, "syntetisk.csv"));
  await expect(teller(page)).toHaveText("Viser 24 av 24");

  await soek(page).fill("p-12");
  // Telleren venter 500 ms etter siste tastetrykk, så den leses med en gang.
  const tellerFoer = await teller(page).textContent();
  // Fasiten: P-120–P-124 i rekkefølgen fra `rang`.
  const forventet = fraApi.map((p) => p.produkt_id).filter((p) => p.startsWith("P-12"));
  expect([...forventet].sort()).toEqual(["P-120", "P-121", "P-122", "P-123", "P-124"]);
  await expect(rader(page)).toHaveCount(5);
  expect(await radIder(page)).toEqual(forventet);
  expect(tellerFoer).toBe("Viser 24 av 24");
  await expect(teller(page)).toHaveText("Viser 5 av 24");

  await soek(page).press("Escape");
  await expect(soek(page)).toHaveValue("");
  await expect(rader(page)).toHaveCount(24);
  await expect(teller(page)).toHaveText("Viser 24 av 24");
});

test("valgt produkt er fortsatt valgt når søket fjerner det, og blir markert igjen", async ({ page }) => {
  await aapneSeed(page);
  const id = await datasettId(page, "syntetisk.csv");
  const hentet = samleDetaljer(page);
  // Klikk henter detaljen med en gang.
  const klikket = Date.now();
  await rad(page, "P-117").click();
  await expect(rad(page, "P-117")).toHaveAttribute("aria-selected", "true");
  await forventUmiddelbarHenting(hentet, id, "P-117", klikket);

  await soek(page).fill("p-12");
  await expect(rader(page)).toHaveCount(5);
  await expect(liste(page).locator('[aria-selected="true"]')).toHaveCount(0);

  // Tab inn: første treff får fokus uten å bli valgt.
  await soek(page).focus();
  await page.keyboard.press("Tab");
  await expect(rad(page, "P-123")).toBeFocused();
  await expect(rad(page, "P-123")).toHaveAttribute("aria-selected", "false");

  await soek(page).fill("");
  await expect(rader(page)).toHaveCount(24);
  await expect(rad(page, "P-117")).toHaveAttribute("aria-selected", "true");
  await expect(liste(page).locator('[aria-selected="true"]')).toHaveCount(1);

  // Enter og mellomrom på en rad med fokus velger og henter med en gang. P-123
  // er hentet ved autovalget, så det brukes rader som ikke er hentet.
  for (const [produkt_id, tast] of [
    ["P-124", "Enter"],
    ["P-120", "Space"],
  ] as const) {
    await soek(page).fill(produkt_id.toLowerCase());
    await expect(rader(page)).toHaveCount(1);
    await soek(page).focus();
    await page.keyboard.press("Tab");
    await expect(rad(page, produkt_id)).toBeFocused();
    await expect(rad(page, produkt_id)).toHaveAttribute("aria-selected", "false");
    const trykket = Date.now();
    await page.keyboard.press(tast);
    await expect(rad(page, produkt_id)).toHaveAttribute("aria-selected", "true");
    await forventUmiddelbarHenting(hentet, id, produkt_id, trykket);
  }
});

test("*Søk uten treff* og «Tøm søk»", async ({ page }) => {
  await aapneSeed(page);
  await rad(page, "P-117").click();

  await soek(page).fill("xyz");
  await expect(page.getByText("Ingen produkter matcher «xyz».", { exact: true })).toBeVisible();
  await expect(liste(page)).toHaveCount(0);
  await expect(teller(page)).toHaveText("Viser 0 av 24");

  await page.getByRole("button", { name: "Tøm søk" }).click();
  await expect(soek(page)).toHaveValue("");
  await expect(soek(page)).toBeFocused();
  await expect(rader(page)).toHaveCount(24);
  await expect(rad(page, "P-117")).toHaveAttribute("aria-selected", "true");
});

// --- Datasett byttes og GET-feil --------------------------------------------------------

test("søket tømmes ved bytte av datasett, så valgt første rad er synlig", async ({ page }) => {
  const navn = unikt("soek-bytte");
  await lastOppViaApi(page, navn, toProdukterCsv());
  await aapneSeed(page);
  await soek(page).fill("p-12");
  await expect(rader(page)).toHaveCount(5);

  await velger(page).click();
  await page.getByRole("option", { name: new RegExp(`^${somRegex(navn)} · `) }).click();
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(soek(page)).toHaveValue("");
  await expect(rader(page)).toHaveCount(2);
  await expect(rad(page, "P-A")).toBeVisible();
  await expect(rad(page, "P-A")).toHaveAttribute("aria-selected", "true");
  await expect(teller(page)).toHaveText("Viser 2 av 2");
});

test("bytte av datasett gir `aria-busy` på listen til produktene er kommet, så første rad", async ({ page }) => {
  const navn = unikt("to-produkter");
  await lastOppViaApi(page, navn, toProdukterCsv());
  const seed = await datasettId(page, "syntetisk.csv");
  await page.goto("/");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(rad(page, "P-A")).toHaveAttribute("aria-selected", "true");
  await rad(page, "P-B").click();
  await expect(rad(page, "P-B")).toHaveAttribute("aria-selected", "true");

  let slipp!: () => void;
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route(new RegExp(`/api/datasets/${seed}/products$`), async (route) => {
    await sluppet;
    await route.fallback();
  });

  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).last().click();
  const laster = page.locator('nav[aria-label="Produkter"] [aria-busy="true"]');
  await expect(laster).toBeVisible();
  await expect(laster.locator('[data-slot="skeleton"]').first()).toBeVisible();
  await expect(liste(page)).toHaveCount(0);
  slipp();

  await expect(laster).toHaveCount(0);
  await expect(rader(page)).toHaveCount(24);
  await expect(rad(page, "P-123")).toHaveAttribute("aria-selected", "true");

  // Tilbake til det opplastede datasettet: første rad, ikke P-B.
  await velger(page).click();
  await page.getByRole("option", { name: new RegExp(`^${somRegex(navn)} · `) }).click();
  await expect(rader(page)).toHaveCount(2);
  await expect(rad(page, "P-A")).toHaveAttribute("aria-selected", "true");
  await expect(rad(page, "P-B")).toHaveAttribute("aria-selected", "false");
});

test("produktene feiler ved bytte: *Ingen kontakt*, og velgeren går tilbake", async ({ page }) => {
  const navn = unikt("bytte-feil");
  await lastOppViaApi(page, navn, toProdukterCsv());
  await page.goto("/");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(rader(page)).toHaveCount(2);
  const seed = await datasettId(page, "syntetisk.csv");
  await page.route(new RegExp(`/api/datasets/${seed}/products$`), (route) =>
    route.fulfill({ status: 502, body: "" }),
  );

  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).last().click();
  const h2 = page.locator('[data-omraade="rapport"]').getByRole("heading", { level: 2 });
  await expect(h2).toHaveText(INGEN_KONTAKT);
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(rader(page)).toHaveCount(2);
});

test("produktene feiler ved første innlasting: *Ingen kontakt*, og «Lukk» henter på nytt", async ({ page }) => {
  await page.route(PRODUKTER, (route) => route.fulfill({ status: 502, body: "" }));
  await page.goto("/");
  const h2 = page.locator('[data-omraade="rapport"]').getByRole("heading", { level: 2 });
  await expect(h2).toHaveText(INGEN_KONTAKT);
  await expect(liste(page)).toHaveCount(0);

  await page.unroute(PRODUKTER);
  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(rader(page).first()).toHaveAttribute("aria-selected", "true");
});

test("201 der produktene ikke kan hentes etterpå, gir *Ingen kontakt*", async ({ page }) => {
  await aapneSeed(page);
  await page.route(PRODUKTER, (route) => route.fulfill({ status: 502, body: "" }));
  await lastOpp(page, unikt("oppfoelging"), toProdukterCsv());
  const h2 = page.locator('[data-omraade="rapport"]').getByRole("heading", { level: 2 });
  await expect(h2).toHaveText(INGEN_KONTAKT);
  await expect(velger(page)).toHaveText(/^syntetisk\.csv · /);
  await expect(rader(page)).toHaveCount(24);
});

// --- Spesielle id-er og udefinert WAPE ---------------------------------------------------

test("`P/1`, `P 1` og `Kjøttboller` gir 200 gjennom proxyen med den samme `produkt_id`", async ({ page }) => {
  await aapneSeed(page);
  const svar: Response[] = [];
  page.on("response", (r) => {
    if (r.request().method() === "GET" && PRODUKTDETALJ.test(r.url())) svar.push(r);
  });
  const rader13: string[] = ["produkt_id,maaned,antall"];
  for (const produkt of ["P/1", "P 1", "Kjøttboller"]) {
    for (const maaned of maaneder(13)) rader13.push(`${produkt},${maaned},10`);
  }
  const navn = unikt("spesielle");
  await lastOpp(page, navn, rader13.join("\n") + "\n");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(rader(page)).toHaveCount(3);
  const id = await datasettId(page, navn);

  for (const [produkt_id, kodet] of [
    ["P/1", "P%2F1"],
    ["P 1", "P%201"],
    ["Kjøttboller", "Kj%C3%B8ttboller"],
  ] as const) {
    await rad(page, produkt_id).click();
    await expect(rad(page, produkt_id)).toHaveAttribute("aria-selected", "true");
    const sti = detaljUrl(id, kodet);
    await expect
      .poll(() => svar.filter((r) => new URL(r.url()).pathname === sti && r.status() === 200).length)
      .toBeGreaterThan(0);
    const treff = svar.find((r) => new URL(r.url()).pathname === sti && r.status() === 200)!;
    expect(new URL(treff.url()).port).toBe("3000");
    expect(((await treff.json()) as { produkt_id: string }).produkt_id).toBe(produkt_id);
  }
});

test("udefinert WAPE vises som «–» med den skjulte teksten «udefinert»", async ({ page }) => {
  await aapneSeed(page);
  // 24 måneder der de siste 6 er 0: backtest finnes, men WAPE er udefinert.
  const linjer = ["produkt_id,maaned,antall"];
  maaneder(24).forEach((maaned, i) => linjer.push(`NULL-SALG,${maaned},${i < 18 ? 10 : 0}`));
  const navn = unikt("null-salg");
  await lastOpp(page, navn, linjer.join("\n") + "\n");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));

  const r = rad(page, "NULL-SALG");
  await expect(r).toHaveAttribute("aria-label", "NULL-SALG, WAPE udefinert");
  const wape = r.locator("[data-wape]");
  await expect(wape.locator('[aria-hidden="true"]')).toHaveText("–");
  await expect(wape.locator(".sr-only")).toHaveText("udefinert");
});

// --- Layout -------------------------------------------------------------------------------

test("listen er sticky og 300 px bred, 260 px ved 1024–1279 px", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await aapneSeed(page);
  const nav = page.locator('nav[aria-label="Produkter"]');
  await expect(nav).toHaveCSS("position", "sticky");
  await expect(nav.getByRole("heading", { level: 2, name: "Produkter" })).toBeVisible();
  expect((await page.locator('[data-omraade="produktliste"]').boundingBox())!.width).toBe(300);
  await expect(liste(page)).toHaveCSS("overflow-y", "auto");

  await page.setViewportSize({ width: 1100, height: 900 });
  await expect
    .poll(async () => (await page.locator('[data-omraade="produktliste"]').boundingBox())!.width)
    .toBe(260);
});
