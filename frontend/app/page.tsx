"use client";

// Én klientkomponent (AD-12). Tilstanden og panelene står i `Dashbord`.
// Produktliste, graf, tabeller og WAPE-linje kommer i Story 6.4–6.7.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { Dashbord } from "@/components/dashbord";

export default function Side() {
  const [klient] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={klient}>
      <Dashbord />
    </QueryClientProvider>
  );
}
