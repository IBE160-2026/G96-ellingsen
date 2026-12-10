"use client";

// Panelene etter mockupen `key-dashbord.html` (Story 6.8, `panel` og
// `panel-header` i DESIGN.md): 1 px ramme i `border`, `rounded.md`, og en grå
// overskriftslinje med kantlinje under. Kroppen har 16 px innvendig luft.
//
// `VannrettRulling` er området grafen og tabellene scroller vannrett i under
// 1024 px (UX-DR29). Det er en fokuserbar region med navn bare når innholdet
// faktisk er bredere enn området, så grafen og tabellene ikke er tabstopp ved
// full bredde.
import {
  createElement,
  useLayoutEffect,
  useRef,
  useState,
  type ComponentProps,
  type ReactNode,
} from "react";

import { cn } from "@/lib/utils";

export function Panel({
  som = "section",
  className,
  ...props
}: ComponentProps<"section"> & { som?: "section" | "nav" | "div" }) {
  return createElement(som, {
    "data-panel": "",
    className: cn("overflow-hidden rounded-md border border-border bg-background", className),
    ...props,
  });
}

export function PanelHode({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      data-panel-hode=""
      className={cn("border-b border-border bg-surface-subtle px-4 py-2", className)}
      {...props}
    />
  );
}

export function PanelKropp({ className, ...props }: ComponentProps<"div">) {
  return <div data-panel-kropp="" className={cn("p-panel-padding", className)} {...props} />;
}

export function VannrettRulling({
  navn,
  className,
  children,
}: {
  /** `aria-label` på regionen når innholdet scroller. */
  navn: string;
  className?: string;
  children: ReactNode;
}) {
  const omraade = useRef<HTMLDivElement>(null);
  const [scroller, setScroller] = useState(false);

  // Måles når området eller innholdet endrer størrelse. Innholdet kan bytte
  // element (for eksempel tabell mot tekst), så det observeres på nytt ved
  // hver ny `children`.
  useLayoutEffect(() => {
    const element = omraade.current;
    if (element === null) return;
    const maal = () => setScroller(element.scrollWidth - element.clientWidth > 1);
    maal();
    const observatoer = new ResizeObserver(maal);
    observatoer.observe(element);
    for (const barn of element.children) observatoer.observe(barn);
    return () => observatoer.disconnect();
  }, [children]);

  return (
    <div
      ref={omraade}
      data-vannrett={scroller ? "scroller" : ""}
      className={cn("overflow-x-auto", className)}
      {...(scroller && { role: "region", tabIndex: 0, "aria-label": navn })}
    >
      {children}
    </div>
  );
}
