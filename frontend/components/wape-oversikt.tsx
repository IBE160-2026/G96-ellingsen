"use client";

// WAPE-oversikten (Story 6.7, `wape-overview`, UX-DR20, UX-DR22): én statisk
// linje nederst med `sammendrag` fra API-et uendret. Malen velges bare ut fra
// `m`. Fra 1024 px er linjen festet nederst, og høyden dens legges i
// `--wape-hoeyde` på `<html>`, så `scroll-padding-bottom` og høyden på
// produktlisten holder fokuserte elementer fri av linjen (globals.css).
// Mens et datasett byttes, vises `Skeleton` med `aria-busy="true"`.
import { useLayoutEffect, useRef } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import type { Sammendrag } from "@/lib/api/skjema";
import { formaterWape } from "@/lib/format";
import { wapeOversikt } from "@/lib/tekster";

/** CSS-variabelen med linjens målte høyde. Brukes bare fra 1024 px. */
const HOEYDE_VARIABEL = "--wape-hoeyde";

export function WapeOversikt({
  sammendrag,
  laster,
}: {
  /** `null` når det ikke finnes noe datasett å vise. */
  sammendrag: Sammendrag | null;
  laster: boolean;
}) {
  const linje = useRef<HTMLElement>(null);

  useLayoutEffect(() => {
    const element = linje.current;
    if (element === null) return;
    const rot = document.documentElement;
    // Rundet opp til hele piksler, så ingen brøkdel av en rad havner under linjen.
    const maal = () =>
      rot.style.setProperty(HOEYDE_VARIABEL, `${Math.ceil(element.getBoundingClientRect().height)}px`);
    maal();
    const observatoer = new ResizeObserver(maal);
    observatoer.observe(element);
    return () => {
      observatoer.disconnect();
      rot.style.removeProperty(HOEYDE_VARIABEL);
    };
  }, []);

  let innhold = null;
  if (laster) {
    innhold = <Skeleton className="h-[18px] w-96 max-w-full" />;
  } else if (sammendrag !== null) {
    const { total_wape, n, m } = sammendrag;
    innhold = wapeOversikt(formaterWape(total_wape.sesongnaiv), formaterWape(total_wape.ets), n, m);
  }

  return (
    <footer
      ref={linje}
      data-omraade="wape"
      aria-busy={laster ? "true" : undefined}
      className="min-h-9 border-t border-border bg-surface-subtle px-4 py-[9px] text-table tabular-nums lg:sticky lg:bottom-0"
    >
      {innhold}
    </footer>
  );
}
