import { describe, expect, it } from "vitest";
import { describeForm, describeItems, endOfDay } from "./filings";

describe("documents of the SEC", () => {
  it("ends the day in New York, in summer and in winter", () => {
    expect(endOfDay("2022-07-01")).toBe("2022-07-01T23:59:59-04:00");
    expect(endOfDay("2022-01-03")).toBe("2022-01-03T23:59:59-05:00");
    expect(endOfDay("2022-03-13")).toBe("2022-03-13T23:59:59-04:00"); // the clock changes
    expect(endOfDay("2022-11-06")).toBe("2022-11-06T23:59:59-05:00");
  });

  it("explains what it knows and does not guess the rest", () => {
    expect(describeForm("10-K/A")).toBe("Informe anual (corregido)");
    expect(describeForm("XYZ")).toBeNull();
    expect(describeItems("3.01,9.01,5")).toEqual([
      "Aviso de exclusión o de incumplir las normas de la bolsa (3.01)",
      "Documentos adjuntos (9.01)",
      "Apartado 5",
    ]);
    expect(describeItems("")).toEqual([]);
  });
});
