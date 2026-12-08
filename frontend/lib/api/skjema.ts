// Håndskrevet zod-kopi av Pydantic-skjemaene i backend (AD-9).
// Kilder: backend/src/prognos/api/skjema.py, api/helse.py og domene/typer.py.
// `z.strictObject` gjør at et felt som er lagt til eller har fått nytt navn i
// backend, får kontrakttesten til å feile.
import { z } from "zod";

// --- Literal-verdier fra domene/typer.py -------------------------------------

export const Feilkode = z.enum([
  "tegnkoding",
  "skilletegn",
  "mangler_kolonne",
  "ingen_datarader",
  "tom_celle",
  "antall_felt",
  "maaned_format",
  "antall_ugyldig",
  "duplikat",
  "fil_for_stor",
]);
export const Skallkode = z.enum([
  "kjoring",
  "tidsavbrudd",
  "opptatt",
  "ugyldig_forespoersel",
  "uventet",
]);
export const Rapportkode = z.enum([...Feilkode.options, ...Skallkode.options]);
export const Historikknivaa = z.enum(["ingen", "sesongnaiv", "ets"]);
export const Prognosemodell = z.enum(["sesongnaiv", "ets"]);
export const BacktestNivaa = z.enum(["ingen", "sesongnaiv", "begge"]);
export const Dommer = z.enum([
  "kan_ikke_sammenlignes",
  "ets_slaar",
  "ets_taper",
  "lik",
]);

export type Feilkode = z.infer<typeof Feilkode>;
export type Skallkode = z.infer<typeof Skallkode>;
export type Rapportkode = z.infer<typeof Rapportkode>;
export type Historikknivaa = z.infer<typeof Historikknivaa>;
export type Prognosemodell = z.infer<typeof Prognosemodell>;
export type BacktestNivaa = z.infer<typeof BacktestNivaa>;
export type Dommer = z.infer<typeof Dommer>;

// --- Valideringsrapporten ------------------------------------------------------

export const RapportFeil = z.strictObject({
  kode: Rapportkode,
  melding: z.string(),
  rader: z.array(z.int()),
});

export const Advarsel = z.strictObject({
  produkt_id: z.string(),
  maaneder: z.array(z.string()),
  melding: z.string(),
});

export const PerNivaa = z.strictObject({
  ingen: z.int(),
  sesongnaiv: z.int(),
  ets: z.int(),
});

export const Valideringsrapport = z.strictObject({
  status: z.enum(["godkjent", "avvist", "feilet"]),
  feil: z.array(RapportFeil),
  advarsler: z.array(Advarsel),
  antall_produkter: z.int(),
  per_nivaa: PerNivaa,
  antall_kort_historikk: z.int(),
});

export const ModellVerdier = z.strictObject({
  sesongnaiv: z.number().nullable(),
  ets: z.number().nullable(),
});

export const Sammendrag = z.strictObject({
  total_wape: ModellVerdier,
  total_dekning: ModellVerdier,
  n: z.int(),
  m: z.int(),
});

export type RapportFeil = z.infer<typeof RapportFeil>;
export type Advarsel = z.infer<typeof Advarsel>;
export type PerNivaa = z.infer<typeof PerNivaa>;
export type Valideringsrapport = z.infer<typeof Valideringsrapport>;
export type ModellVerdier = z.infer<typeof ModellVerdier>;
export type Sammendrag = z.infer<typeof Sammendrag>;

// --- Helse og opplasting -------------------------------------------------------

export const HelseSvar = z.strictObject({ status: z.literal("ok") });

/** `201` fra `POST /api/datasets`. */
export const OpplastingSvar = z.strictObject({
  datasett_id: z.int(),
  rapport: Valideringsrapport,
});

/** `400`, `409`, `413`, `422` og `500` fra `POST /api/datasets`. */
export const RapportSvar = z.strictObject({ rapport: Valideringsrapport });

/** Feilsvar fra GET-rutene, for eksempel 404. */
export const DetaljSvar = z.strictObject({ detail: z.string() });

export type HelseSvar = z.infer<typeof HelseSvar>;
export type OpplastingSvar = z.infer<typeof OpplastingSvar>;
export type RapportSvar = z.infer<typeof RapportSvar>;
export type DetaljSvar = z.infer<typeof DetaljSvar>;

// --- Lesing --------------------------------------------------------------------

const datasettFelt = {
  id: z.int(),
  filnavn: z.string(),
  // UTC med `Z` og mikrosekunder, for eksempel 2026-11-13T08:42:00.123456Z.
  opplastet: z.iso.datetime(),
};

export const DatasettElement = z.strictObject(datasettFelt);
export const DatasettListe = z.array(DatasettElement);

export const DatasettSvar = z.strictObject({
  ...datasettFelt,
  skilletegn: z.string(),
  siste_maaned: z.string(),
  rapport: Valideringsrapport,
  sammendrag: Sammendrag,
});

export const ProduktElement = z.strictObject({
  produkt_id: z.string(),
  historikknivaa: Historikknivaa,
  backtest_nivaa: BacktestNivaa,
  liste_wape: z.number().nullable(),
  flagg_kort_historikk: z.boolean(),
  flagg_ets_taper: z.boolean(),
  rang: z.int(),
});
export const ProduktListe = z.array(ProduktElement);

export const HistorikkPunkt = z.strictObject({
  maaned: z.string(),
  antall: z.int(),
  utfylt: z.boolean(),
});

export const PrognosePunkt = z.strictObject({
  maaned: z.string(),
  p10: z.int(),
  p50: z.int(),
  p90: z.int(),
});

export const Scenariototal = z.strictObject({
  p10: z.int(),
  p50: z.int(),
  p90: z.int(),
});

export const BacktestMetrikk = z.strictObject({
  antall_punkt: z.int(),
  sum_faktisk: z.int(),
  sum_avvik: z.int(),
  wape: z.number().nullable(),
  antall_treff: z.int(),
  dekning: z.number(),
});

export const BacktestPunkt = z.strictObject({
  maaned: z.string(),
  opprinnelse: z.string(),
  faktisk: z.int(),
  p10: z.int(),
  p50: z.int(),
  p90: z.int(),
  avvik: z.int(),
  i_spenn: z.boolean(),
});

export const ModellBacktest = z.strictObject({
  metrikk: BacktestMetrikk,
  punkter: z.array(BacktestPunkt),
});

export const Backtest = z.strictObject({
  sesongnaiv: ModellBacktest.nullable(),
  ets: ModellBacktest.nullable(),
});

export const ProduktDetaljSvar = z.strictObject({
  produkt_id: z.string(),
  historikklengde: z.int(),
  historikknivaa: Historikknivaa,
  prognosemodell: Prognosemodell.nullable(),
  backtest_nivaa: BacktestNivaa,
  dommer: Dommer.nullable(),
  flagg_kort_historikk: z.boolean(),
  flagg_ets_taper: z.boolean(),
  historikk: z.array(HistorikkPunkt),
  prognose: z.array(PrognosePunkt),
  scenariototal: Scenariototal.nullable(),
  backtest: Backtest,
});

export type DatasettElement = z.infer<typeof DatasettElement>;
export type DatasettSvar = z.infer<typeof DatasettSvar>;
export type ProduktElement = z.infer<typeof ProduktElement>;
export type HistorikkPunkt = z.infer<typeof HistorikkPunkt>;
export type PrognosePunkt = z.infer<typeof PrognosePunkt>;
export type Scenariototal = z.infer<typeof Scenariototal>;
export type BacktestMetrikk = z.infer<typeof BacktestMetrikk>;
export type BacktestPunkt = z.infer<typeof BacktestPunkt>;
export type ModellBacktest = z.infer<typeof ModellBacktest>;
export type Backtest = z.infer<typeof Backtest>;
export type ProduktDetaljSvar = z.infer<typeof ProduktDetaljSvar>;
