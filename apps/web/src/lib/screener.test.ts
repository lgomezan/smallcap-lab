import { describe, expect, it } from "vitest";
import { marketDay, marketHref } from "./market";
import { columns, describeCriterion, formQuery, readForm } from "./screener";

const read = (address: string) => {
  const params: Record<string, string[]> = {};
  for (const [name, value] of new URLSearchParams(address)) (params[name] ??= []).push(value);
  return readForm(
    Object.fromEntries(Object.entries(params).map(([k, v]) => [k, v.length > 1 ? v : v[0]])),
  );
};

describe("formulario del screener", () => {
  it("sin nada elegido, acciones ordinarias y las dos bolsas", () => {
    const { definition, errors } = read("");
    expect(definition.instrument_types).toEqual(["common_stock"]);
    expect(definition.exchanges).toEqual(["NASDAQ", "NYSE"]);
    expect([definition.criteria, errors]).toEqual([[], []]);
  });

  it("pasa a las unidades de la API sin restos de coma flotante", () => {
    const { definition } = read("cambio5_min=-7&cambio5_max=0.7&cap_max=0.3&precio_min=1,5");
    expect(definition.criteria).toEqual([
      { field: "price", minimum: 1.5, maximum: null },
      { field: "change_5", minimum: -0.07, maximum: 0.007 },
      { field: "market_cap", minimum: null, maximum: 300000 },
    ]);
  });

  it("explica lo que no entiende y no lo pregunta", () => {
    const { definition, errors, typed } = read("precio_min=5&precio_max=1&rvol_min=mucho&orden=x");
    expect(errors).toHaveLength(2);
    expect(definition.criteria).toEqual([]);
    expect(definition.order_by).toBeNull();
    expect(typed.rvol_min).toBe("mucho");
  });

  it("vuelve a la misma pregunta desde su dirección", () => {
    const { definition } = read(
      "tipo=adr&tipo=etf&bolsa=NYSE&combinar=alguna&sin=recent_split&orden=rvol&sentido=asc" +
        "&cambio1_min=-33.3&dolares_min=1.25",
    );
    const again = marketHref("", formQuery(definition));
    expect(read(again.slice(1)).definition).toEqual(definition);
  });

  it("describe cada límite", () => {
    expect(describeCriterion({ field: "price", minimum: "1", maximum: "5" })).toBe(
      "Precio de cierre: de 1,00 a 5,00",
    );
    expect(describeCriterion({ field: "change_1", minimum: "0", maximum: null })).toBe(
      "Cambio en 1 sesión: 0,0 % o más",
    );
    expect(describeCriterion({ field: "relative_volume_20", maximum: "2" })).toBe(
      "Volumen relativo: 2,00× o menos",
    );
  });

  it("enseña siempre lo que se ha pedido", () => {
    const { definition } = read("max50_min=0&orden=cambio20");
    const shown = columns(definition as Parameters<typeof columns>[0]);
    expect(shown).toContain("from_high_50");
    expect(shown).toContain("change_20");
    expect(shown).not.toContain("change_5");
  });
});

it("el día es el de Nueva York", () => {
  expect(marketDay("2022-03-16T02:00:00Z")).toBe("2022-03-15");
});
