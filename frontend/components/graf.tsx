"use client";

// Grafpanelet (Story 6.5, UX-DR15, UX-DR16, UX-DR22): historikk, prognose og
// spenn for produktet som er hentet, med panelhode, forklaring og
// historikktabell. Dataene vises uendret fra API-et. Det eneste grafen legger
// til, er at P10, P50 og P90 for siste faktiske måned settes lik `antall`, så
// båndet og P50 henger sammen med historikken. Mens et nytt produkt hentes,
// står forrige i 150 ms, og så vises `Skeleton` med `aria-busy`.
import { useEffect, useRef, useState } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Skeleton } from "@/components/ui/skeleton";
import { rundeAkseverdier } from "@/lib/akse";
import type { ProduktDetaljSvar } from "@/lib/api/skjema";
import { formaterAntall, formaterMaaned } from "@/lib/format";
import {
  FAKTISK,
  FORKLARING_FORVENTET,
  FORKLARING_HISTORIKK,
  FORKLARING_SPENN,
  FORVENTET,
  FYLT_INN,
  INGEN_PROGNOSE,
  MAANED,
  OPTIMISTISK,
  PESSIMISTISK,
  PIL,
  PROEV_IGJEN,
  PROGNOSE_MARKOER,
  PROGNOSE_UNDERTEKST,
  SKJUL_HISTORIKK,
  VIS_HISTORIKK,
  grafAriaLabel,
  grafAriaLabelIngen,
  historikkTabellTekst,
  kunneIkkeHente,
  prognoseOverskrift,
} from "@/lib/tekster";

/** Forrige produkt står så lenge før `Skeleton` vises (EXPERIENCE.md). */
const FORRIGE_STAAR_MS = 150;

/** Øktminnet for historikktabellen. Gjelder på tvers av produkter. */
const HISTORIKKTABELL_NOEKKEL = "prognos.historikktabell";

const FARGE = {
  historikk: "var(--color-chart-history)",
  prognose: "var(--color-chart-forecast)",
  baand: "var(--color-chart-band)",
  baandKant: "var(--color-chart-band-edge)",
  horisont: "var(--color-chart-horizon)",
  rutenett: "var(--color-gridline)",
  akse: "var(--color-muted-foreground)",
  kant: "var(--color-border)",
} as const;

const STIPLET = "6 4";

/** Ett punkt på månedsaksen. Prognosemånedene har bare P-verdiene. */
type Punkt = {
  maaned: string;
  historisk: boolean;
  antall?: number;
  p10?: number;
  p50?: number;
  p90?: number;
};

function punkter(detalj: ProduktDetaljSvar): Punkt[] {
  const sisteIndeks = detalj.historikk.length - 1;
  const harPrognose = detalj.prognose.length > 0;
  const historikk = detalj.historikk.map((h, i): Punkt => {
    // Siste faktiske punkt: P50 og båndet starter her, så kurven henger sammen.
    if (harPrognose && i === sisteIndeks) {
      return { maaned: h.maaned, historisk: true, antall: h.antall, p10: h.antall, p50: h.antall, p90: h.antall };
    }
    return { maaned: h.maaned, historisk: true, antall: h.antall };
  });
  const prognose = detalj.prognose.map(
    (p): Punkt => ({ maaned: p.maaned, historisk: false, p10: p.p10, p50: p.p50, p90: p.p90 }),
  );
  return [...historikk, ...prognose];
}

function baand(punkt: Punkt): [number, number] | null {
  return punkt.p10 === undefined || punkt.p90 === undefined ? null : [punkt.p10, punkt.p90];
}

function ariaLabel(detalj: ProduktDetaljSvar): string {
  const fra = formaterMaaned(detalj.historikk[0].maaned);
  const til = formaterMaaned(detalj.historikk[detalj.historikk.length - 1].maaned);
  const total = detalj.scenariototal;
  if (total === null || detalj.prognose.length === 0) {
    return grafAriaLabelIngen(detalj.produkt_id, fra, til);
  }
  return grafAriaLabel(detalj.produkt_id, fra, til, total.p50, total.p10, total.p90);
}

function lesHistorikktabell(): boolean {
  try {
    return window.sessionStorage.getItem(HISTORIKKTABELL_NOEKKEL) === "aapen";
  } catch {
    return false;
  }
}

function lagreHistorikktabell(aapen: boolean) {
  try {
    window.sessionStorage.setItem(HISTORIKKTABELL_NOEKKEL, aapen ? "aapen" : "lukket");
  } catch {
    // Øktminnet er et tillegg. Uten det gjelder valget bare til siden lastes på nytt.
  }
}

function Verdi({ navn, antall }: { navn: string; antall: number }) {
  return (
    <div className="flex justify-between gap-4">
      <span>{navn}</span>
      <span className="text-right tabular-nums">{formaterAntall(antall)}</span>
    </div>
  );
}

function Verktoeytips({
  active,
  payload,
}: {
  active?: boolean;
  payload?: ReadonlyArray<{ payload?: Punkt }>;
}) {
  const punkt = payload?.[0]?.payload;
  if (!active || punkt === undefined) return null;
  return (
    <div
      data-graf-tooltip=""
      className="min-w-36 rounded-md border border-border bg-background px-2 py-1.5 text-table"
    >
      <div className="font-semibold">{formaterMaaned(punkt.maaned)}</div>
      {punkt.historisk ? (
        <Verdi navn={FAKTISK} antall={punkt.antall ?? 0} />
      ) : (
        <>
          <Verdi navn={PESSIMISTISK} antall={punkt.p10 ?? 0} />
          <Verdi navn={FORVENTET} antall={punkt.p50 ?? 0} />
          <Verdi navn={OPTIMISTISK} antall={punkt.p90 ?? 0} />
        </>
      )}
    </div>
  );
}

function Markoer({ viewBox }: { viewBox?: { x?: number; y?: number } }) {
  const x = (viewBox?.x ?? 0) + 6;
  const y = (viewBox?.y ?? 0) + 12;
  return (
    <text x={x} y={y} fill={FARGE.akse} fontSize={12} data-graf-markoer="">
      {PROGNOSE_MARKOER} <tspan aria-hidden="true">{PIL}</tspan>
    </text>
  );
}

function Forklaring({ medPrognose }: { medPrognose: boolean }) {
  return (
    <div
      aria-hidden="true"
      data-graf-forklaring=""
      className="mt-2 flex flex-wrap gap-5 text-caption text-muted-foreground"
    >
      <span className="inline-flex items-center gap-1.5">
        <svg width="24" height="10">
          <line x1="0" x2="24" y1="5" y2="5" stroke={FARGE.historikk} strokeWidth={2} />
        </svg>
        {FORKLARING_HISTORIKK}
      </span>
      {medPrognose && (
        <>
          <span className="inline-flex items-center gap-1.5">
            <svg width="24" height="10">
              <line
                x1="0"
                x2="24"
                y1="5"
                y2="5"
                stroke={FARGE.prognose}
                strokeWidth={2}
                strokeDasharray={STIPLET}
              />
            </svg>
            {FORKLARING_FORVENTET}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <svg width="18" height="12">
              <rect x="0" y="1" width="18" height="10" fill={FARGE.baand} />
              <line x1="0" x2="18" y1="1.5" y2="1.5" stroke={FARGE.baandKant} strokeWidth={1} />
              <line x1="0" x2="18" y1="10.5" y2="10.5" stroke={FARGE.baandKant} strokeWidth={1} />
            </svg>
            {FORKLARING_SPENN}
          </span>
        </>
      )}
    </div>
  );
}

/** Grafens høyde: 360 px, eller 300 px når vinduet er lavere enn 800 px. */
const HOEYDE = "h-chart-height [@media(max-height:799.98px)]:h-chart-height-compact";

function Diagram({ detalj }: { detalj: ProduktDetaljSvar }) {
  // Esc skjuler tooltipen til neste pekerbevegelse over grafen. Recharts
  // skjuler den ikke selv (sett i reviewen: uten lytteren står den etter Esc).
  // Ved neste pekerbevegelse monteres tooltipen på nytt (`key`), så den vises
  // igjen uten at pekeren må nå en ny måned.
  const [tipsSkjult, setTipsSkjult] = useState(false);
  const [tipsNr, setTipsNr] = useState(0);
  useEffect(() => {
    function tast(hendelse: KeyboardEvent) {
      if (hendelse.key === "Escape") setTipsSkjult(true);
    }
    document.addEventListener("keydown", tast);
    return () => document.removeEventListener("keydown", tast);
  }, []);

  function pekerFlyttet() {
    if (!tipsSkjult) return;
    setTipsSkjult(false);
    setTipsNr((nr) => nr + 1);
  }

  const data = punkter(detalj);
  const medPrognose = detalj.prognose.length > 0;
  const foerstePrognose = detalj.prognose[0]?.maaned;
  const akseverdier = rundeAkseverdier(Math.max(...data.map((p) => Math.max(p.antall ?? 0, p.p90 ?? 0))));

  return (
    <div
      role="img"
      aria-label={ariaLabel(detalj)}
      data-graf=""
      className={`relative w-full ${HOEYDE}`}
      onMouseMove={pekerFlyttet}
    >
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart
          data={data}
          accessibilityLayer={false}
          // Navnet står på `role="img"` rundt. SVG-en er bare grafikk.
          role="presentation"
          margin={{ top: 16, right: 32, bottom: 4, left: 0 }}
        >
          <CartesianGrid vertical={false} stroke={FARGE.rutenett} />
          <XAxis
            dataKey="maaned"
            tickFormatter={formaterMaaned}
            interval="preserveStartEnd"
            minTickGap={24}
            stroke={FARGE.kant}
            tick={{ fill: FARGE.akse, fontSize: 12 }}
          />
          <YAxis
            // Runde verdier fra 0 (0, 50, 100, 150), ikke stegene til Recharts.
            domain={[0, akseverdier[akseverdier.length - 1]]}
            ticks={akseverdier}
            allowDecimals={false}
            tickFormatter={formaterAntall}
            width={48}
            stroke={FARGE.kant}
            tick={{ fill: FARGE.akse, fontSize: 12 }}
          />
          {medPrognose && (
            <>
              <Area
                dataKey={baand}
                type="linear"
                fill={FARGE.baand}
                fillOpacity={1}
                stroke="none"
                isAnimationActive={false}
                activeDot={false}
              />
              <Line
                dataKey="p10"
                type="linear"
                stroke={FARGE.baandKant}
                strokeWidth={1}
                dot={false}
                activeDot={false}
                isAnimationActive={false}
              />
              <Line
                dataKey="p90"
                type="linear"
                stroke={FARGE.baandKant}
                strokeWidth={1}
                dot={false}
                activeDot={false}
                isAnimationActive={false}
              />
            </>
          )}
          <Line
            dataKey="antall"
            type="linear"
            stroke={FARGE.historikk}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          {medPrognose && (
            <Line
              dataKey="p50"
              type="linear"
              stroke={FARGE.prognose}
              strokeWidth={2}
              strokeDasharray={STIPLET}
              dot={false}
              isAnimationActive={false}
            />
          )}
          {foerstePrognose !== undefined && (
            <ReferenceLine
              x={foerstePrognose}
              stroke={FARGE.horisont}
              strokeWidth={1}
              label={<Markoer />}
            />
          )}
          <Tooltip
            key={tipsNr}
            content={<Verktoeytips />}
            active={tipsSkjult ? false : undefined}
            isAnimationActive={false}
            cursor={{ stroke: FARGE.kant }}
          />
        </ComposedChart>
      </ResponsiveContainer>
      {!medPrognose && (
        <p
          data-graf-ingen=""
          className="pointer-events-none absolute inset-0 flex items-center justify-center text-table"
        >
          <span className="bg-background/80 px-2">{INGEN_PROGNOSE}</span>
        </p>
      )}
    </div>
  );
}

function Historikktabell({
  detalj,
  aapen,
  onAapen,
}: {
  detalj: ProduktDetaljSvar;
  aapen: boolean;
  onAapen: (aapen: boolean) => void;
}) {
  // Nyeste måned øverst. Rekkefølgen snus bare for visning.
  const rader = [...detalj.historikk].reverse();
  return (
    <Collapsible open={aapen} onOpenChange={onAapen}>
      <CollapsibleTrigger asChild>
        <Button variant="link" className="mt-2 min-h-8 px-0 text-table">
          {aapen ? SKJUL_HISTORIKK : VIS_HISTORIKK}
        </Button>
      </CollapsibleTrigger>
      <CollapsibleContent>
        <table data-historikktabell="" className="w-full border-collapse text-table tabular-nums">
          <caption className="sr-only">{historikkTabellTekst(detalj.produkt_id)}</caption>
          <thead>
            <tr className="border-b border-border bg-surface-subtle">
              <th scope="col" className="px-2 py-1 text-left font-semibold">
                {MAANED}
              </th>
              <th scope="col" className="px-2 py-1 text-right font-semibold">
                {FAKTISK}
              </th>
            </tr>
          </thead>
          <tbody>
            {rader.map((rad) => (
              <tr key={rad.maaned} className="border-b border-gridline last:border-b-0">
                <th scope="row" className="px-2 py-1 text-left font-normal">
                  {formaterMaaned(rad.maaned)}
                </th>
                <td className="px-2 py-1 text-right">
                  {formaterAntall(rad.antall)}
                  {rad.utfylt && ` ${FYLT_INN}`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </CollapsibleContent>
    </Collapsible>
  );
}

export function Graf({
  produkt_id,
  detalj,
  feilet,
  laster,
  onProevIgjen,
}: {
  /** Produktet som hentes. `null` når ingen detalj skal vises. */
  produkt_id: string | null;
  /** Detaljen for `produkt_id`, når den er hentet. */
  detalj: ProduktDetaljSvar | undefined;
  /** Hentingen feilet etter nye forsøk, og det finnes ingen data. */
  feilet: boolean;
  /** Detaljen hentes, eller produktet er ikke kjent ennå (*Datasett byttes*). */
  laster: boolean;
  onProevIgjen: () => void;
}) {
  const overskrift = useRef<HTMLHeadingElement>(null);
  const [historikkAapen, setHistorikkAapen] = useState(false);
  // Forrige detalj som ble vist. Den står i 150 ms mens et nytt produkt hentes.
  // Etter en feil og under *Datasett byttes* (`produkt_id === null`) finnes
  // det ingen forrige, så `Skeleton` vises med en gang.
  const [forrige, setForrige] = useState<ProduktDetaljSvar | null>(null);
  const [skjelettFor, setSkjelettFor] = useState<string | null>(null);
  const [flyttFokus, setFlyttFokus] = useState(false);

  if (detalj !== undefined && detalj !== forrige) setForrige(detalj);
  if ((feilet || produkt_id === null) && forrige !== null) setForrige(null);

  // Øktminnet leses etter montering, så server og klient rendrer det samme.
  useEffect(() => {
    setHistorikkAapen(lesHistorikktabell());
  }, []);

  const noekkel = produkt_id ?? "";
  const venter = detalj === undefined && !feilet && laster;
  useEffect(() => {
    // Ventingen er over: neste venting på samme produkt starter med forrige
    // i 150 ms igjen.
    if (!venter) {
      setSkjelettFor(null);
      return;
    }
    const timer = setTimeout(() => setSkjelettFor(noekkel), FORRIGE_STAAR_MS);
    return () => clearTimeout(timer);
  }, [venter, noekkel]);

  // «Prøv igjen» forsvinner, så fokus går til panelets overskrift.
  useEffect(() => {
    if (!flyttFokus) return;
    overskrift.current?.focus();
    setFlyttFokus(false);
  }, [flyttFokus]);

  function endreHistorikk(aapen: boolean) {
    setHistorikkAapen(aapen);
    lagreHistorikktabell(aapen);
  }

  function proevIgjen() {
    setFlyttFokus(true);
    onProevIgjen();
  }

  if (produkt_id === null && !laster) return null;

  // Hva som vises: detaljen, forrige detalj de første 150 ms, `Skeleton` eller feilen.
  const vist: ProduktDetaljSvar | null =
    detalj ?? (venter && skjelettFor !== noekkel ? forrige : null);
  const skjelett = vist === null && !feilet;
  const visesId = vist?.produkt_id ?? produkt_id;
  const undertekst =
    vist === null || vist.prognosemodell === null ? null : PROGNOSE_UNDERTEKST[vist.prognosemodell];
  const tilstand = feilet ? "feil" : skjelett ? "laster" : "klar";

  return (
    <section
      aria-labelledby={visesId === null ? undefined : "graf-overskrift"}
      aria-busy={skjelett ? "true" : undefined}
      data-graf-panel={tilstand}
      className="flex flex-col"
    >
      <div className="mb-2 flex min-h-6 flex-col">
        {visesId === null ? (
          // *Datasett byttes*: produktet er ikke kjent ennå.
          <Skeleton className="h-5 w-48" />
        ) : (
          <h2 id="graf-overskrift" ref={overskrift} tabIndex={-1} className="text-panel-heading">
            {prognoseOverskrift(visesId)}
          </h2>
        )}
        {undertekst !== null && (
          <p data-graf-undertekst="" className="text-caption text-muted-foreground">
            {undertekst}
          </p>
        )}
      </div>
      {feilet && produkt_id !== null ? (
        <div
          data-graf-feil=""
          className={`flex w-full flex-col items-center justify-center gap-1 text-table text-muted-foreground ${HOEYDE}`}
        >
          <p>{kunneIkkeHente(produkt_id)}</p>
          <Button variant="link" className="min-h-8 px-0 text-table" onClick={proevIgjen}>
            {PROEV_IGJEN}
          </Button>
        </div>
      ) : vist === null ? (
        <Skeleton className={`w-full ${HOEYDE}`} />
      ) : (
        <>
          <Diagram detalj={vist} />
          <Forklaring medPrognose={vist.prognose.length > 0} />
          <Historikktabell detalj={vist} aapen={historikkAapen} onAapen={endreHistorikk} />
        </>
      )}
    </section>
  );
}
