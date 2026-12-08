"use client";

// Lasteboksen under kjøring (UX-DR21). Den ligger som søsken til app-roten,
// utenfor elementet som får `inert`. `role="status"`-regionen finnes alltid i
// DOM, og teksten skrives inn når kjøringen starter.
import { LoaderCircle } from "lucide-react";
import { useLayoutEffect, useRef } from "react";

import { KJORING_PAAGAAR } from "@/lib/tekster";

export function Lasteboks({ aktiv }: { aktiv: boolean }) {
  const boks = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    if (aktiv) boks.current?.focus();
  }, [aktiv]);

  return (
    <>
      {aktiv && <div aria-hidden="true" className="fixed inset-0 z-40 bg-background/80" />}
      <div
        ref={boks}
        tabIndex={-1}
        data-lasteboks=""
        className={
          aktiv
            ? "fixed top-1/2 left-1/2 z-50 flex max-w-[calc(100vw-32px)] -translate-x-1/2 -translate-y-1/2 items-center gap-3 rounded-md border border-border bg-background px-5 py-4 text-body"
            : "sr-only"
        }
      >
        {aktiv && (
          <LoaderCircle
            aria-hidden="true"
            className="size-5 shrink-0 animate-spin text-primary motion-reduce:animate-none"
          />
        )}
        <p role="status">{aktiv ? KJORING_PAAGAAR : ""}</p>
      </div>
    </>
  );
}
