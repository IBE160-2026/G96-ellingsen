import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

import { MAKS_FILSTOERRELSE } from "../lib/opplasting";
import { FIL_FOR_STOR } from "../lib/tekster";

// Frontend har kopier av to verdier fra backend. Kildene leses som tekst, så en
// endring i backend uten tilsvarende endring her gjør testen rød.
const backend = resolve(import.meta.dirname, "..", "..", "backend", "src", "prognos");

describe("kopier av backendverdier", () => {
  it("MAKS_FILSTOERRELSE er lik konstanter.py", () => {
    const kilde = readFileSync(resolve(backend, "konstanter.py"), "utf8");
    const treff = kilde.match(/^MAKS_FILSTOERRELSE: int = (\d+) \* (\d+) \* (\d+)$/m);
    expect(treff).not.toBeNull();
    const [, a, b, c] = treff!.map(Number);
    expect(MAKS_FILSTOERRELSE).toBe(a * b * c);
  });

  it("FIL_FOR_STOR er lik FIL_FOR_STOR_MELDING i innlasting.py", () => {
    const kilde = readFileSync(resolve(backend, "db", "innlasting.py"), "utf8");
    const treff = kilde.match(/^FIL_FOR_STOR_MELDING = \(\s*"([^"]*)"\s*\)/m);
    expect(treff).not.toBeNull();
    expect(FIL_FOR_STOR).toBe(treff![1]);
  });
});
