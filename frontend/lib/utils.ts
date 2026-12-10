import { createCn } from "cn/config";

// Typografirollene fra DESIGN.md (`text-table` osv. i globals.css) er
// skriftstørrelser. Uten denne listen tror `cn` at de er farger, og en
// `text-table` på en lenkeknapp fjerner `text-primary` fra varianten
// (Story 6.8: aksentfargen på `button-link`).
export const cn = createCn({
  extend: {
    classGroups: {
      "font-size": [{ text: ["title", "panel-heading", "body", "table", "label", "caption"] }],
    },
  },
});
