import { describe, expect, it } from "vitest";

import {
  formaterAntall,
  formaterDekning,
  formaterMaaned,
  formaterTidspunkt,
  formaterWape,
} from "../lib/format";

// Forventningene er skrevet ut som konstanter (R2), ikke regnet med Intl.
const HARDT = " ";

describe("format.ts", () => {
  it.each([
    [1110, `1${HARDT}110`],
    [0, "0"],
    [1234567, `1${HARDT}234${HARDT}567`],
  ])("antall %s", (inn, ut) => {
    expect(formaterAntall(inn)).toBe(ut);
  });

  it.each([
    [0.074, `7,4${HARDT}%`],
    [0.24, `24,0${HARDT}%`],
    [null, "–"],
  ])("WAPE %s", (inn, ut) => {
    expect(formaterWape(inn)).toBe(ut);
  });

  it("WAPE null blir aldri 0", () => {
    expect(formaterWape(null)).not.toContain("0");
  });

  it.each([
    [0.8333, `83${HARDT}%`],
    [1, `100${HARDT}%`],
    [null, "–"],
  ])("dekning %s", (inn, ut) => {
    expect(formaterDekning(inn)).toBe(ut);
  });

  it.each([
    ["2026-11", "nov. 2026"],
    ["2026-05", "mai 2026"],
    ["2026-01", "jan. 2026"],
  ])("måned %s", (inn, ut) => {
    expect(formaterMaaned(inn)).toBe(ut);
  });

  it.each([
    ["2026-11-13T08:42:00.123456Z", "13.11.2026 kl. 09.42"],
    ["2026-07-13T07:42:00Z", "13.07.2026 kl. 09.42"],
    ["2026-12-31T23:30:00.000000Z", "01.01.2027 kl. 00.30"],
  ])("tidspunkt %s", (inn, ut) => {
    expect(formaterTidspunkt(inn)).toBe(ut);
  });
});
