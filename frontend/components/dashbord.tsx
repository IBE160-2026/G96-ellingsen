"use client";

// Dashbordets tilstand (Story 6.2): valgt datasett, opplasting og avvisning.
// Valgt datasett er det Kari har valgt, ellers første element i lista, som
// kommer sortert fra backend (nyeste først).
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useLayoutEffect, useMemo, useRef, useState } from "react";

import { Lasteboks } from "@/components/lasteboks";
import { Feilliste, RoedRapport } from "@/components/roed-rapport";
import { Topplinje } from "@/components/topplinje";
import { Valideringsrapport } from "@/components/valideringsrapport";
import { lastOpp } from "@/lib/api/klient";
import type { Valideringsrapport as Rapport } from "@/lib/api/skjema";
import {
  datasettDetaljSporring,
  invaliderDatasettListe,
  useDatasett,
  useDatasettDetalj,
} from "@/lib/api/sporringer";
import { MAKS_FILSTOERRELSE } from "@/lib/opplasting";
import { AVVIST_OVERSKRIFT, DASHBORD_OVERSKRIFT, FIL_FOR_STOR, antallFeil } from "@/lib/tekster";

/** Rapporten backend ville gitt ved 413. Ingen forespørsel sendes. */
const FOR_STOR_RAPPORT: Rapport = {
  status: "avvist",
  feil: [{ kode: "fil_for_stor", melding: FIL_FOR_STOR, rader: [] }],
  advarsler: [],
  antall_produkter: 0,
  per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
  antall_kort_historikk: 0,
};

type Fokus = "rapport" | "lastOpp" | null;

export function Dashbord() {
  const klient = useQueryClient();
  const [brukervalg, setBrukervalg] = useState<number | null>(null);
  // 6.2 lagrer bare én avvisning. 6.3 kan gjøre den om til en union.
  const [avvisning, setAvvisning] = useState<Rapport | null>(null);
  const [kjoerer, setKjoerer] = useState(false);
  const [fokus, setFokus] = useState<Fokus>(null);

  const rapportOverskrift = useRef<HTMLHeadingElement>(null);
  const lastOppKnapp = useRef<HTMLButtonElement>(null);

  // Samme array så lenge avvisningen er den samme, så `Feilliste` ikke lager
  // `ResizeObserver` på nytt ved hver render.
  const feilmeldinger = useMemo(
    () => avvisning?.feil.map((f) => f.melding) ?? [],
    [avvisning],
  );

  const liste = useDatasett();
  const datasett = liste.data ?? [];
  const valgtId = brukervalg ?? datasett[0]?.id ?? null;
  const detalj = useDatasettDetalj(valgtId);

  // Fokus flyttes etter commit, når målet finnes (UX-DR25).
  useLayoutEffect(() => {
    if (fokus === null) return;
    const maal = fokus === "rapport" ? rapportOverskrift.current : lastOppKnapp.current;
    if (maal) {
      maal.focus();
      setFokus(null);
    }
  });

  // FR-7: én forespørsel, aldri nye forsøk.
  const opplasting = useMutation({
    retry: 0,
    mutationFn: async (fil: File) => {
      const utfall = await lastOpp(fil);
      if (utfall.utfall === "rapport" && utfall.status === 201 && utfall.datasett_id !== null) {
        // Lista og rapporten hentes før sløret fjernes, så fokus kan gå rett til
        // rapportoverskriften.
        await invaliderDatasettListe(klient);
        await klient.prefetchQuery(datasettDetaljSporring(utfall.datasett_id));
      }
      return utfall;
    },
    // Alle tilstandsendringene i samme kall, så sløret fjernes og det nye
    // valget vises i samme render.
    onSettled: (utfall) => {
      if (utfall?.utfall === "rapport") {
        if (utfall.status === 201 && utfall.datasett_id !== null) {
          setBrukervalg(utfall.datasett_id);
        } else if (utfall.rapport.status === "avvist") {
          setAvvisning(utfall.rapport);
        }
      }
      // 409, 500, *Ingen kontakt* og tidsavbrudd vises i Story 6.3.
      setKjoerer(false);
      setFokus("rapport");
    },
  });

  function lastOppFil(fil: File) {
    setAvvisning(null);
    if (fil.size > MAKS_FILSTOERRELSE) {
      setAvvisning(FOR_STOR_RAPPORT);
      setFokus("rapport");
      return;
    }
    setKjoerer(true);
    opplasting.mutate(fil);
  }

  function velg(id: number) {
    setAvvisning(null);
    setBrukervalg(id);
  }

  function lukk() {
    setAvvisning(null);
    setFokus("lastOpp");
  }

  return (
    <>
      <div data-app-rot="" inert={kjoerer} className="flex min-h-full flex-1 flex-col">
        <Topplinje
          datasett={datasett}
          valgtId={valgtId}
          onVelg={velg}
          onFil={lastOppFil}
          lastOppRef={lastOppKnapp}
        />
        <main className="flex flex-1 flex-col gap-panel-gap p-panel-padding">
          <h1 className="sr-only">{DASHBORD_OVERSKRIFT}</h1>
          <div data-omraade="rapport">
            {avvisning ? (
              <RoedRapport
                overskriftRef={rapportOverskrift}
                onLukk={lukk}
                overskrift={
                  <>
                    {AVVIST_OVERSKRIFT}{" "}
                    <span className="font-normal text-foreground">
                      · {antallFeil(avvisning.feil.length)}
                    </span>
                  </>
                }
              >
                <Feilliste meldinger={feilmeldinger} />
              </RoedRapport>
            ) : (
              valgtId !== null && (
                <Valideringsrapport
                  key={valgtId}
                  rapport={detalj.data?.rapport ?? null}
                  overskriftRef={rapportOverskrift}
                />
              )
            )}
          </div>
          <div className="grid gap-panel-gap lg:grid-cols-[var(--spacing-sidebar-width-compact)_1fr] xl:grid-cols-[var(--spacing-sidebar-width)_1fr]">
            <div data-omraade="produktliste" />
            <div className="flex min-w-0 flex-col gap-panel-gap">
              <div data-omraade="graf" />
              <div className="grid gap-panel-gap lg:grid-cols-2">
                <div data-omraade="scenario" />
                <div data-omraade="backtest" />
              </div>
              <div data-omraade="detaljer" />
            </div>
          </div>
          <div data-omraade="wape" />
        </main>
      </div>
      <Lasteboks aktiv={kjoerer} />
    </>
  );
}
