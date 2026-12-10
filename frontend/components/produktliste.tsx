"use client";

// Produktlisten (UX-DR12–UX-DR14): produktene i rekkefølgen fra API-et (sortert
// på `rang` i backend, aldri på nytt her), søk som bare filtrerer, og en ARIA-
// `listbox` med roving tabindex og *selection follows focus*. Valgt produkt eies
// av dashbordet. Mens et datasett byttes, vises `Skeleton` med `aria-busy`.
import { ArrowDown, Clock } from "lucide-react";
import {
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
  type ReactNode,
} from "react";

import { Panel, PanelHode } from "@/components/panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import type { ProduktElement } from "@/lib/api/skjema";
import { UDEFINERT_TEGN, formaterWape } from "@/lib/format";
import {
  FLAGG_ETS_TAPER,
  FLAGG_KORT_HISTORIKK,
  INGEN_BACKTEST,
  PANEL_PRODUKTER,
  PRODUKTER_LISTE,
  PRODUKT_KOLONNE,
  SOEK_ETIKETT,
  TOEM_SOEK,
  UDEFINERT,
  WAPE,
  ingenTreff,
  produktNavn,
  viserAv,
} from "@/lib/tekster";

/** Telleren oppdateres 500 ms etter siste tastetrykk (EXPERIENCE.md). */
const TELLER_FORSINKELSE_MS = 500;

/** Søket filtrerer og beholder rekkefølgen fra API-et (FR-26, AD-7). */
function treffer(produkt: ProduktElement, sok: string): boolean {
  return produkt.produkt_id.toLowerCase().includes(sok.toLowerCase());
}

function flaggene(produkt: ProduktElement): string[] {
  const flagg: string[] = [];
  if (produkt.flagg_kort_historikk) flagg.push(FLAGG_KORT_HISTORIKK);
  if (produkt.flagg_ets_taper) flagg.push(FLAGG_ETS_TAPER);
  return flagg;
}

/** Teksten bak «–»: «ingen backtest» når produktet ikke har backtest. */
function udefinertTekst(produkt: ProduktElement): string {
  return produkt.backtest_nivaa === "ingen" ? INGEN_BACKTEST : UDEFINERT;
}

function Flagg({ ikon, tekst }: { ikon: ReactNode; tekst: string }) {
  return (
    <span
      data-flagg=""
      className="inline-flex min-h-5 items-center gap-1 rounded-sm border border-border bg-surface-subtle px-1.5 text-label text-foreground"
    >
      {ikon}
      {tekst}
    </span>
  );
}

export function Produktliste({
  produkter,
  laster,
  valgt,
  onVelg,
}: {
  /** Sortert av backend. Sorteres ikke på nytt. `null` når ingenting er hentet. */
  produkter: ProduktElement[] | null;
  /** *Datasett byttes*: lista hentes. */
  laster: boolean;
  valgt: string | null;
  /**
   * Klikk og Enter gir `naboer = null`. Piltaster, Home og End gir naboene i
   * det filtrerte utvalget, og dashbordet henter da med forsinkelse.
   */
  onVelg: (produkt_id: string, naboer: string[] | null) => void;
}) {
  const [sok, setSok] = useState("");
  const [tellerSok, setTellerSok] = useState("");
  const tellerTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const rader = useRef(new Map<string, HTMLDivElement>());
  const soekefelt = useRef<HTMLInputElement>(null);

  useEffect(() => () => {
    if (tellerTimer.current !== null) clearTimeout(tellerTimer.current);
  }, []);

  const alle = produkter ?? [];
  const treff = alle.filter((p) => treffer(p, sok));
  const tellerTreff = alle.filter((p) => treffer(p, tellerSok)).length;
  const valgtSynlig = valgt !== null && treff.some((p) => p.produkt_id === valgt);
  // Roving tabindex: valgt rad hvis den er i filteret, ellers første treff.
  const tabstopp = valgtSynlig ? valgt : (treff[0]?.produkt_id ?? null);

  // Valgt rad scrolles inn, også ved autovalg (EXPERIENCE.md).
  useEffect(() => {
    if (valgt === null || laster) return;
    rader.current.get(valgt)?.scrollIntoView({ block: "nearest" });
  }, [valgt, laster, produkter, sok]);

  function endreSok(nytt: string) {
    setSok(nytt);
    if (tellerTimer.current !== null) clearTimeout(tellerTimer.current);
    tellerTimer.current = setTimeout(() => {
      tellerTimer.current = null;
      setTellerSok(nytt);
    }, TELLER_FORSINKELSE_MS);
  }

  function soekTast(hendelse: KeyboardEvent<HTMLInputElement>) {
    if (hendelse.key === "Escape") {
      hendelse.preventDefault();
      endreSok("");
    }
  }

  function toemSok() {
    endreSok("");
    soekefelt.current?.focus();
  }

  function listeTast(hendelse: KeyboardEvent<HTMLDivElement>) {
    if (treff.length === 0) return;
    const naa = (hendelse.target as HTMLElement).dataset.produktId;
    const indeks = treff.findIndex((p) => p.produkt_id === naa);
    let ny: number;
    switch (hendelse.key) {
      case "ArrowDown":
        ny = Math.min(indeks + 1, treff.length - 1);
        break;
      case "ArrowUp":
        ny = Math.max(indeks - 1, 0);
        break;
      case "Home":
        ny = 0;
        break;
      case "End":
        ny = treff.length - 1;
        break;
      case "Enter":
      case " ":
        hendelse.preventDefault();
        if (naa !== undefined) onVelg(naa, null);
        return;
      default:
        return;
    }
    hendelse.preventDefault();
    if (indeks === -1) ny = 0;
    // Første eller siste rad: ingenting å flytte til, og ingen ny henting.
    if (ny === indeks) return;
    const produkt_id = treff[ny].produkt_id;
    rader.current.get(produkt_id)?.focus();
    const naboer = [treff[ny - 1], treff[ny + 1]]
      .filter((p): p is ProduktElement => p !== undefined)
      .map((p) => p.produkt_id);
    onVelg(produkt_id, naboer);
  }

  function innhold() {
    if (laster) {
      return (
        <div aria-busy="true" data-produktliste="laster" className="flex flex-col gap-2 px-4 py-2">
          <Skeleton className="h-9 w-full" />
          <Skeleton className="h-9 w-full" />
          <Skeleton className="h-9 w-full" />
        </div>
      );
    }
    if (produkter === null) return null;
    if (treff.length === 0) {
      return (
        <div className="px-4 py-2 text-table">
          <p>{ingenTreff(sok)}</p>
          <Button variant="link" className="min-h-8 px-0 text-table" onClick={toemSok}>
            {TOEM_SOEK}
          </Button>
        </div>
      );
    }
    return (
      <>
        {/* Kolonneoverskriftene fra mockupen (`.plist-head`). Radene har egne navn. */}
        <div
          aria-hidden="true"
          data-kolonner=""
          className="flex justify-between border-b border-border bg-surface-subtle px-4 py-1.5 text-caption font-medium text-muted-foreground"
        >
          <span>{PRODUKT_KOLONNE}</span>
          <span>{WAPE}</span>
        </div>
        <div
          role="listbox"
          aria-label={PRODUKTER_LISTE}
          data-produktliste="klar"
          onKeyDown={listeTast}
          className="min-h-0 flex-1 overflow-y-auto"
        >
          {treff.map((produkt) => {
            const erValgt = produkt.produkt_id === valgt;
            const flagg = flaggene(produkt);
            const wape =
              produkt.liste_wape === null ? udefinertTekst(produkt) : formaterWape(produkt.liste_wape);
            return (
              <div
                key={produkt.produkt_id}
                ref={(el) => {
                  if (el) rader.current.set(produkt.produkt_id, el);
                  else rader.current.delete(produkt.produkt_id);
                }}
                role="option"
                aria-selected={erValgt}
                aria-label={produktNavn(produkt.produkt_id, wape, flagg)}
                data-produkt-id={produkt.produkt_id}
                tabIndex={produkt.produkt_id === tabstopp ? 0 : -1}
                onClick={() => onVelg(produkt.produkt_id, null)}
                className={
                  "flex min-h-9 cursor-pointer flex-col gap-1 border-b border-l-[3px] border-b-gridline py-[7px] pr-4 pl-[13px] " +
                  (erValgt
                    ? "border-l-primary bg-primary-subtle"
                    : "border-l-transparent hover:bg-surface-subtle")
                }
              >
                <div className="flex items-baseline justify-between gap-2 text-table">
                  <span className={"min-w-0 break-all" + (erValgt ? " font-semibold" : "")}>
                    {produkt.produkt_id}
                  </span>
                  <span data-wape="" className="shrink-0 text-right tabular-nums">
                    {produkt.liste_wape === null ? (
                      <>
                        <span aria-hidden="true">{UDEFINERT_TEGN}</span>
                        <span className="sr-only">{udefinertTekst(produkt)}</span>
                      </>
                    ) : (
                      formaterWape(produkt.liste_wape)
                    )}
                  </span>
                </div>
                {flagg.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {produkt.flagg_kort_historikk && (
                      <Flagg
                        ikon={<Clock aria-hidden="true" className="size-3" />}
                        tekst={FLAGG_KORT_HISTORIKK}
                      />
                    )}
                    {produkt.flagg_ets_taper && (
                      <Flagg
                        ikon={<ArrowDown aria-hidden="true" className="size-3" />}
                        tekst={FLAGG_ETS_TAPER}
                      />
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </>
    );
  }

  return (
    // Målet for hopplenken (UX-DR23). Under 1024 px er listen ikke sticky og
    // høyst max(50vh, 240px). Fra 1024 px er den sticky og aldri høyere enn
    // vinduet over WAPE-linjen eller sin egen rad i rutenettet
    // (beslutningsloggen 2026-12-09).
    <Panel
      som="nav"
      id="produktliste"
      tabIndex={-1}
      aria-label={PANEL_PRODUKTER}
      className="flex max-h-[max(50vh,240px)] flex-col lg:sticky lg:top-0 lg:max-h-[min(100%,calc(100vh_-_var(--wape-hoeyde,0px)))]"
    >
      <PanelHode>
        <h2 className="text-panel-heading">{PANEL_PRODUKTER}</h2>
      </PanelHode>
      <div className="flex flex-col gap-1 border-b border-gridline px-4 pt-3 pb-2">
        <label htmlFor="produktsoek" className="text-label">
          {SOEK_ETIKETT}
        </label>
        <Input
          id="produktsoek"
          ref={soekefelt}
          type="text"
          autoComplete="off"
          value={sok}
          onChange={(h: ChangeEvent<HTMLInputElement>) => endreSok(h.target.value)}
          onKeyDown={soekTast}
          className="bg-background"
        />
        <p aria-live="polite" data-teller="" className="text-caption text-muted-foreground">
          {produkter === null || laster ? "" : viserAv(tellerTreff, alle.length)}
        </p>
      </div>
      {innhold()}
    </Panel>
  );
}
