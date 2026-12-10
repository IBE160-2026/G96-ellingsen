import { describe, expect, it } from "vitest";

import * as tekster from "../lib/tekster";

const HARDT = " ";

describe("tekster.ts", () => {
  it("n = 1 gir entall, k = 0 utelater flagget-delen", () => {
    expect(tekster.oppsummering(1, 0)).toBe("✓ 1 produkt godkjent");
  });

  it("flertall og flagget-delen", () => {
    expect(tekster.oppsummering(200, 3)).toBe(
      "✓ 200 produkter godkjent · 3 flagget (kort historikk)",
    );
    expect(tekster.oppsummering(1, 1)).toBe(
      "✓ 1 produkt godkjent · 1 flagget (kort historikk)",
    );
  });

  it("fordeling", () => {
    expect(tekster.fordeling(1, 2, 197)).toBe(
      "Fordeling: ingen 1 · sesongnaiv 2 · ets 197",
    );
  });

  it("WAPE-oversikten etter malen og ved m = 0", () => {
    expect(tekster.wapeOversikt(`21,3${HARDT}%`, `18,1${HARDT}%`, 162, 180)).toBe(
      `Total WAPE: Sesongnaiv baseline 21,3${HARDT}% · ETS 18,1${HARDT}% · ETS slår baseline for 162 av 180 produkter`,
    );
    expect(tekster.wapeOversikt("–", "–", 0, 0)).toBe(
      "Total WAPE: ingen produkter har backtest for begge modellene",
    );
  });

  it("dommerlinjen har fire varianter", () => {
    expect(tekster.dommerTekst("ets_slaar")).toBe("ETS slår baseline");
    expect(tekster.dommerTekst("ets_taper")).toBe("ETS taper mot baseline");
    expect(tekster.dommerTekst("lik")).toBe("ETS og baseline har lik WAPE");
    expect(tekster.dommerTekst("kan_ikke_sammenlignes")).toBe(
      "Kan ikke sammenlignes (WAPE er udefinert når faktisk salg er 0)",
    );
  });

  it("øvrige maler", () => {
    expect(tekster.prognoseOverskrift("P-109")).toBe("Prognose – P-109");
    expect(tekster.antallFeil(3)).toBe("3 feil");
    expect(tekster.kunneIkkeHente("P-109")).toBe("Kunne ikke hente data for P-109");
    expect(tekster.ingenTreff("xyz")).toBe("Ingen produkter matcher «xyz».");
    expect(tekster.viserAv(4, 200)).toBe("Viser 4 av 200");
    expect(tekster.visAdvarsler(2)).toBe("Vis advarsler (2)");
    expect(tekster.grafAriaLabel("P-109", "jan. 2024", "nov. 2026", 960, 820, 1110)).toBe(
      `Prognose for P-109: historikk fra jan. 2024 til nov. 2026, Forventet 960 over 6 måneder, spenn 820–1${HARDT}110.`,
    );
  });

  it("grafens aria-label ved nivå ingen og tabelloverskriften (beslutningsloggen 2026-12-09)", () => {
    expect(tekster.grafAriaLabelIngen("P-121", "mars 2026", "okt. 2026")).toBe(
      "Historikk for P-121 fra mars 2026 til okt. 2026. Ingen prognose: under 12 måneders historikk.",
    );
    expect(tekster.historikkTabellTekst("P-121")).toBe("Historikk for P-121 per måned");
  });

  it("tabelloverskriftene for scenario, backtest og detaljer (beslutningsloggen 2026-12-09)", () => {
    expect(tekster.scenarioTabellTekst("P-101")).toBe("Scenarioer for P-101 per måned, med sum");
    expect(tekster.backtestTabellTekst("P-101", true)).toBe(
      "Backtest for P-101, siste 6 måneder: sesongnaiv baseline og ETS",
    );
    expect(tekster.backtestTabellTekst("P-123", false)).toBe(
      "Backtest for P-123, siste 6 måneder: sesongnaiv baseline",
    );
    expect(tekster.detaljTabellTekst("P-109")).toBe(
      "Detaljer per opprinnelse – P-109. Avvik = |faktisk − P50|. WAPE = Σ avvik / Σ faktisk.",
    );
  });

  it("tilgjengelig navn på en rad i produktlisten", () => {
    expect(tekster.produktNavn("P-109", `24,0${HARDT}%`, ["ETS taper"])).toBe(
      `P-109, WAPE 24,0${HARDT}%, flagg: ETS taper`,
    );
    expect(tekster.produktNavn("P-121", "udefinert", ["kort historikk", "ETS taper"])).toBe(
      "P-121, WAPE udefinert, flagg: kort historikk, ETS taper",
    );
    expect(tekster.produktNavn("P-101", "ingen backtest", [])).toBe("P-101, WAPE ingen backtest");
  });

  it("de ekstra tekstene", () => {
    expect(tekster.DASHBORD_OVERSKRIFT).toBe("PROGNOS – dashbord");
    expect(tekster.UDEFINERT).toBe("udefinert");
    expect(tekster.INGEN_BACKTEST).toBe("ingen backtest");
  });

  // Uavhengig kopi, skrevet ordrett fra EXPERIENCE.md L73–137.
  it.each([
    ["SCENARIO_MERKNAD", "Totalene er summer av månedlige verdier. Det reelle spennet mellom Pessimistisk og Optimistisk er smalere enn det som vises."],
    ["INGEN_PROGNOSE", "Ingen prognose: under 12 måneders historikk"],
    ["ETS_IKKE_BACKTESTET", "ETS er ikke backtestet (under 30 måneders historikk)"],
    ["INGEN_BACKTEST_TABELL", "Ingen backtest (under 18 måneders historikk)"],
    ["KJORING_PAAGAAR", "Kjører validering og prognose – dette kan ta opptil ett minutt"],
    ["PANEL_PRODUKTER", "Produkter"],
    ["PANEL_SCENARIOER", "Scenarioer"],
    ["PANEL_BACKTEST", "Backtest (siste 6 måneder)"],
    ["AVVIST_OVERSKRIFT", "Filen ble avvist. Ingenting er lagret."],
    ["KJORING_FEILET_OVERSKRIFT", "Prognosen kunne ikke kjøres. Ingenting er lagret."],
    ["TIDSAVBRUDD", "Kjøringen tok mer enn to minutter og ble stoppet."],
    ["INGEN_KONTAKT", "Får ikke kontakt med PROGNOS-tjenesten. Sjekk at den kjører, og last siden på nytt."],
    ["PROEV_IGJEN", "Prøv igjen"],
    ["TOEM_SOEK", "Tøm søk"],
    ["SKJUL_ADVARSLER", "Skjul advarsler"],
    ["VIS_HISTORIKK", "Vis historikk som tabell"],
    ["SKJUL_HISTORIKK", "Skjul historikktabell"],
    ["VIS_DETALJER", "Vis detaljer per opprinnelse (6)"],
    ["SKJUL_DETALJER", "Skjul detaljer per opprinnelse"],
    ["LUKK", "Lukk"],
    ["HOPP_TIL_PRODUKTLISTEN", "Hopp til produktlisten"],
    ["KOLONNEKRAV", "CSV med kolonnene produkt_id, maaned, antall"],
    ["DATASETT_ETIKETT", "Datasett"],
    ["LAST_OPP_CSV", "Last opp CSV"],
    ["FEIL_I_FILA", "Feil i filen"],
    ["SOEK_ETIKETT", "Søk produkt-ID"],
    ["PRODUKTER_LISTE", "Produkter, svakeste først"],
    ["FLAGG_KORT_HISTORIKK", "kort historikk"],
    ["FLAGG_ETS_TAPER", "ETS taper"],
    ["FIL_FOR_STOR", "Filen er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen."],
    // Story 6.5, ordrett fra EXPERIENCE.md («Graf», «Historikktabell») og DESIGN.md.
    ["FORKLARING_HISTORIKK", "Historikk"],
    ["FORKLARING_FORVENTET", "Forventet (P50)"],
    ["FORKLARING_SPENN", "Spenn Pessimistisk–Optimistisk (P10–P90)"],
    ["FAKTISK", "Faktisk"],
    ["PESSIMISTISK", "Pessimistisk"],
    ["FORVENTET", "Forventet"],
    ["OPTIMISTISK", "Optimistisk"],
    ["MAANED", "Måned"],
    ["PROGNOSE_MARKOER", "Prognose"],
    ["PIL", "→"],
    ["FYLT_INN", "(fylt inn)"],
    // Story 6.6, ordrett fra EXPERIENCE.md («Scenariotabell», «Backtest-tabell»,
    // «Detaljer per opprinnelse») og DESIGN.md.
    ["P10", "P10"],
    ["P50", "P50"],
    ["P90", "P90"],
    ["SUM", "Sum"],
    ["SESONGNAIV_BASELINE", "Sesongnaiv baseline"],
    ["ETS", "ETS"],
    ["WAPE", "WAPE"],
    ["INTERVALLDEKNING", "Intervalldekning"],
    ["MAAL", "Mål"],
    ["BASELINE_P50", "Baseline P50"],
    ["BASELINE_AVVIK", "Baseline avvik"],
    ["BASELINE_I_SPENN", "Baseline i spenn"],
    ["ETS_P50", "ETS P50"],
    ["ETS_AVVIK", "ETS avvik"],
    ["ETS_I_SPENN", "ETS i spenn"],
    ["JA", "ja"],
    ["NEI", "nei"],
  ])("%s er ordrett", (navn, tekst) => {
    expect((tekster as Record<string, unknown>)[navn]).toBe(tekst);
  });

  it("prognoseundertekstene er ordrett", () => {
    expect(tekster.PROGNOSE_UNDERTEKST).toEqual({
      ets: "ETS · 6 måneder fram",
      sesongnaiv: "Sesongnaiv baseline · 6 måneder fram",
      ingen: null,
    });
  });

  function alleTekster(): string[] {
    return Object.values(tekster).flatMap((verdi): string[] => {
      if (typeof verdi === "string") return [verdi];
      if (typeof verdi === "function") {
        if (verdi === tekster.dommerTekst) return [];
        const args = Array.from({ length: verdi.length }, () => 1);
        return [String((verdi as (...a: unknown[]) => unknown)(...args))];
      }
      if (verdi && typeof verdi === "object") {
        return Object.values(verdi).filter((v): v is string => typeof v === "string");
      }
      return [];
    });
  }

  it("ingen tekst inneholder utropstegn", () => {
    const alle = [
      ...alleTekster(),
      ...(["ets_slaar", "ets_taper", "lik", "kan_ikke_sammenlignes"] as const).map(
        tekster.dommerTekst,
      ),
      tekster.wapeOversikt("–", "–", 0, 0),
      tekster.oppsummering(1, 0),
      tekster.oppsummering(2, 0),
    ];
    expect(alle.length).toBeGreaterThan(30);
    expect(alle.filter((t) => t.includes("!"))).toEqual([]);
  });
});
