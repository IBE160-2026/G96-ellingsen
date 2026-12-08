"use client";

// Den lagrede rapporten for valgt datasett (`report-approved`, UX-DR10). Den er
// sammenfoldet til oppsummering, fordeling og «Vis advarsler ({n})». Mens
// datasettet hentes, vises `Skeleton` med `aria-busy="true"` (UX-DR22).
import { useState, type Ref } from "react";

import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Skeleton } from "@/components/ui/skeleton";
import type { Valideringsrapport as Rapport } from "@/lib/api/skjema";
import { SKJUL_ADVARSLER, fordeling, oppsummering, visAdvarsler } from "@/lib/tekster";

const MERKE = "✓ ";

export function Valideringsrapport({
  rapport,
  overskriftRef,
}: {
  /** `null` mens datasettet hentes. */
  rapport: Rapport | null;
  overskriftRef: Ref<HTMLHeadingElement>;
}) {
  const [aapen, setAapen] = useState(false);

  if (rapport === null) {
    return (
      <section
        aria-busy="true"
        data-rapport="laster"
        className="flex flex-col gap-2 rounded-md border-l-4 border-border bg-surface-subtle px-4 py-2.5"
      >
        <Skeleton className="h-5 w-80" />
        <Skeleton className="h-4 w-64" />
      </section>
    );
  }

  const linje = oppsummering(rapport.antall_produkter, rapport.antall_kort_historikk);
  const utenMerke = linje.startsWith(MERKE) ? linje.slice(MERKE.length) : linje;
  const { ingen, sesongnaiv, ets } = rapport.per_nivaa;
  const advarsler = rapport.advarsler;

  return (
    <section
      aria-labelledby="rapport-overskrift"
      data-rapport="godkjent"
      className="rounded-md border-l-4 border-border bg-surface-subtle px-4 py-2.5"
    >
      <h2
        id="rapport-overskrift"
        ref={overskriftRef}
        tabIndex={-1}
        className="text-panel-heading"
      >
        <span aria-hidden="true">{MERKE}</span>
        {utenMerke}
      </h2>
      <p className="mt-0.5 text-table">{fordeling(ingen, sesongnaiv, ets)}</p>
      {advarsler.length > 0 && (
        <Collapsible open={aapen} onOpenChange={setAapen}>
          <CollapsibleTrigger asChild>
            <Button variant="link" className="mt-1 min-h-8 px-0 text-table">
              {aapen ? SKJUL_ADVARSLER : visAdvarsler(advarsler.length)}
            </Button>
          </CollapsibleTrigger>
          <CollapsibleContent>
            <ul className="text-table">
              {advarsler.map((advarsel, i) => (
                <li key={i} className="py-0.5">
                  {advarsel.melding}
                </li>
              ))}
            </ul>
          </CollapsibleContent>
        </Collapsible>
      )}
    </section>
  );
}
