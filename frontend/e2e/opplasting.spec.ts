import { expect, test, type Page } from "@playwright/test";

// Story 6.2: topplinje, opplasting og valideringsrapport. Testene kjører mot
// ekte backend med seed (`syntetisk.csv`). Forventede tekster er skrevet ordrett
// fra EXPERIENCE.md og backendens meldingsmaler, ikke lest fra koden.

const KJORING_PAAGAAR = "Kjører validering og prognose – dette kan ta opptil ett minutt";
const AVVIST = "Fila ble avvist. Ingenting er lagret.";
const FIL_FOR_STOR =
  "Fila er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen.";
const TIDSPUNKT = /^\d{2}\.\d{2}\.\d{4} kl\. \d{2}\.\d{2}$/;

/** Teksten som regex, med alle metategn escapet. */
function somRegex(tekst: string): string {
  return tekst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}

/** 13 måneder fra 2025-01 til 2026-01: nivå *sesongnaiv*, flagget kort historikk. */
function maaneder(): string[] {
  return Array.from({ length: 13 }, (_, i) => {
    const aar = 2025 + Math.floor(i / 12);
    return `${aar}-${String((i % 12) + 1).padStart(2, "0")}`;
  });
}

/** To produkter. Månedene i `hull` mangler for P-A og blir fylt inn med 0. */
function godkjentCsv(hull: string[] = []): string {
  const rader = ["produkt_id,maaned,antall"];
  for (const produkt of ["P-A", "P-B"]) {
    for (const maaned of maaneder()) {
      if (produkt === "P-A" && hull.includes(maaned)) continue;
      rader.push(`${produkt},${maaned},10`);
    }
  }
  return rader.join("\n") + "\n";
}

/** UJ-2: et duplikat og `12,5` i en fil med semikolon. */
const UJ2_CSV = [
  "produkt_id;maaned;antall",
  "P-104;2025-01;5",
  "P-104;2025-02;5",
  "P-104;2025-03;5",
  "P-104;2025-03;6",
  "P-105;2025-01;12,5",
].join("\n");
const UJ2_FEIL = [
  "Duplikat: P-104, 2025-03 (rad 4 og 5)",
  "Rad 6: antall må være et heltall ≥ 0",
];

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}

function lastOppKnapp(page: Page) {
  return page.getByRole("button", { name: "Last opp CSV" });
}

function rapportOverskrift(page: Page) {
  return page.locator('[data-omraade="rapport"]').getByRole("heading", { level: 2 });
}

/** Klikker **Last opp CSV** og velger fila i nettleserens filvelger. */
async function lastOpp(page: Page, navn: string, innhold: string | Buffer) {
  const valg = page.waitForEvent("filechooser");
  await lastOppKnapp(page).click();
  const filvelger = await valg;
  expect(filvelger.isMultiple()).toBe(false);
  await filvelger.setFiles({
    name: navn,
    mimeType: "text/csv",
    buffer: typeof innhold === "string" ? Buffer.from(innhold, "utf8") : innhold,
  });
}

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

async function aapneSide(page: Page) {
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
}

test("datasettvelgeren viser seed-datasettet med riktig format og første valg", async ({ page }) => {
  await aapneSide(page);

  const header = page.getByRole("banner");
  await expect(header).toContainText("PROGNOS");
  await expect(header).toHaveCSS("position", "static");
  await expect(page.getByText("Datasett", { exact: true })).toBeVisible();
  const knapp = lastOppKnapp(page);
  await expect(knapp).toHaveAttribute("aria-describedby", "kolonnekrav");
  await expect(page.locator("#kolonnekrav")).toHaveText(
    "CSV med kolonnene produkt_id, maaned, antall",
  );
  await expect(page.locator('input[type="file"]')).toHaveAttribute("accept", ".csv");

  // UX-DR5: kanten er `{colors.input}` (#767C85 i DESIGN.md).
  await expect(velger(page)).toHaveCSS("border-top-color", "rgb(118, 124, 133)");

  await velger(page).click();
  const valg = page.getByRole("option");
  const syntetisk = valg.filter({ hasText: /^syntetisk\.csv · / });
  await expect(syntetisk).toHaveCount(1);
  const tekst = (await syntetisk.textContent()) ?? "";
  expect(tekst.replace(/^syntetisk\.csv · /, "")).toMatch(TIDSPUNKT);

  const foerste = (await valg.first().textContent()) ?? "";
  await page.keyboard.press("Escape");
  await expect(velger(page)).toHaveText(foerste);
});

test("godkjent opplasting gir lasteboks, nytt datasett, sammenfoldet rapport og fokus", async ({ page }) => {
  await aapneSide(page);
  const slipp = await holdOpplasting(page);
  const navn = unikt("godkjent");

  await lastOpp(page, navn, godkjentCsv(["2025-06"]));
  await expect(page.getByRole("status")).toHaveText(KJORING_PAAGAAR);
  slipp();

  await expect(page.getByRole("status")).toHaveText("");
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  const h2 = rapportOverskrift(page);
  await expect(h2).toHaveText("✓ 2 produkter godkjent · 2 flagget (kort historikk)");
  await expect(
    page.getByRole("heading", {
      level: 2,
      name: "2 produkter godkjent · 2 flagget (kort historikk)",
      exact: true,
    }),
  ).toBeVisible();
  await expect(h2).toBeFocused();
  await expect(page.getByText("Fordeling: ingen 0 · sesongnaiv 2 · ets 0")).toBeVisible();
  const vis = page.getByRole("button", { name: "Vis advarsler (1)" });
  await expect(vis).toHaveAttribute("aria-expanded", "false");
  await expect(page.getByText("P-A: 1 måned fylt inn med 0 (2025-06)")).toHaveCount(0);
});

test("UJ-2-fila gir rød rapport med begge feilene, og forrige datasett blir stående", async ({ page }) => {
  await aapneSide(page);
  const foer = await velger(page).textContent();

  await lastOpp(page, unikt("uj2"), UJ2_CSV);

  const h2 = rapportOverskrift(page);
  await expect(h2).toHaveText(`${AVVIST} · 2 feil`);
  await expect(h2).toBeFocused();
  await expect(page.locator("[data-feilliste] li")).toHaveText(UJ2_FEIL);
  await expect(velger(page)).toHaveText(foer ?? "");
});

test("en fil med mange feil gir scrollende feilliste som region", async ({ page }) => {
  await aapneSide(page);
  const rader = ["produkt_id,maaned,antall"];
  for (let i = 0; i < 40; i++) rader.push(`P-${i},2025-01,x`);

  await lastOpp(page, unikt("mange"), rader.join("\n"));

  await expect(rapportOverskrift(page)).toHaveText(`${AVVIST} · 40 feil`);
  const region = page.getByRole("region", { name: "Feil i fila" });
  await expect(region).toBeVisible();
  await expect(region).toHaveAttribute("tabindex", "0");
  await expect(region.locator("li")).toHaveCount(40);
  await expect(region.locator("li").first()).toHaveText("Rad 2: antall må være et heltall ≥ 0");
  const { scrollHeight, clientHeight } = await region.evaluate((e) => ({
    scrollHeight: e.scrollHeight,
    clientHeight: e.clientHeight,
  }));
  expect(clientHeight).toBeLessThanOrEqual(320);
  expect(scrollHeight).toBeGreaterThan(clientHeight);
});

test("«Vis advarsler» og «Skjul advarsler» for en fil med utfylte måneder", async ({ page }) => {
  await aapneSide(page);
  await lastOpp(page, unikt("advarsler"), godkjentCsv(["2025-03", "2025-04"]));
  await expect(rapportOverskrift(page)).toBeFocused();

  const advarsel = page.getByText("P-A: 2 måneder fylt inn med 0 (2025-03, 2025-04)");
  await expect(advarsel).toHaveCount(0);
  await page.getByRole("button", { name: "Vis advarsler (1)" }).click();
  await expect(advarsel).toBeVisible();
  const skjul = page.getByRole("button", { name: "Skjul advarsler" });
  await expect(skjul).toHaveAttribute("aria-expanded", "true");
  await skjul.click();
  await expect(advarsel).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Vis advarsler (1)" })).toBeVisible();
});

test("bytte av datasett viser rapporten fra den opplastingen uten ny kjøring (UJ-4)", async ({ page }) => {
  await aapneSide(page);
  const navn = unikt("uj4");
  await lastOpp(page, navn, godkjentCsv(["2025-06"]));
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );
  // Ny side: det nye datasettet er valgt (nyeste), og ingen andre ligger i hurtigbufferen.
  // Da avhenger testen ikke av rekkefølgen.
  await page.reload();
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );
  await page.getByRole("button", { name: "Vis advarsler (1)" }).click();

  const poster: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST") poster.push(r.url());
  });
  let slipp!: () => void;
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route(/\/api\/datasets\/\d+$/, async (route) => {
    await sluppet;
    await route.fallback();
  });

  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();

  const laster = page.locator('[data-rapport="laster"]');
  await expect(laster).toHaveAttribute("aria-busy", "true");
  await expect(laster.locator('[data-slot="skeleton"]').first()).toBeVisible();
  await expect(page.locator("[data-app-rot]")).not.toHaveAttribute("inert");
  await expect(page.getByRole("status")).toHaveText("");
  slipp();

  // Fasiten for seed: 24 produkter, 1 under 12 måneder, 2 på 12–23 og 21 på 24 eller flere.
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 24 produkter godkjent · 3 flagget (kort historikk)",
  );
  await expect(page.getByText("Fordeling: ingen 1 · sesongnaiv 2 · ets 21")).toBeVisible();

  await velger(page).click();
  await page.getByRole("option", { name: new RegExp(`^${somRegex(navn)} · `) }).click();
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );
  // Rapporten er foldet sammen igjen etter byttet.
  await expect(page.getByRole("button", { name: "Vis advarsler (1)" })).toHaveAttribute(
    "aria-expanded",
    "false",
  );
  expect(poster).toEqual([]);
});

test("«Lukk» etter avvist fil gir den godkjente rapporten og fokus på Last opp CSV", async ({ page }) => {
  await aapneSide(page);
  const godkjent = await rapportOverskrift(page).textContent();

  await lastOpp(page, unikt("lukk"), UJ2_CSV);
  await expect(rapportOverskrift(page)).toHaveText(`${AVVIST} · 2 feil`);

  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(rapportOverskrift(page)).toHaveText(godkjent ?? "");
  await expect(lastOppKnapp(page)).toBeFocused();
});

test("lasteboksen har `role=status`-teksten, og app-roten er inert under kjøring", async ({ page }) => {
  await aapneSide(page);
  const status = page.getByRole("status");
  await expect(status).toHaveCount(1);
  await expect(status).toHaveText("");
  const rot = page.locator("[data-app-rot]");
  await expect(rot).not.toHaveAttribute("inert");

  const slipp = await holdOpplasting(page);
  await lastOpp(page, unikt("inert"), godkjentCsv());

  await expect(status).toHaveText(KJORING_PAAGAAR);
  await expect(rot).toHaveAttribute("inert", "");
  await expect(page.locator("[data-lasteboks]")).toBeFocused();
  // Lasteboksen ligger utenfor app-roten.
  await expect(rot.locator("[data-lasteboks]")).toHaveCount(0);
  slipp();

  await expect(rot).not.toHaveAttribute("inert");
  await expect(status).toHaveText("");
  await expect(rapportOverskrift(page)).toBeFocused();
});

test("en fil over 10 MB gir *Fil avvist* uten forespørsel", async ({ page }) => {
  await aapneSide(page);
  const foer = await velger(page).textContent();
  const poster: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/api/datasets")) poster.push(r.url());
  });

  const grense = 10 * 1024 * 1024;
  const overskrift = Buffer.from("produkt_id,maaned,antall\n", "utf8");
  const fil = Buffer.concat([overskrift, Buffer.alloc(grense + 1 - overskrift.length, "x")]);
  expect(fil.length).toBe(10_485_761);
  await lastOpp(page, "stor.csv", fil);

  const h2 = rapportOverskrift(page);
  await expect(h2).toHaveText(`${AVVIST} · 1 feil`);
  await expect(h2).toBeFocused();
  await expect(page.locator("[data-feilliste] li")).toHaveText([FIL_FOR_STOR]);
  await expect(velger(page)).toHaveText(foer ?? "");
  expect(poster).toEqual([]);
});

// Matrisen i speccen, «Andre utfall»: visningen kommer i 6.3. Her sjekkes bare at
// sløret fjernes, fokus går til rapportoverskriften og dashbordet er uendret.
for (const [navn, svar] of [
  ["409", { status: 409, body: JSON.stringify({ detail: "En annen opplasting pågår." }) }],
  [
    "500 med `{rapport}`",
    {
      status: 500,
      body: JSON.stringify({
        rapport: {
          status: "feilet",
          feil: [{ kode: "kjoring", melding: "x", rader: [] }],
          advarsler: [],
          antall_produkter: 0,
          per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
          antall_kort_historikk: 0,
        },
      }),
    },
  ],
  ["ingen kontakt", null],
] as const) {
  test(`opplasting med utfallet ${navn} fjerner sløret og gir fokus på rapporten`, async ({ page }) => {
    await aapneSide(page);
    const foer = await velger(page).textContent();
    const overskrift = await rapportOverskrift(page).textContent();
    await page.route("**/api/datasets", async (route) => {
      if (route.request().method() !== "POST") return route.fallback();
      if (svar === null) return route.abort("connectionrefused");
      return route.fulfill({ ...svar, contentType: "application/json" });
    });

    await lastOpp(page, unikt("annet"), godkjentCsv());

    const rot = page.locator("[data-app-rot]");
    await expect(rot).not.toHaveAttribute("inert");
    await expect(page.getByRole("status")).toHaveText("");
    await expect(rapportOverskrift(page)).toBeFocused();
    await expect(rapportOverskrift(page)).toHaveText(overskrift ?? "");
    await expect(velger(page)).toHaveText(foer ?? "");
  });
}

test("tidsavbrudd i opplastingen fjerner sløret etter 120 s og gir fokus på rapporten", async ({ page }) => {
  await page.clock.install();
  await aapneSide(page);
  const foer = await velger(page).textContent();
  // POST-en blir aldri besvart, så bare klientens frist kan avslutte den.
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
  });

  await lastOpp(page, unikt("tidsavbrudd"), godkjentCsv());
  const rot = page.locator("[data-app-rot]");
  await expect(rot).toHaveAttribute("inert", "");

  await page.clock.runFor(119_000);
  await expect(rot).toHaveAttribute("inert", "");
  await page.clock.runFor(2_000);

  await expect(rot).not.toHaveAttribute("inert");
  await expect(page.getByRole("status")).toHaveText("");
  await expect(rapportOverskrift(page)).toBeFocused();
  await expect(velger(page)).toHaveText(foer ?? "");
});

test("avbrutt filvelger gjør ingenting", async ({ page }) => {
  await aapneSide(page);
  const overskrift = await rapportOverskrift(page).textContent();
  const poster: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST") poster.push(r.url());
  });

  const valg = page.waitForEvent("filechooser");
  await lastOppKnapp(page).click();
  await (await valg).setFiles([]);

  await expect(page.locator("[data-app-rot]")).not.toHaveAttribute("inert");
  await expect(page.getByRole("status")).toHaveText("");
  await expect(rapportOverskrift(page)).toHaveText(overskrift ?? "");
  expect(poster).toEqual([]);
});

test("gyldig CSV på nøyaktig 10 MB sendes og gir ikke *Fil avvist*", async ({ page }) => {
  await aapneSide(page);
  const poster: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/api/datasets")) poster.push(r.url());
  });

  // Samme fyll som i filstoerrelse.spec.ts: 120 produkter, fyllet delt på radene.
  const grense = 10 * 1024 * 1024;
  const overskrift = "produkt_id,maaned,antall,fyll\n";
  const produkter = 120;
  const rader = Array.from(
    { length: produkter },
    (_, i) => `P-${String(i).padStart(3, "0")},2025-01,${i},`,
  );
  const fast =
    Buffer.byteLength(overskrift) + rader.reduce((sum, r) => sum + r.length + 1, 0);
  const fyll = Math.floor((grense - fast) / produkter);
  const rest = (grense - fast) % produkter;
  const fil = Buffer.from(
    overskrift +
      rader.map((r, i) => r + "x".repeat(fyll + (i < rest ? 1 : 0)) + "\n").join(""),
    "utf8",
  );
  expect(fil.length).toBe(10_485_760);

  await lastOpp(page, unikt("grensen"), fil);

  const h2 = rapportOverskrift(page);
  await expect(h2).toHaveText("✓ 120 produkter godkjent · 120 flagget (kort historikk)", {
    timeout: 60_000,
  });
  await expect(h2).toBeFocused();
  await expect(page.locator("[data-feilliste]")).toHaveCount(0);
  expect(poster).toHaveLength(1);
});

test("samme fil to ganger sender to forespørsler, og nytt datasettvalg fjerner avvisningen", async ({ page }) => {
  await aapneSide(page);
  // Et nytt datasett blir valgt, så syntetisk.csv kan velges etterpå.
  await lastOpp(page, unikt("foer-avvisning"), godkjentCsv());
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );

  const poster: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/api/datasets")) poster.push(r.url());
  });
  const navn = unikt("to-ganger");
  await lastOpp(page, navn, UJ2_CSV);
  await expect(rapportOverskrift(page)).toHaveText(`${AVVIST} · 2 feil`);
  await expect.poll(() => poster.length).toBe(1);
  // Playwright sender `change` også når samme fil velges igjen, men nettleseren
  // gjør det ikke. Derfor sjekkes det at filvelgeren er tømt etter valget.
  await expect(page.locator('input[type="file"]')).toHaveJSProperty("value", "");
  await lastOpp(page, navn, UJ2_CSV);
  await expect.poll(() => poster.length).toBe(2);
  await expect(rapportOverskrift(page)).toHaveText(`${AVVIST} · 2 feil`);

  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();
  await expect(page.locator("[data-feilliste]")).toHaveCount(0);
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 24 produkter godkjent · 3 flagget (kort historikk)",
  );
  await expect(velger(page)).toHaveText(/^syntetisk\.csv · /);
});
