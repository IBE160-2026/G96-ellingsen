import { expect, test, type Page, type Route } from "@playwright/test";

// Story 6.3: rapport ved feilet kjøring, opptatt tjeneste, tidsavbrudd og ingen
// kontakt. Feiltilstandene lages med `page.route` mot ekte backend med seed.
// Forventede tekster er skrevet ordrett fra EXPERIENCE.md og backendens
// meldinger, ikke lest fra koden.

const KJORING_FEILET = "Prognosen kunne ikke kjøres. Ingenting er lagret.";
const TIDSAVBRUDD = "Kjøringen tok mer enn to minutter og ble stoppet.";
const INGEN_KONTAKT =
  "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt.";
const AVVIST = "Filen ble avvist. Ingenting er lagret.";
const DETALJ = /\/api\/datasets\/\d+$/;

/** Teksten som regex, med alle metategn escapet. */
function somRegex(tekst: string): string {
  return tekst.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function unikt(navn: string): string {
  return `${navn}-${Date.now()}.csv`;
}

/** To produkter med 13 måneder: godkjent, nivå *sesongnaiv*. */
function godkjentCsv(): string {
  const rader = ["produkt_id,maaned,antall"];
  for (const produkt of ["P-A", "P-B"]) {
    for (let i = 0; i < 13; i++) {
      const aar = 2025 + Math.floor(i / 12);
      rader.push(`${produkt},${aar}-${String((i % 12) + 1).padStart(2, "0")},10`);
    }
  }
  return rader.join("\n") + "\n";
}

function feiletRapport(kode: string, melding: string) {
  return {
    rapport: {
      status: "feilet",
      feil: [{ kode, melding, rader: [] }],
      advarsler: [],
      antall_produkter: 0,
      per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
      antall_kort_historikk: 0,
    },
  };
}

function velger(page: Page) {
  return page.getByRole("combobox", { name: "Datasett" });
}

function lastOppKnapp(page: Page) {
  return page.getByRole("button", { name: "Last opp CSV" });
}

function rapportOmraade(page: Page) {
  return page.locator('[data-omraade="rapport"]');
}

function rapportOverskrift(page: Page) {
  return rapportOmraade(page).getByRole("heading", { level: 2 });
}

async function lastOpp(page: Page, navn: string, innhold: string) {
  const valg = page.waitForEvent("filechooser");
  await lastOppKnapp(page).click();
  await (await valg).setFiles({
    name: navn,
    mimeType: "text/csv",
    buffer: Buffer.from(innhold, "utf8"),
  });
}

async function aapneSide(page: Page) {
  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
}

/** De tre formene for *Ingen kontakt* i testlisten. */
const INGEN_KONTAKT_SVAR: [string, (route: Route) => Promise<void>][] = [
  ["nettverksfeil", (route) => route.abort("connectionrefused")],
  [
    "502",
    (route) =>
      route.fulfill({
        status: 502,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Bad Gateway" }),
      }),
  ],
  [
    "svar som ikke er JSON",
    (route) =>
      route.fulfill({ status: 200, contentType: "text/html", body: "<html>Feil</html>" }),
  ],
];

/** Den røde rapporten: rød variant uten ikon, `role="alert"` eller `aria-live`. */
async function forventRoed(page: Page, overskrift: string) {
  const h2 = rapportOverskrift(page);
  await expect(h2).toHaveText(overskrift);
  await expect(h2).toBeFocused();
  await expect(page.locator("[data-app-rot]")).not.toHaveAttribute("inert");
  await expect(page.getByRole("status")).toHaveText("");
  const omraade = rapportOmraade(page);
  await expect(omraade.locator('[role="alert"], [aria-live], svg')).toHaveCount(0);
  await expect(omraade.locator("section")).toHaveClass(/\bborder-destructive\b/);
}

/** «Lukk» gir den godkjente rapporten igjen og fokus på **Last opp CSV**. */
async function lukkOgForvent(page: Page, godkjent: string) {
  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(rapportOverskrift(page)).toHaveText(godkjent);
  await expect(lastOppKnapp(page)).toBeFocused();
}

// --- Opplasting: svar med `{rapport}` --------------------------------------------

for (const [navn, status, kode, melding] of [
  ["500 med `kjoring`", 500, "kjoring", "Beregningen ga et ugyldig resultat."],
  ["500 med `uventet`", 500, "uventet", "Det oppstod en uventet feil i PROGNOS. Feilen er logget."],
  [
    "500 med `tidsavbrudd`",
    500,
    "tidsavbrudd",
    "Kjøringen tok for lang tid og ble stoppet. Ingenting er lagret.",
  ],
  [
    "409 med `opptatt`",
    409,
    "opptatt",
    "En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.",
  ],
] as const) {
  test(`${navn} gir *Kjøring feilet* med meldingen fra backend uendret`, async ({ page }) => {
    await aapneSide(page);
    const foer = (await velger(page).textContent()) ?? "";
    const godkjent = (await rapportOverskrift(page).textContent()) ?? "";
    await page.route("**/api/datasets", async (route) => {
      if (route.request().method() !== "POST") return route.fallback();
      return route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(feiletRapport(kode, melding)),
      });
    });

    await lastOpp(page, unikt("feilet"), godkjentCsv());

    await forventRoed(page, KJORING_FEILET);
    await expect(rapportOmraade(page).locator("section > p")).toHaveText([melding]);
    await expect(rapportOmraade(page).getByText(TIDSAVBRUDD)).toHaveCount(0);
    await expect(velger(page)).toHaveText(foer);

    await lukkOgForvent(page, godkjent);
    await expect(velger(page)).toHaveText(foer);
  });
}

test("409 med `{detail}` gir overskriften uten tekst under", async ({ page }) => {
  await aapneSide(page);
  const foer = (await velger(page).textContent()) ?? "";
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    return route.fulfill({
      status: 409,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Conflict" }),
    });
  });

  await lastOpp(page, unikt("detail"), godkjentCsv());

  await forventRoed(page, KJORING_FEILET);
  await expect(rapportOmraade(page).locator("section > p")).toHaveCount(0);
  await expect(rapportOmraade(page)).not.toContainText("Conflict");
  await expect(velger(page)).toHaveText(foer);
});

test("klientens frist på 120 s gir *Kjøring feilet* med teksten om to minutter", async ({ page }) => {
  await page.clock.install();
  await aapneSide(page);
  const foer = (await velger(page).textContent()) ?? "";
  const godkjent = (await rapportOverskrift(page).textContent()) ?? "";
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

  await forventRoed(page, KJORING_FEILET);
  await expect(rapportOmraade(page).locator("section > p")).toHaveText([TIDSAVBRUDD]);
  await expect(velger(page)).toHaveText(foer);

  await lukkOgForvent(page, godkjent);
});

// --- Ingen kontakt ---------------------------------------------------------------

for (const [navn, svar] of INGEN_KONTAKT_SVAR) {
  test(`opplasting med ${navn} gir *Ingen kontakt* med fokus på teksten`, async ({ page }) => {
    await aapneSide(page);
    const foer = (await velger(page).textContent()) ?? "";
    const godkjent = (await rapportOverskrift(page).textContent()) ?? "";
    await page.route("**/api/datasets", async (route) => {
      if (route.request().method() !== "POST") return route.fallback();
      return svar(route);
    });

    await lastOpp(page, unikt("ingen-kontakt"), godkjentCsv());

    await forventRoed(page, INGEN_KONTAKT);
    await expect(velger(page)).toHaveText(foer);
    await lukkOgForvent(page, godkjent);
  });

  test(`bytte av datasett med ${navn} gir *Ingen kontakt*, og velgeren går tilbake`, async ({ page }) => {
    await aapneSide(page);
    const navnPaaFil = unikt("bytte");
    await lastOpp(page, navnPaaFil, godkjentCsv());
    const godkjent = "✓ 2 produkter godkjent · 2 flagget (kort historikk)";
    await expect(rapportOverskrift(page)).toHaveText(godkjent);
    // Ny side: bare det nye datasettet ligger i hurtigbufferen.
    await page.reload();
    const nytt = new RegExp(`^${somRegex(navnPaaFil)} · `);
    await expect(velger(page)).toHaveText(nytt);
    await expect(rapportOverskrift(page)).toHaveText(godkjent);
    await page.route(DETALJ, (route) => svar(route));

    await velger(page).click();
    await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();

    await forventRoed(page, INGEN_KONTAKT);
    await expect(velger(page)).toHaveText(nytt);
    await lukkOgForvent(page, godkjent);
    await expect(velger(page)).toHaveText(nytt);

    // Samme feil igjen, og et nytt datasettvalg fjerner den.
    await velger(page).click();
    await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();
    await forventRoed(page, INGEN_KONTAKT);
    await page.unroute(DETALJ);
    await velger(page).click();
    await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();
    await expect(rapportOverskrift(page)).toHaveText(
      "✓ 24 produkter godkjent · 3 flagget (kort historikk)",
    );
    await expect(velger(page)).toHaveText(/^syntetisk\.csv · /);
  });
}

test("*Ingen kontakt* når lista ikke kan hentes ved første innlasting, og «Lukk» henter på nytt", async ({ page }) => {
  let feil = true;
  await page.route("**/api/datasets", async (route) => {
    if (feil && route.request().method() === "GET") return route.abort("connectionrefused");
    return route.fallback();
  });

  await page.goto("/");
  await forventRoed(page, INGEN_KONTAKT);

  // «Lukk» henter på nytt, og hentingen feiler igjen.
  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(lastOppKnapp(page)).toBeFocused();
  await forventRoed(page, INGEN_KONTAKT);

  feil = false;
  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(lastOppKnapp(page)).toBeFocused();
});

test("404 for første detalj gir *Ingen kontakt*", async ({ page }) => {
  await page.route(DETALJ, (route) =>
    route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Not Found" }),
    }),
  );

  await page.goto("/");
  await forventRoed(page, INGEN_KONTAKT);
  await expect(rapportOmraade(page)).not.toContainText("Not Found");
});

test("*Ingen kontakt* når første detalj ikke kan hentes, og «Lukk» henter på nytt", async ({ page }) => {
  let feil = true;
  let slipp!: () => void;
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route(DETALJ, async (route) => {
    if (feil) return route.fulfill({ status: 502, body: "" });
    await sluppet;
    return route.fallback();
  });

  await page.goto("/");
  await forventRoed(page, INGEN_KONTAKT);

  feil = false;
  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(lastOppKnapp(page)).toBeFocused();
  // *Datasett byttes* mens detaljen hentes på nytt.
  const laster = page.locator('[data-rapport="laster"]');
  await expect(laster).toHaveAttribute("aria-busy", "true");
  slipp();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(lastOppKnapp(page)).toBeFocused();
});

test("201 der lista ikke kan hentes etterpå gir *Ingen kontakt*, og forrige valg står", async ({ page }) => {
  await aapneSide(page);
  const foer = (await velger(page).textContent()) ?? "";
  const godkjent = (await rapportOverskrift(page).textContent()) ?? "";
  let postet = false;
  let feil = true;
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() === "POST") {
      postet = true;
      return route.fallback();
    }
    if (postet && feil) return route.abort("connectionrefused");
    return route.fallback();
  });

  const navn = unikt("liste-feiler");
  await lastOpp(page, navn, godkjentCsv());

  await forventRoed(page, INGEN_KONTAKT);
  await expect(velger(page)).toHaveText(foer);

  // «Lukk» henter lista på nytt, så det lagrede datasettet kommer med i velgeren.
  feil = false;
  await lukkOgForvent(page, godkjent);
  await expect(velger(page)).toHaveText(foer);
  await velger(page).click();
  await expect(page.getByRole("option", { name: new RegExp(`^${somRegex(navn)} · `) })).toHaveCount(1);
  await page.keyboard.press("Escape");
  await expect(velger(page)).toHaveText(foer);
});

test("201 der det nye datasettet ikke kan hentes gir *Ingen kontakt*, og forrige valg står", async ({ page }) => {
  await aapneSide(page);
  const foer = (await velger(page).textContent()) ?? "";
  const godkjent = (await rapportOverskrift(page).textContent()) ?? "";
  // Detaljen for valgt datasett ligger alt i hurtigbufferen.
  await page.route(DETALJ, (route) => route.fulfill({ status: 502, body: "" }));

  await lastOpp(page, unikt("detalj-feiler"), godkjentCsv());

  await forventRoed(page, INGEN_KONTAKT);
  await expect(velger(page)).toHaveText(foer);
  await lukkOgForvent(page, godkjent);
  await expect(velger(page)).toHaveText(foer);
});

// --- Overlappende bytter og opplasting -----------------------------------------

/** Laster opp en godkjent fil og venter til det nye datasettet er valgt. */
async function nyttDatasett(page: Page, navn: string) {
  await lastOpp(page, navn, godkjentCsv());
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
}

/**
 * Holder den første detaljhentingen etter kallet til `slipp(svar)`. Andre
 * hentinger går til backend. Svarer `svar` med feil, gjelder det også nye
 * forsøk mot samme sti.
 */
async function holdFoersteDetalj(page: Page) {
  let holdt: string | null = null;
  let slipp!: (svar: "ok" | "404") => void;
  const sluppet = new Promise<"ok" | "404">((r) => (slipp = r));
  await page.route(DETALJ, async (route) => {
    const url = route.request().url();
    if (holdt === null) holdt = url;
    if (url !== holdt) return route.fallback();
    if ((await sluppet) === "ok") return route.fallback();
    return route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Not Found" }),
    });
  });
  return slipp;
}

test("et eldre bytte som feiler etter et nyere bytte, ignoreres", async ({ page }) => {
  await aapneSide(page);
  const b = unikt("bytte-b");
  await nyttDatasett(page, b);
  await nyttDatasett(page, unikt("bytte-c"));
  // Ny side: bare det nyeste datasettet ligger i hurtigbufferen.
  await page.reload();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  const slipp = await holdFoersteDetalj(page);

  // A (seed-datasettet) holdes, B svarer normalt.
  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();
  await expect(page.locator('[data-rapport="laster"]')).toBeVisible();
  await velger(page).click();
  await page.getByRole("option", { name: new RegExp(`^${somRegex(b)} · `) }).click();
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );

  const svarA = page.waitForResponse((r) => DETALJ.test(r.url()) && r.status() === 404);
  slipp("404");
  await svarA;
  await page.waitForTimeout(500);
  await expect(rapportOmraade(page)).not.toContainText(INGEN_KONTAKT);
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(b)} · `));
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
});

test("en opplasting avbryter et bytte som pågår", async ({ page }) => {
  await aapneSide(page);
  await nyttDatasett(page, unikt("foer-bytte"));
  await page.reload();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  const slipp = await holdFoersteDetalj(page);

  await velger(page).click();
  await page.getByRole("option", { name: /^syntetisk\.csv · / }).click();
  await expect(page.locator('[data-rapport="laster"]')).toBeVisible();

  const ny = unikt("under-bytte");
  await nyttDatasett(page, ny);
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );

  // Bare den holdte hentingen av A gjenstår.
  const svarA = page.waitForResponse((r) => DETALJ.test(r.url()) && r.status() === 200);
  slipp("ok");
  await svarA;
  await page.waitForTimeout(500);
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(ny)} · `));
  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );
});

// --- Fjerning og fokus -----------------------------------------------------------

test("ny opplasting fjerner *Kjøring feilet*", async ({ page }) => {
  await aapneSide(page);
  let foersteGang = true;
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() !== "POST" || !foersteGang) return route.fallback();
    foersteGang = false;
    return route.fulfill({
      status: 500,
      contentType: "application/json",
      body: JSON.stringify(feiletRapport("kjoring", "Beregningen ga et ugyldig resultat.")),
    });
  });

  await lastOpp(page, unikt("feilet"), godkjentCsv());
  await forventRoed(page, KJORING_FEILET);

  const navn = unikt("etter-feil");
  await lastOpp(page, navn, "produkt_id;maaned;antall\nP-1;2025-01;x\n");
  await expect(rapportOverskrift(page)).toHaveText(`${AVVIST} · 1 feil`);
  await expect(rapportOmraade(page)).not.toContainText(KJORING_FEILET);
});

test("ventende fokus blir ikke hengende: detalj holdt, 409, «Lukk», detaljen slippes", async ({ page }) => {
  let slipp!: () => void;
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route(DETALJ, async (route) => {
    await sluppet;
    await route.fallback();
  });
  await page.route("**/api/datasets", async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    return route.fulfill({
      status: 409,
      contentType: "application/json",
      body: JSON.stringify(
        feiletRapport(
          "opptatt",
          "En opplasting pågår fortsatt. Vent til den er ferdig, og prøv igjen.",
        ),
      ),
    });
  });

  await page.goto("/");
  await expect(page.locator('[data-rapport="laster"]')).toBeVisible();
  await lastOpp(page, unikt("hengende"), godkjentCsv());
  await forventRoed(page, KJORING_FEILET);

  await page.getByRole("button", { name: "Lukk" }).click();
  await expect(lastOppKnapp(page)).toBeFocused();
  slipp();
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  await expect(lastOppKnapp(page)).toBeFocused();
});

// --- Frakoblet nettleser (NFR-1) -------------------------------------------------

/**
 * Nettleseren melder at den er frakoblet, men forespørslene til den lokale
 * backenden går fortsatt. `context.setOffline` ville også stoppe dem. Her er
 * `navigator.onLine` `false`, og `offline` sendes straks noen lytter på den,
 * slik TanStack Query gjør.
 */
async function meldFrakoblet(page: Page) {
  await page.addInitScript(() => {
    Object.defineProperty(Navigator.prototype, "onLine", { get: () => false });
    const leggTil = window.addEventListener.bind(window);
    window.addEventListener = ((
      type: string,
      lytter: EventListenerOrEventListenerObject,
      valg?: boolean | AddEventListenerOptions,
    ) => {
      leggTil(type, lytter, valg);
      if (type === "offline") window.dispatchEvent(new Event("offline"));
    }) as typeof window.addEventListener;
  });
}

test("dashbordet laster når nettleseren melder at den er frakoblet", async ({ page }) => {
  await meldFrakoblet(page);

  await page.goto("/");
  await expect(page.locator('[data-rapport="godkjent"]')).toBeVisible();
  expect(await page.evaluate(() => navigator.onLine)).toBe(false);
});

test("opplastingen gir godkjent rapport når nettleseren melder at den er frakoblet", async ({ page }) => {
  await meldFrakoblet(page);
  await aapneSide(page);
  expect(await page.evaluate(() => navigator.onLine)).toBe(false);

  const navn = unikt("frakoblet");
  await lastOpp(page, navn, godkjentCsv());

  await expect(rapportOverskrift(page)).toHaveText(
    "✓ 2 produkter godkjent · 2 flagget (kort historikk)",
  );
  await expect(rapportOverskrift(page)).toBeFocused();
  await expect(velger(page)).toHaveText(new RegExp(`^${somRegex(navn)} · `));
  await expect(page.locator("[data-app-rot]")).not.toHaveAttribute("inert");
});
