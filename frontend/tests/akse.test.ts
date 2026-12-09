import { describe, expect, it } from "vitest";

import { rundeAkseverdier } from "../lib/akse";

// Forventningene er skrevet ut som konstanter (R2), ikke regnet med koden.
describe("akse.ts", () => {
  it.each([
    [110, [0, 50, 100, 150]],
    [160, [0, 50, 100, 150, 200]],
    [200, [0, 50, 100, 150, 200]],
    [201, [0, 100, 200, 300]],
    [37, [0, 10, 20, 30, 40]],
    [1234, [0, 500, 1000, 1500]],
    [3, [0, 1, 2, 3]],
    [0, [0, 1]],
  ])("maks %s gir runde verdier", (maks, verdier) => {
    expect(rundeAkseverdier(maks)).toEqual(verdier);
  });
});
