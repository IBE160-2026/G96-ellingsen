"use client";

// Dashbordets tilstand (Story 6.2 og 6.3): valgt datasett, opplasting og de
// røde rapportene. Valgt datasett er det Kari har valgt, ellers første element
// i lista, som kommer sortert fra backend (nyeste først). Ved opplasting låses
// `brukervalg` til datasettet som vises, så forrige valg står hvis opplastingen
// feiler. Under et bytte viser velgeren `ventende` til hentingen er ferdig.
//
// Story 6.4: valgt produkt hører til datasettet. Uten et valg for datasettet
// som vises, er første rad valgt (autovalg). Produktdetaljen hentes med en gang
// ved autovalg og klikk, og 200 ms etter siste piltast.
//
// Story 6.5: grafpanelet viser detaljen for produktet som hentes. Feil i
// produktdetaljen vises i grafområdet, aldri som *Ingen kontakt* i rapporten.
//
// Story 6.6: scenariotabellen, backtest-tabellen og detaljene viser den samme
// detaljen som grafen, så de bytter samtidig (FR-19) og står utenfor søket
// (FR-26). Om detaljene er åpne, eies her, siden knappen og tabellen står i
// ulike områder.
//
// Story 6.7: WAPE-linjen viser `sammendrag` for datasettet som vises, og har
// *Datasett byttes* på samme betingelse som rapporten.
//
// Story 6.8: hopplenken står først i app-roten, og app-roten har maksbredden
// 1280 px fra mockupen, midt i vinduet. Under 1024 px ligger panelene i én
// kolonne i DOM-rekkefølgen (UX-DR29).
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

import { Graf } from "@/components/graf";
import { Lasteboks } from "@/components/lasteboks";
import { Produktliste } from "@/components/produktliste";
import { Feilliste, RoedRapport } from "@/components/roed-rapport";
import { Backtesttabell, Detaljtabell, Scenariotabell, useDetaljerAapen } from "@/components/tabeller";
import { Topplinje } from "@/components/topplinje";
import { Valideringsrapport } from "@/components/valideringsrapport";
import { WapeOversikt } from "@/components/wape-oversikt";
import { lastOpp } from "@/lib/api/klient";
import type { Valideringsrapport as Rapport } from "@/lib/api/skjema";
import {
  datasettDetaljSporring,
  invaliderDatasettListe,
  noekler,
  produkterSporring,
  produktSporring,
  useDatasett,
  useDatasettDetalj,
  useProdukt,
  useProdukter,
} from "@/lib/api/sporringer";
import { MAKS_FILSTOERRELSE } from "@/lib/opplasting";
import type { DetaljInn } from "@/lib/vist-detalj";
import {
  AVVIST_OVERSKRIFT,
  DASHBORD_OVERSKRIFT,
  FIL_FOR_STOR,
  HOPP_TIL_PRODUKTLISTEN,
  INGEN_KONTAKT,
  KJORING_FEILET_OVERSKRIFT,
  TIDSAVBRUDD,
  antallFeil,
} from "@/lib/tekster";

/** Rapporten backend ville gitt ved 413. Ingen forespørsel sendes. */
const FOR_STOR_RAPPORT: Rapport = {
  status: "avvist",
  feil: [{ kode: "fil_for_stor", melding: FIL_FOR_STOR, rader: [] }],
  advarsler: [],
  antall_produkter: 0,
  per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
  antall_kort_historikk: 0,
};

/** De røde variantene (UX-DR11). */
type RoedVariant =
  | { type: "avvist"; rapport: Rapport }
  | { type: "feilet"; meldinger: string[] }
  | { type: "ingenKontakt" };

type Fokus = "rapport" | "lastOpp" | null;

/** Et produkt i et bestemt datasett. Gjelder bare når datasettet vises. */
type Produktvalg = { datasett: number; produkt_id: string };

/** Detaljen hentes 200 ms etter siste piltast (EXPERIENCE.md). */
const TAST_FORSINKELSE_MS = 200;

type Opplastingssvar = Awaited<ReturnType<typeof lastOpp>>;

type Opplastingsutfall = {
  utfall: Opplastingssvar;
  /** `false` når lista eller det nye datasettet ikke kunne hentes etter 201. */
  oppfoelgingOk: boolean;
};

/** Den røde varianten for et utfall som ikke er en godkjent opplasting. */
function roedVariant(utfall: Opplastingssvar | undefined): RoedVariant {
  switch (utfall?.utfall) {
    case "rapport":
      return utfall.rapport.status === "avvist"
        ? { type: "avvist", rapport: utfall.rapport }
        : { type: "feilet", meldinger: utfall.rapport.feil.map((f) => f.melding) };
    case "tidsavbrudd":
      return { type: "feilet", meldinger: [TIDSAVBRUDD] };
    // `detail` er ikke en norsk brukertekst (NFR-4), så bare overskriften vises.
    case "feil":
    case "ok":
      return { type: "feilet", meldinger: [] };
    default:
      return { type: "ingenKontakt" };
  }
}

export function Dashbord() {
  const klient = useQueryClient();
  const [brukervalg, setBrukervalg] = useState<number | null>(null);
  // Datasettet som hentes etter et bytte. Det lagres som valg først når
  // hentingen lykkes.
  const [ventende, setVentende] = useState<number | null>(null);
  const sisteValg = useRef<number | null>(null);
  const [roed, setRoed] = useState<RoedVariant | null>(null);
  const [kjoerer, setKjoerer] = useState(false);
  const [proeverIgjen, setProeverIgjen] = useState(false);
  const [fokus, setFokus] = useState<Fokus>(null);
  // Valgt produkt og produktet som hentes. De er like, bortsett fra de 200 ms
  // etter en piltast.
  const [produktvalg, setProduktvalg] = useState<Produktvalg | null>(null);
  const [hentevalg, setHentevalg] = useState<Produktvalg | null>(null);
  const tastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [detaljerAapen, endreDetaljer] = useDetaljerAapen();

  const rapportOverskrift = useRef<HTMLHeadingElement>(null);
  const lastOppKnapp = useRef<HTMLButtonElement>(null);

  // Samme array så lenge avvisningen er den samme, så `Feilliste` ikke lager
  // `ResizeObserver` på nytt ved hver render.
  const feilmeldinger = useMemo(
    () => (roed?.type === "avvist" ? roed.rapport.feil.map((f) => f.melding) : []),
    [roed],
  );

  const liste = useDatasett();
  const datasett = liste.data ?? [];
  const valgtId = brukervalg ?? datasett[0]?.id ?? null;
  const detalj = useDatasettDetalj(valgtId);
  const produkter = useProdukter(valgtId);
  const autovalg = produkter.data?.[0]?.produkt_id ?? null;
  const valgtProdukt =
    produktvalg !== null && produktvalg.datasett === valgtId ? produktvalg.produkt_id : autovalg;
  const hentProdukt =
    hentevalg !== null && hentevalg.datasett === valgtId ? hentevalg.produkt_id : autovalg;
  // Detaljen vises i grafen (Story 6.5) og i tabellene (Story 6.6).
  const produkt = useProdukt(valgtId, hentProdukt);

  useEffect(() => () => avbrytTast(), []);

  // GET-feil ved første innlasting: lista eller detaljen for valgt datasett
  // kunne ikke hentes etter nye forsøk (EXPERIENCE.md, UJ-4 *Feil*).
  const listeFeilet = liste.isError && liste.data === undefined;
  const detaljFeilet = detalj.isError && detalj.data === undefined;
  const produkterFeilet = produkter.isError && produkter.data === undefined;
  // Bare hentingen Kari selv ba om med «Lukk». Henting i bakgrunnen (for
  // eksempel ved fokus på fanen) skal ikke få *Ingen kontakt* til å blinke.
  const henter = proeverIgjen;
  const visHentefeil = roed === null && ventende === null && !henter && (listeFeilet || detaljFeilet || produkterFeilet);

  // Fokus til teksten når *Ingen kontakt* for en GET-feil dukker opp.
  const forrigeHentefeil = useRef(false);
  useLayoutEffect(() => {
    if (visHentefeil && !forrigeHentefeil.current) setFokus("rapport");
    forrigeHentefeil.current = visHentefeil;
  }, [visHentefeil]);

  // Fokus flyttes etter commit, når målet finnes (UX-DR25). Ingen nullstilling
  // uten mål: hver vei som setter fokus, har et mål i samme render, så en
  // nullstilling kunne ikke bevises med en test (beslutningsloggen 2026-12-08).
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
    // Backend kjører lokalt: opplastingen settes ikke på pause når nettleseren
    // melder at den er frakoblet (NFR-1, beslutningsloggen 2026-12-08).
    networkMode: "always",
    mutationFn: async (fil: File): Promise<Opplastingsutfall> => {
      const utfall = await lastOpp(fil);
      if (utfall.utfall === "rapport" && utfall.status === 201 && utfall.datasett_id !== null) {
        // Lista og rapporten hentes før sløret fjernes, så fokus kan gå rett til
        // rapportoverskriften. `invalidateQueries` kaster ikke, så status leses.
        await invaliderDatasettListe(klient);
        if (klient.getQueryState(noekler.datasett())?.status === "error") {
          return { utfall, oppfoelgingOk: false };
        }
        try {
          await Promise.all([
            klient.fetchQuery(datasettDetaljSporring(utfall.datasett_id)),
            klient.fetchQuery(produkterSporring(utfall.datasett_id)),
          ]);
        } catch {
          return { utfall, oppfoelgingOk: false };
        }
      }
      return { utfall, oppfoelgingOk: true };
    },
    // Alle tilstandsendringene i samme kall, så sløret fjernes og det nye
    // valget vises i samme render.
    onSettled: (svar) => {
      const utfall = svar?.utfall;
      if (utfall?.utfall === "rapport" && utfall.status === 201 && utfall.datasett_id !== null) {
        if (svar?.oppfoelgingOk) byttDatasett(utfall.datasett_id);
        else setRoed({ type: "ingenKontakt" });
      } else {
        setRoed(roedVariant(utfall));
      }
      setKjoerer(false);
      setFokus("rapport");
    },
  });

  function lastOppFil(fil: File) {
    setRoed(null);
    // Et bytte som pågår, avbrytes. Forrige valg blir stående hvis
    // opplastingen feiler, også når lista endres etter en 201.
    sisteValg.current = null;
    setVentende(null);
    if (brukervalg === null && valgtId !== null) setBrukervalg(valgtId);
    if (fil.size > MAKS_FILSTOERRELSE) {
      setRoed({ type: "avvist", rapport: FOR_STOR_RAPPORT });
      setFokus("rapport");
      return;
    }
    setKjoerer(true);
    opplasting.mutate(fil);
  }

  function avbrytTast() {
    if (tastTimer.current !== null) clearTimeout(tastTimer.current);
    tastTimer.current = null;
  }

  /** Nytt datasett: produktvalget nullstilles, så første rad blir valgt. */
  function byttDatasett(id: number) {
    avbrytTast();
    setProduktvalg(null);
    setHentevalg(null);
    setBrukervalg(id);
  }

  // Klikk og Enter henter med en gang. Piltaster, Home og End henter 200 ms
  // etter siste tastetrykk, og naboene i det filtrerte utvalget hentes etterpå.
  function velgProdukt(produkt_id: string, naboer: string[] | null) {
    if (valgtId === null) return;
    const id = valgtId;
    const valg = { datasett: id, produkt_id };
    avbrytTast();
    setProduktvalg(valg);
    if (naboer === null) {
      setHentevalg(valg);
      return;
    }
    tastTimer.current = setTimeout(() => {
      tastTimer.current = null;
      setHentevalg(valg);
      void klient.prefetchQuery(produktSporring(id, produkt_id)).then(() => {
        for (const nabo of naboer) void klient.prefetchQuery(produktSporring(id, nabo));
      });
    }, TAST_FORSINKELSE_MS);
  }

  // Det nye datasettet og produktene hentes før valget lagres. Feiler
  // hentingen, går velgeren tilbake til forrige datasett, og *Ingen kontakt*
  // vises.
  function velg(id: number) {
    setRoed(null);
    sisteValg.current = id;
    setVentende(id);
    Promise.all([
      klient.fetchQuery(datasettDetaljSporring(id)),
      klient.fetchQuery(produkterSporring(id)),
    ]).then(
      () => {
        if (sisteValg.current !== id) return;
        sisteValg.current = null;
        setVentende(null);
        byttDatasett(id);
      },
      () => {
        if (sisteValg.current !== id) return;
        sisteValg.current = null;
        setVentende(null);
        setRoed({ type: "ingenKontakt" });
        setFokus("rapport");
      },
    );
  }

  // Fantes ingen godkjent rapport å vise (lista eller første detalj feilet),
  // hentes den på nytt (beslutning fra Mathias 2026-12-08, valg A). Lista
  // hentes på nytt også når den har gamle data, for eksempel etter en 201 der
  // listehentingen feilet, så det nye datasettet kommer med i velgeren.
  function lukk() {
    setRoed(null);
    setFokus("lastOpp");
    const nyHenting: Promise<unknown>[] = [];
    if (liste.isError) nyHenting.push(liste.refetch());
    if (detaljFeilet) nyHenting.push(detalj.refetch());
    if (produkterFeilet) nyHenting.push(produkter.refetch());
    if (nyHenting.length > 0) {
      setProeverIgjen(true);
      void Promise.allSettled(nyHenting).then(() => setProeverIgjen(false));
    }
  }

  const vist: RoedVariant | null = roed ?? (visHentefeil ? { type: "ingenKontakt" } : null);
  const visesId = ventende ?? valgtId;
  // *Datasett byttes* for rapporten og WAPE-linjen: et bytte pågår, eller
  // lista eller detaljen hentes på nytt etter «Lukk».
  const datasettByttes = ventende !== null || ((listeFeilet || detaljFeilet) && henter);
  // Lista hentes første gang (som produktlisten), eller detaljen for valgt
  // datasett er ikke kommet ennå (rapporten viser da også `Skeleton`). Har
  // hentingen feilet, er linjen tom, og rapporten viser feilen.
  const wapeLaster =
    datasettByttes ||
    liste.isPending ||
    (valgtId !== null && detalj.data === undefined && !detaljFeilet);
  const sammendrag = valgtId === null ? null : (detalj.data?.sammendrag ?? null);
  // *Datasett byttes* for lista: et bytte venter, eller produktene er ikke
  // hentet ennå (også når de hentes på nytt etter «Lukk»).
  // *Datasett byttes*: grafen viser `Skeleton`, ikke produktet fra forrige
  // datasett, til det nye datasettet er hentet.
  const grafProdukt = ventende === null ? hentProdukt : null;
  const listeLaster =
    ventende !== null ||
    liste.isPending ||
    (listeFeilet && henter) ||
    (valgtId !== null && produkter.data === undefined && (!produkter.isError || henter));
  // Graf og tabeller får de samme inputene, så de viser det samme produktet.
  const produktDetalj: DetaljInn = {
    produkt_id: grafProdukt,
    detalj: grafProdukt === null ? undefined : produkt.data,
    feilet: grafProdukt !== null && produkt.isError && produkt.data === undefined,
    laster: grafProdukt === null ? listeLaster : produkt.isPending,
  };

  function rapport() {
    if (vist?.type === "avvist") {
      return (
        <RoedRapport
          overskriftRef={rapportOverskrift}
          onLukk={lukk}
          overskrift={
            <>
              {AVVIST_OVERSKRIFT}{" "}
              <span className="font-normal text-foreground">
                · {antallFeil(vist.rapport.feil.length)}
              </span>
            </>
          }
        >
          <Feilliste meldinger={feilmeldinger} />
        </RoedRapport>
      );
    }
    if (vist?.type === "feilet") {
      return (
        <RoedRapport
          overskriftRef={rapportOverskrift}
          onLukk={lukk}
          overskrift={KJORING_FEILET_OVERSKRIFT}
        >
          {vist.meldinger.map((melding, i) => (
            <p key={i} className="mt-2 text-table">
              {melding}
            </p>
          ))}
        </RoedRapport>
      );
    }
    if (vist?.type === "ingenKontakt") {
      return (
        <RoedRapport overskriftRef={rapportOverskrift} onLukk={lukk} overskrift={INGEN_KONTAKT} />
      );
    }
    // *Datasett byttes*: et bytte pågår, eller lista eller detaljen hentes på nytt.
    if (datasettByttes) {
      return (
        <Valideringsrapport key={`laster-${visesId}`} rapport={null} overskriftRef={rapportOverskrift} />
      );
    }
    if (valgtId === null) return null;
    return (
      <Valideringsrapport
        key={valgtId}
        rapport={detalj.data?.rapport ?? null}
        overskriftRef={rapportOverskrift}
      />
    );
  }

  return (
    <>
      <div
        data-app-rot=""
        inert={kjoerer}
        className="relative mx-auto flex min-h-full w-full max-w-[1280px] flex-1 flex-col"
      >
        {/* Hopplenken (UX-DR23): skjult til den får fokus, da `button-primary`
            øverst til venstre. Målet er produktlisten med `tabindex="-1"`. */}
        <a
          href="#produktliste"
          className="absolute top-2 left-2 z-10 rounded-md bg-primary px-3 py-1.5 font-semibold text-primary-foreground no-underline not-focus:sr-only"
        >
          {HOPP_TIL_PRODUKTLISTEN}
        </a>
        <Topplinje
          datasett={datasett}
          valgtId={visesId}
          onVelg={velg}
          onFil={lastOppFil}
          lastOppRef={lastOppKnapp}
        />
        <main className="flex flex-1 flex-col gap-panel-gap p-panel-padding">
          <h1 className="sr-only">{DASHBORD_OVERSKRIFT}</h1>
          <div data-omraade="rapport">{rapport()}</div>
          <div className="grid grid-cols-1 gap-panel-gap lg:grid-cols-[var(--spacing-sidebar-width-compact)_1fr] xl:grid-cols-[var(--spacing-sidebar-width)_1fr]">
            {/* Fra 1024 px bestemmer høyre kolonne radens høyde (`contain: size`),
                så listen scroller for seg selv i stedet for å gjøre siden
                høyere (beslutningsloggen 2026-12-09). */}
            <div data-omraade="produktliste" className="min-w-0 lg:min-h-60 lg:[contain:size]">
              <Produktliste
                // Nytt datasett: søket og telleren starter på nytt, så første
                // rad, som blir valgt, også er synlig.
                key={valgtId ?? "ingen"}
                produkter={produkter.data ?? null}
                laster={listeLaster}
                valgt={valgtProdukt}
                onVelg={velgProdukt}
              />
            </div>
            <div className="flex min-w-0 flex-col gap-panel-gap">
              <div data-omraade="graf" className="min-w-0">
                <Graf {...produktDetalj} onProevIgjen={() => void produkt.refetch()} />
              </div>
              <div className="grid grid-cols-1 gap-panel-gap lg:grid-cols-2">
                <div data-omraade="scenario" className="min-w-0">
                  <Scenariotabell {...produktDetalj} />
                </div>
                <div data-omraade="backtest" className="min-w-0">
                  <Backtesttabell {...produktDetalj} aapen={detaljerAapen} onAapen={endreDetaljer} />
                </div>
              </div>
              {/* Lukket: ingen luft under tabellene. `id`-en knappen peker til, finnes fortsatt. */}
              <div data-omraade="detaljer" className={detaljerAapen ? "min-w-0" : "hidden"}>
                <Detaljtabell {...produktDetalj} aapen={detaljerAapen} />
              </div>
            </div>
          </div>
        </main>
        <WapeOversikt sammendrag={sammendrag} laster={wapeLaster} />
      </div>
      <Lasteboks aktiv={kjoerer} />
    </>
  );
}
