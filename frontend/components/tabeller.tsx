"use client";

// Scenariotabellen, backtest-tabellen og detaljene per opprinnelse (Story 6.6,
// UX-DR17, UX-DR18, UX-DR19, UX-DR26). Tabellene viser den samme
// produktdetaljen som grafen, og alle tall vises uendret fra API-et: sumradene
// er `scenariototal` og `metrikk`, WAPE og dekning er `metrikk.wape` og
// `metrikk.dekning`, og dommerlinjen er den lagrede `dommer`. Frontend summerer,
// sorterer og regner ingenting. Tilstanden velges bare ut fra `historikknivaa`,
// `prognose`, `backtest_nivaa` og `dommer`.
//
// Mens detaljen hentes, gjelder samme regel som for grafen (`useVistDetalj`):
// forrige produkt står i 150 ms, så `Skeleton` med `aria-busy="true"`. Feiler
// hentingen, står panelhodene «Scenarioer» og «Backtest» med tomt område under,
// og detaljområdet er tomt. Feilen og «Prøv igjen» står i grafen.
import { ChevronDown, ChevronUp } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";

import { Panel, PanelHode, PanelKropp, VannrettRulling } from "@/components/panel";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { ModellBacktest, ProduktDetaljSvar } from "@/lib/api/skjema";
import {
  UDEFINERT_TEGN,
  formaterAntall,
  formaterDekning,
  formaterMaaned,
  formaterWape,
} from "@/lib/format";
import {
  BASELINE_AVVIK,
  BASELINE_I_SPENN,
  BASELINE_P50,
  ETS,
  ETS_AVVIK,
  ETS_IKKE_BACKTESTET,
  ETS_I_SPENN,
  ETS_P50,
  FAKTISK,
  FORVENTET,
  INGEN_BACKTEST_TABELL,
  INGEN_PROGNOSE,
  INTERVALLDEKNING,
  JA,
  MAAL,
  MAANED,
  NEI,
  OPTIMISTISK,
  P10,
  P50,
  P90,
  PANEL_BACKTEST,
  PANEL_SCENARIOER,
  PESSIMISTISK,
  SCENARIO_MERKNAD,
  SESONGNAIV_BASELINE,
  SKJUL_DETALJER,
  SUM,
  UDEFINERT,
  VIS_DETALJER,
  WAPE,
  backtestTabellTekst,
  detaljTabellTekst,
  dommerTekst,
  scenarioTabellTekst,
} from "@/lib/tekster";
import { useVistDetalj, type DetaljInn } from "@/lib/vist-detalj";

/** Øktminnet for detaljtabellen. Gjelder på tvers av produkter. */
const DETALJER_NOEKKEL = "prognos.detaljer";

/** `id` på detaljområdet, for `aria-controls` på knappen i backtest-panelet. */
const DETALJER_ID = "detaljer-per-opprinnelse";
const MERKNAD_ID = "scenario-merknad";

// `data-table` (DESIGN.md): 13 px, hode i `surface-subtle`, `gridline` mellom
// rader, tall høyrejustert med `tabular-nums`, sumrad i vekt 600 med kantlinje over.
const TABELL = "w-full border-collapse text-table tabular-nums";
const HODE_RAD = "border-b border-border bg-surface-subtle";
const KOLONNE = "px-2 py-1 text-right align-bottom font-semibold";
const KOLONNE_VENSTRE = "px-2 py-1 text-left align-bottom font-semibold";
const RAD = "border-b border-gridline last:border-b-0";
const RADHODE = "px-2 py-1 text-left font-normal";
const TALL = "px-2 py-1 text-right";
const TEKST = "px-2 py-1 text-left";
const SUMRAD = "border-t border-border font-semibold";
const SUMHODE = "px-2 py-1 text-left font-semibold";
/** Skillelinje foran hver modell i detaljtabellen. */
const GRUPPE = "border-l border-border";

function lesDetaljer(): boolean {
  try {
    return window.sessionStorage.getItem(DETALJER_NOEKKEL) === "aapen";
  } catch {
    return false;
  }
}

function lagreDetaljer(aapen: boolean) {
  try {
    window.sessionStorage.setItem(DETALJER_NOEKKEL, aapen ? "aapen" : "lukket");
  } catch {
    // Øktminnet er et tillegg. Uten det gjelder valget bare til siden lastes på nytt.
  }
}

/**
 * Om detaljtabellen er åpen. Knappen står i backtest-panelet og tabellen i
 * detaljområdet, så tilstanden eies av dashbordet. Økten husker valget, også
 * ved bytte av produkt.
 */
export function useDetaljerAapen(): [boolean, (aapen: boolean) => void] {
  const [aapen, setAapen] = useState(false);
  // Øktminnet leses etter montering, så server og klient rendrer det samme.
  useEffect(() => {
    setAapen(lesDetaljer());
  }, []);
  function endre(ny: boolean) {
    setAapen(ny);
    lagreDetaljer(ny);
  }
  return [aapen, endre];
}

/** «–» med den skjulte teksten «udefinert» (EXPERIENCE.md). */
function Wape({ wape }: { wape: number | null }) {
  if (wape !== null) return <>{formaterWape(wape)}</>;
  return (
    <>
      <span aria-hidden="true">{UDEFINERT_TEGN}</span>
      <span className="sr-only">{UDEFINERT}</span>
    </>
  );
}

/** Panelet med `<h2>` i overskriftslinjen, `Skeleton` mens detaljen hentes. */
function Tabellpanel({
  id,
  overskrift,
  omraade,
  skjelett,
  children,
}: {
  id: string;
  overskrift: string;
  omraade: string;
  skjelett: boolean;
  children: ReactNode;
}) {
  return (
    <Panel
      aria-labelledby={id}
      aria-busy={skjelett ? "true" : undefined}
      data-tabell-panel={omraade}
      data-tilstand={skjelett ? "laster" : "klar"}
      className="flex flex-col"
    >
      <PanelHode>
        <h2 id={id} className="min-h-5 text-panel-heading">
          {overskrift}
        </h2>
      </PanelHode>
      <PanelKropp className="flex flex-col">
        {skjelett ? <Skeleton className="h-40 w-full" /> : children}
      </PanelKropp>
    </Panel>
  );
}

export function Scenariotabell(inn: DetaljInn) {
  // Ved feil står panelhodet med tomt område under. Feilen og «Prøv igjen»
  // står i grafen (beslutningsloggen 2026-12-09).
  const { vist, skjelett } = useVistDetalj(inn);
  if (inn.produkt_id === null && !inn.laster) return null;

  return (
    <Tabellpanel id="scenario-overskrift" overskrift={PANEL_SCENARIOER} omraade="scenario" skjelett={skjelett}>
      {vist !== null && <Scenarioinnhold detalj={vist} />}
    </Tabellpanel>
  );
}

function Scenarioinnhold({ detalj }: { detalj: ProduktDetaljSvar }) {
  const total = detalj.scenariototal;
  const merknad = (
    <p id={MERKNAD_ID} data-scenario-merknad="" className="mt-2 text-caption text-muted-foreground">
      {SCENARIO_MERKNAD}
    </p>
  );
  // Nivå *ingen*: teksten i stedet for radene, og merknaden står fortsatt.
  if (detalj.historikknivaa === "ingen" || detalj.prognose.length === 0 || total === null) {
    return (
      <>
        <p data-scenario-ingen="" className="text-table">
          {INGEN_PROGNOSE}
        </p>
        {merknad}
      </>
    );
  }
  return (
    <>
      <VannrettRulling navn={scenarioTabellTekst(detalj.produkt_id)}>
        <table data-scenariotabell="" aria-describedby={MERKNAD_ID} className={TABELL}>
          <caption className="sr-only">{scenarioTabellTekst(detalj.produkt_id)}</caption>
          <thead>
            <tr className={HODE_RAD}>
              <th scope="col" className={KOLONNE_VENSTRE}>
                {MAANED}
              </th>
              {(
                [
                  [PESSIMISTISK, P10],
                  [FORVENTET, P50],
                  [OPTIMISTISK, P90],
                ] as const
              ).map(([navn, p]) => (
                <th key={navn} scope="col" className={KOLONNE}>
                  {navn}
                  <span className="block text-caption font-normal text-muted-foreground">{p}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {detalj.prognose.map((punkt) => (
              <tr key={punkt.maaned} className={RAD}>
                <th scope="row" className={RADHODE}>
                  {formaterMaaned(punkt.maaned)}
                </th>
                <td className={TALL}>{formaterAntall(punkt.p10)}</td>
                <td className={TALL}>{formaterAntall(punkt.p50)}</td>
                <td className={TALL}>{formaterAntall(punkt.p90)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className={SUMRAD}>
              <th scope="row" className={SUMHODE}>
                {SUM}
              </th>
              <td className={TALL}>{formaterAntall(total.p10)}</td>
              <td className={TALL}>{formaterAntall(total.p50)}</td>
              <td className={TALL}>{formaterAntall(total.p90)}</td>
            </tr>
          </tfoot>
        </table>
      </VannrettRulling>
      {merknad}
    </>
  );
}

export function Backtesttabell({
  aapen,
  onAapen,
  ...inn
}: DetaljInn & { aapen: boolean; onAapen: (aapen: boolean) => void }) {
  // Ved feil står panelhodet med tomt område under. Feilen og «Prøv igjen»
  // står i grafen (beslutningsloggen 2026-12-09).
  const { vist, skjelett } = useVistDetalj(inn);
  if (inn.produkt_id === null && !inn.laster) return null;

  return (
    <Tabellpanel id="backtest-overskrift" overskrift={PANEL_BACKTEST} omraade="backtest" skjelett={skjelett}>
      {vist !== null && <Backtestinnhold detalj={vist} aapen={aapen} onAapen={onAapen} />}
    </Tabellpanel>
  );
}

function Backtestinnhold({
  detalj,
  aapen,
  onAapen,
}: {
  detalj: ProduktDetaljSvar;
  aapen: boolean;
  onAapen: (aapen: boolean) => void;
}) {
  const baseline = detalj.backtest.sesongnaiv;
  if (detalj.backtest_nivaa === "ingen" || baseline === null) {
    return (
      <p data-backtest-ingen="" className="text-table">
        {INGEN_BACKTEST_TABELL}
      </p>
    );
  }
  const ets = detalj.backtest_nivaa === "begge" ? detalj.backtest.ets : null;
  return (
    <>
      <VannrettRulling navn={backtestTabellTekst(detalj.produkt_id, ets !== null)}>
        <table data-backtesttabell="" className={TABELL}>
          <caption className="sr-only">{backtestTabellTekst(detalj.produkt_id, ets !== null)}</caption>
          <thead>
            <tr className={HODE_RAD}>
              <th scope="col" className={KOLONNE_VENSTRE}>
                <span className="sr-only">{MAAL}</span>
              </th>
              <th scope="col" className={KOLONNE}>
                {SESONGNAIV_BASELINE}
              </th>
              <th scope="col" className={KOLONNE}>
                {ETS}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr className={RAD}>
              <th scope="row" className={RADHODE}>
                {WAPE}
              </th>
              <td className={TALL}>
                <Wape wape={baseline.metrikk.wape} />
              </td>
              {ets === null ? (
                // ETS er ikke backtestet: teksten spenner over cellene, og
                // `<th scope="col">ETS</th>` beholdes (EXPERIENCE.md).
                <td rowSpan={2} data-ets-ikke-backtestet="" className="px-2 py-1 text-left align-top">
                  {ETS_IKKE_BACKTESTET}
                </td>
              ) : (
                <td className={TALL}>
                  <Wape wape={ets.metrikk.wape} />
                </td>
              )}
            </tr>
            <tr className={RAD}>
              <th scope="row" className={RADHODE}>
                {INTERVALLDEKNING}
              </th>
              <td className={TALL}>{formaterDekning(baseline.metrikk.dekning)}</td>
              {ets !== null && <td className={TALL}>{formaterDekning(ets.metrikk.dekning)}</td>}
            </tr>
          </tbody>
        </table>
      </VannrettRulling>
      {ets !== null && detalj.dommer !== null && (
        <p data-dommer="" className="mt-3 text-table font-semibold">
          {dommerTekst(detalj.dommer)}
        </p>
      )}
      <Button
        variant="link"
        aria-expanded={aapen}
        aria-controls={DETALJER_ID}
        onClick={() => onAapen(!aapen)}
        className="mt-2.5 h-auto min-h-6 gap-1 self-start px-0 text-table"
      >
        {/* Pilikonet fra mockupen: ned når lukket, opp når åpen. */}
        {aapen ? (
          <ChevronUp aria-hidden="true" className="size-3.5" />
        ) : (
          <ChevronDown aria-hidden="true" className="size-3.5" />
        )}
        {aapen ? SKJUL_DETALJER : VIS_DETALJER}
      </Button>
    </>
  );
}

export function Detaljtabell({ aapen, ...inn }: DetaljInn & { aapen: boolean }) {
  const { vist, skjelett, feilet } = useVistDetalj(inn);
  if ((inn.produkt_id === null && !inn.laster) || feilet) return null;
  // Uten backtest finnes det ingen knapp og ingen tabell.
  const baseline = vist?.backtest.sesongnaiv ?? null;
  if (vist !== null && (vist.backtest_nivaa === "ingen" || baseline === null)) return null;

  return (
    <div
      id={DETALJER_ID}
      aria-busy={aapen && skjelett ? "true" : undefined}
      data-detaljer={aapen ? (skjelett ? "laster" : "aapen") : "lukket"}
    >
      {/* Et panel uten overskriftslinje: tabellens synlige `<caption>` er overskriften. */}
      {aapen && (
        <Panel som="div">
          <PanelKropp>
            {vist === null || baseline === null ? (
              <Skeleton className="h-48 w-full" />
            ) : (
              <VannrettRulling navn={detaljTabellTekst(vist.produkt_id)}>
                <Detaljinnhold detalj={vist} baseline={baseline} />
              </VannrettRulling>
            )}
          </PanelKropp>
        </Panel>
      )}
    </div>
  );
}

function Detaljinnhold({ detalj, baseline }: { detalj: ProduktDetaljSvar; baseline: ModellBacktest }) {
  const ets = detalj.backtest_nivaa === "begge" ? detalj.backtest.ets : null;
  return (
    <table data-detaljtabell="" className={TABELL}>
      <caption className="pb-2 text-left text-caption text-muted-foreground [caption-side:top]">
        {detaljTabellTekst(detalj.produkt_id)}
      </caption>
      <thead>
        <tr className={HODE_RAD}>
          <th scope="col" className={KOLONNE_VENSTRE}>
            {MAANED}
          </th>
          <th scope="col" className={KOLONNE}>
            {FAKTISK}
          </th>
          <th scope="col" className={`${KOLONNE} ${GRUPPE}`}>
            {BASELINE_P50}
          </th>
          <th scope="col" className={KOLONNE}>
            {BASELINE_AVVIK}
          </th>
          <th scope="col" className={KOLONNE_VENSTRE}>
            {BASELINE_I_SPENN}
          </th>
          {ets !== null && (
            <>
              <th scope="col" className={`${KOLONNE} ${GRUPPE}`}>
                {ETS_P50}
              </th>
              <th scope="col" className={KOLONNE}>
                {ETS_AVVIK}
              </th>
              <th scope="col" className={KOLONNE_VENSTRE}>
                {ETS_I_SPENN}
              </th>
            </>
          )}
        </tr>
      </thead>
      <tbody>
        {/* Rekkefølgen fra API-et. ETS-punktet på samme indeks har samme `maaned`. */}
        {baseline.punkter.map((punkt, i) => {
          const etsPunkt = ets?.punkter[i];
          return (
            <tr key={punkt.maaned} className={RAD}>
              <th scope="row" className={RADHODE}>
                {formaterMaaned(punkt.maaned)}
              </th>
              <td className={TALL}>{formaterAntall(punkt.faktisk)}</td>
              <td className={`${TALL} ${GRUPPE}`}>{formaterAntall(punkt.p50)}</td>
              <td className={TALL}>{formaterAntall(punkt.avvik)}</td>
              <td className={TEKST}>{punkt.i_spenn ? JA : NEI}</td>
              {ets !== null && (
                <>
                  <td className={`${TALL} ${GRUPPE}`}>
                    {etsPunkt === undefined ? "" : formaterAntall(etsPunkt.p50)}
                  </td>
                  <td className={TALL}>{etsPunkt === undefined ? "" : formaterAntall(etsPunkt.avvik)}</td>
                  <td className={TEKST}>{etsPunkt === undefined ? "" : etsPunkt.i_spenn ? JA : NEI}</td>
                </>
              )}
            </tr>
          );
        })}
      </tbody>
      <tfoot>
        <tr className={SUMRAD}>
          <th scope="row" className={SUMHODE}>
            {SUM}
          </th>
          <td className={TALL}>{formaterAntall(baseline.metrikk.sum_faktisk)}</td>
          <td className={`${TALL} ${GRUPPE}`} />
          <td className={TALL}>{formaterAntall(baseline.metrikk.sum_avvik)}</td>
          <td className={TEKST} />
          {ets !== null && (
            <>
              <td className={`${TALL} ${GRUPPE}`} />
              <td className={TALL}>{formaterAntall(ets.metrikk.sum_avvik)}</td>
              <td className={TEKST} />
            </>
          )}
        </tr>
      </tfoot>
    </table>
  );
}
