import { expect, test } from "@playwright/test";

// Story 3.5: en fil på 10 MB + 1 byte skal nå backend gjennom proxyen og gi
// 413 med meldingen om filstørrelse, ikke en avkortet kropp og 400.
test("for stor fil gjennom proxyen gir 413 med meldingen ordrett", async ({ request }) => {
  const grense = 10 * 1024 * 1024;
  const overskrift = Buffer.from("produkt_id,maaned,antall\n", "utf8");
  const fyll = Buffer.alloc(grense + 1 - overskrift.length, "x");
  const fil = Buffer.concat([overskrift, fyll]);
  expect(fil.length).toBe(grense + 1);

  const svar = await request.post("http://127.0.0.1:3000/api/datasets", {
    multipart: { fil: { name: "stor.csv", mimeType: "text/csv", buffer: fil } },
  });

  expect(svar.status()).toBe(413);
  expect(await svar.json()).toEqual({
    rapport: {
      status: "avvist",
      feil: [
        {
          kode: "fil_for_stor",
          melding:
            "Filen er større enn 10 MB. Fjern kolonner eller rader du ikke trenger, og prøv igjen.",
          rader: [],
        },
      ],
      advarsler: [],
      antall_produkter: 0,
      per_nivaa: { ingen: 0, sesongnaiv: 0, ets: 0 },
      antall_kort_historikk: 0,
    },
  });
});

// En gyldig CSV på nøyaktig grensen skal gå uavkortet gjennom proxyen (11 MB).
// Fyllet deles på 120 produkter, så ingen celle passerer feltgrensen i `csv`.
test("gyldig CSV på nøyaktig 10 MB gjennom proxyen gir 201 godkjent", async ({ request }) => {
  const grense = 10 * 1024 * 1024;
  const overskrift = "produkt_id,maaned,antall,fyll\n";
  const produkter = 120;
  const rader = Array.from(
    { length: produkter },
    (_, i) => `P-${String(i).padStart(3, "0")},2025-01,${i},`,
  );
  const fast =
    Buffer.byteLength(overskrift) + rader.reduce((sum, r) => sum + r.length + 1, 0);
  const fyll = Math.floor((grense - fast) / produkter);
  const rest = (grense - fast) % produkter;
  const tekst =
    overskrift +
    rader.map((r, i) => r + "x".repeat(fyll + (i < rest ? 1 : 0)) + "\n").join("");
  const fil = Buffer.from(tekst, "utf8");
  expect(fil.length).toBe(grense);

  const svar = await request.post("http://127.0.0.1:3000/api/datasets", {
    multipart: { fil: { name: "grensen.csv", mimeType: "text/csv", buffer: fil } },
  });

  expect(svar.status()).toBe(201);
  const kropp = await svar.json();
  expect(kropp.rapport.status).toBe("godkjent");
  expect(kropp.rapport.antall_produkter).toBe(produkter);
});
