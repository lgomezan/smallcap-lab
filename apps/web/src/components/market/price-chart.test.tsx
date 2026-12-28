import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeAll, expect, it, vi } from "vitest";
import { PriceChart } from "./price-chart";

beforeAll(() => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
});

const bar = (session_date: string, open: number, close: number) => ({
  session_date,
  open: String(open),
  high: String(Math.max(open, close) + 0.1),
  low: String(Math.min(open, close) - 0.1),
  close: String(close),
  volume: 1000,
});

const data = {
  price_basis: "raw" as const,
  bars: [bar("2022-04-28", 1, 1.2), bar("2022-04-29", 1.2, 1), bar("2022-05-02", 10, 11)],
  absences: [
    {
      first_session: "2022-05-03",
      last_session: "2022-05-04",
      sessions: 2,
      reason: "unknown" as const,
    },
  ],
};
const marks = [{ day: "2022-05-02", label: "Reverse split: 10 → 1" }];

const reading = (label: string) =>
  within(screen.getByText(label, { selector: "dt" }).parentElement!).getByRole("definition")
    .textContent;

it("empieza en la última sesión visible y no compara a través del split", () => {
  render(<PriceChart title="DM08" label="SINTÉTICO/DEMO" data={data} marks={marks} />);
  expect(screen.getByText("SINTÉTICO/DEMO")).toBeTruthy();
  expect(reading("Cierre")).toBe("11,00");
  expect(reading("Cambio al cierre")).toBe("No comparable");
  fireEvent.change(screen.getByRole("slider"), { target: { value: "2" } });
  expect(reading("Cierre")).toBe("1,00");
  expect(reading("Cambio al cierre")).toBe("-16,7 %");
});

it("enseña los huecos y sus motivos sin inventar precios", () => {
  const { container } = render(<PriceChart title="DM08" label={null} data={data} marks={marks} />);
  expect(container.querySelectorAll("[data-gap=unknown]")).toHaveLength(1);
  expect(screen.getByText(/motivo desconocido/)).toBeTruthy();
  expect(container.querySelectorAll("tbody tr")).toHaveLength(3);
});
