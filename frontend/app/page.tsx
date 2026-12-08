"use client";

// Dashbordskallet (Story 6.1): landemerker og tomme, merkede plasser for
// panelene. Skallet henter ingen data. Innholdet kommer i Story 6.2–6.7.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { DASHBORD_OVERSKRIFT, ORDMERKE } from "@/lib/tekster";

export default function Dashbord() {
  const [klient] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={klient}>
      <header className="flex min-h-topbar-height items-center gap-4 border-b border-border bg-background px-panel-padding">
        <span className="text-title">{ORDMERKE}</span>
      </header>
      <main className="flex flex-1 flex-col gap-panel-gap p-panel-padding">
        <h1 className="sr-only">{DASHBORD_OVERSKRIFT}</h1>
        <div data-omraade="rapport" />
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
    </QueryClientProvider>
  );
}
