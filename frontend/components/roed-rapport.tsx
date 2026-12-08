"use client";

// Den røde rapporten (`report-rejected`, UX-DR11). Overskrift og innhold er
// props, så Story 6.3 kan bruke den for *Kjøring feilet*, 409 og *Ingen kontakt*
// uten å endre komponenten.
import { useLayoutEffect, useRef, useState, type ReactNode, type Ref } from "react";

import { Button } from "@/components/ui/button";
import { FEIL_I_FILA, LUKK } from "@/lib/tekster";

export function RoedRapport({
  overskrift,
  overskriftRef,
  onLukk,
  children,
}: {
  overskrift: ReactNode;
  overskriftRef: Ref<HTMLHeadingElement>;
  onLukk: () => void;
  children?: ReactNode;
}) {
  return (
    <section
      aria-labelledby="rapport-overskrift"
      className="rounded-md border-l-4 border-destructive bg-destructive-subtle px-4 py-2.5"
    >
      <div className="flex items-baseline justify-between gap-4">
        <h2
          id="rapport-overskrift"
          ref={overskriftRef}
          tabIndex={-1}
          className="text-panel-heading text-destructive"
        >
          {overskrift}
        </h2>
        <Button variant="link" className="min-h-8 px-0 text-table" onClick={onLukk}>
          {LUKK}
        </Button>
      </div>
      {children}
    </section>
  );
}

/**
 * Alle feilene i filrekkefølge med meldingene fra backend. Når lista er høyere
 * enn 320 px, scroller den og blir en fokuserbar region (UX-DR11).
 */
export function Feilliste({ meldinger }: { meldinger: string[] }) {
  const liste = useRef<HTMLDivElement>(null);
  const [scroller, setScroller] = useState(false);

  useLayoutEffect(() => {
    const element = liste.current;
    if (!element) return;
    const maal = () => setScroller(element.scrollHeight > element.clientHeight);
    maal();
    const observatoer = new ResizeObserver(maal);
    observatoer.observe(element);
    return () => observatoer.disconnect();
  }, [meldinger]);

  return (
    <div
      ref={liste}
      data-feilliste=""
      className="mt-2 max-h-report-max-height overflow-y-auto text-table"
      {...(scroller && { role: "region", tabIndex: 0, "aria-label": FEIL_I_FILA })}
    >
      <ul>
        {meldinger.map((melding, i) => (
          <li key={i} className="py-0.5">
            {melding}
          </li>
        ))}
      </ul>
    </div>
  );
}
