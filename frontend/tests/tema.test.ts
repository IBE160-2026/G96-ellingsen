import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, it } from "vitest";

const rot = resolve(import.meta.dirname, "..");
const css = readFileSync(join(rot, "app", "globals.css"), "utf8");
// Alle shadcn-komponentene, så også select og input (6.2, 6.4) sjekkes.
const uiMappe = join(rot, "components", "ui");
const komponenter = readdirSync(uiMappe)
  .filter((navn) => navn.endsWith(".tsx"))
  .map((navn) => ({ navn, kilde: readFileSync(join(uiMappe, navn), "utf8") }));

function komponenterMed(forbudt: string): string[] {
  return komponenter.filter(({ kilde }) => kilde.includes(forbudt)).map(({ navn }) => navn);
}

// Uavhengig kopi av fargene i DESIGN.md (frontmatter `colors`), ikke lest fra koden.
const FARGER: Record<string, string> = {
  background: "#FFFFFF",
  foreground: "#1F2328",
  "surface-subtle": "#F6F7F8",
  "muted-foreground": "#5B626B",
  border: "#D9DCE0",
  input: "#767C85",
  gridline: "#ECEEF0",
  primary: "#1F5FAD",
  "primary-foreground": "#FFFFFF",
  "primary-subtle": "#E8F0FA",
  ring: "#1F5FAD",
  destructive: "#B42318",
  "destructive-subtle": "#FDECEA",
  "chart-history": "#3D4450",
  "chart-forecast": "#1F5FAD",
  "chart-band": "#C9DAF0",
  "chart-band-edge": "#4A74B5",
  "chart-horizon": "#6B7480",
};

function rootblokk(): string {
  const treff = css.match(/:root\s*\{([^}]*)\}/);
  expect(treff).not.toBeNull();
  return treff![1];
}

describe("designtokens i globals.css", () => {
  it("har 18 farger i listen", () => {
    expect(Object.keys(FARGER)).toHaveLength(18);
  });

  it.each(Object.entries(FARGER))("--%s er %s", (navn, hex) => {
    const treff = rootblokk().match(new RegExp(`--${navn}:\\s*([^;]+);`));
    expect(treff?.[1].trim().toUpperCase()).toBe(hex);
  });

  it.each(Object.keys(FARGER))("--color-%s er koblet i @theme", (navn) => {
    expect(css).toContain(`--color-${navn}: var(--${navn});`);
  });

  it("bare lys modus", () => {
    expect(css).not.toContain(".dark");
    expect(css).not.toContain("@custom-variant dark");
    expect(komponenter.length).toBeGreaterThan(0);
    expect(komponenterMed("dark:")).toEqual([]);
  });

  it("ingen skygger og skarp radius", () => {
    expect(css).toContain("--shadow-*: initial;");
    expect(css).toMatch(/--radius-sm:\s*2px;/);
    expect(css).toMatch(/--radius-md:\s*4px;/);
    expect(css).toMatch(/--radius-lg:\s*4px;/);
    expect(css).toMatch(/--radius-xl:\s*4px;/);
    expect(komponenterMed("shadow-")).toEqual([]);
  });

  it("fokusringen er global, 2 px heltrukken med 2 px offset", () => {
    expect(css).toMatch(/:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--ring\);[^}]*outline-offset:\s*2px;/);
    expect(css).not.toContain("ring-ring/50");
    expect(css).not.toContain("outline-ring/50");
    expect(komponenterMed("ring-ring/50")).toEqual([]);
    expect(komponenterMed("ring-3")).toEqual([]);
    expect(komponenterMed("outline-none")).toEqual([]);
  });

  it.each([
    ["title", "16px", "1.4", "600"],
    ["panel-heading", "14px", "1.4", "600"],
    ["body", "14px", "1.5", "400"],
    ["table", "13px", "1.4", "400"],
    ["label", "12px", "1.4", "500"],
    ["caption", "12px", "1.4", "400"],
  ])("typografirollen %s", (rolle, storrelse, linje, vekt) => {
    expect(css).toContain(`--text-${rolle}: ${storrelse};`);
    expect(css).toContain(`--text-${rolle}--line-height: ${linje};`);
    expect(css).toContain(`--text-${rolle}--font-weight: ${vekt};`);
  });

  it("tall settes med tabular-nums på body", () => {
    expect(css).toMatch(/body\s*\{[^}]*font-variant-numeric:\s*tabular-nums;/);
  });
});
