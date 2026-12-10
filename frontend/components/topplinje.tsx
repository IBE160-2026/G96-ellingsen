"use client";

// Topplinjen (UX-DR7–UX-DR9): ordmerke, datasettvelger og **Last opp CSV** med
// kolonnekravet under. Den er ikke festet. Under 1024 px bryter den linjen, og
// velgeren har ingen minstebredde, så siden ikke scroller vannrett (UX-DR29).
import { useRef, type ChangeEvent, type Ref } from "react";

import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { DatasettElement } from "@/lib/api/skjema";
import { formaterTidspunkt } from "@/lib/format";
import { DATASETT_ETIKETT, KOLONNEKRAV, LAST_OPP_CSV, ORDMERKE } from "@/lib/tekster";

export function Topplinje({
  datasett,
  valgtId,
  onVelg,
  onFil,
  lastOppRef,
}: {
  /** Sortert av backend, nyeste først. Sorteres ikke på nytt. */
  datasett: DatasettElement[];
  valgtId: number | null;
  onVelg: (id: number) => void;
  onFil: (fil: File) => void;
  lastOppRef: Ref<HTMLButtonElement>;
}) {
  const filvelger = useRef<HTMLInputElement>(null);

  function filValgt(hendelse: ChangeEvent<HTMLInputElement>) {
    const fil = hendelse.target.files?.[0];
    // Tømmes, så samme fil kan velges igjen.
    hendelse.target.value = "";
    if (fil) onFil(fil);
  }

  return (
    <header className="flex min-h-topbar-height flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-border bg-background px-panel-padding py-1.5">
      <div className="flex min-w-0 flex-wrap items-center gap-x-6 gap-y-2">
        <span className="text-title">{ORDMERKE}</span>
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <label htmlFor="datasettvelger" className="text-label">
            {DATASETT_ETIKETT}
          </label>
          <Select
            value={valgtId === null ? "" : String(valgtId)}
            onValueChange={(verdi) => onVelg(Number(verdi))}
          >
            <SelectTrigger id="datasettvelger" className="max-w-full min-w-0 bg-background lg:min-w-80">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {datasett.map((d) => (
                <SelectItem key={d.id} value={String(d.id)}>
                  {`${d.filnavn} · ${formaterTidspunkt(d.opplastet)}`}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
      <div className="flex flex-col items-end gap-0.5">
        <Button
          ref={lastOppRef}
          aria-describedby="kolonnekrav"
          className="min-h-8 px-3.5 font-semibold"
          onClick={() => filvelger.current?.click()}
        >
          {LAST_OPP_CSV}
        </Button>
        <p id="kolonnekrav" className="text-caption text-muted-foreground">
          {KOLONNEKRAV}
        </p>
        <input
          ref={filvelger}
          type="file"
          accept=".csv"
          hidden
          data-filvelger=""
          onChange={filValgt}
        />
      </div>
    </header>
  );
}
