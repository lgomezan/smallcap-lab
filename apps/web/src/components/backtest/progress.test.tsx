import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import type { Backtest } from "@/lib/api/types";
import { Progress } from "./progress";

const refresh = vi.fn();
const answer = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh, push: vi.fn() }) }));
vi.mock("@/lib/api/client", () => ({ api: { GET: () => answer(), POST: () => answer() } }));

const run = (changes: Partial<Backtest>) =>
  ({ id: "1", status: "queued", sessions_done: 0, sessions_total: null, ...changes }) as Backtest;
const ok = (data: Backtest) => Promise.resolve({ data, response: new Response() });

const later = (time: number) => act(() => vi.advanceTimersByTimeAsync(time));

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  refresh.mockReset();
});

test("dice lo que dice el servidor: en cola, por dónde va y cuándo ha terminado", async () => {
  vi.useFakeTimers();
  render(<Progress run={run({})} />);
  expect(screen.getByRole("status").textContent).toBe("En cola");

  answer.mockReturnValue(ok(run({ status: "running", sessions_done: 40, sessions_total: 90 })));
  await later(1100);
  expect(screen.getByRole("status").textContent).toBe("Haciendo las cuentas");
  expect(screen.getByText(/Sesión 40 de 90\. No hay cifras hasta que termine\./)).toBeTruthy();
  expect(refresh).not.toHaveBeenCalled();

  answer.mockReturnValue(ok(run({ status: "failed" })));
  await later(1100);
  expect(refresh).toHaveBeenCalledOnce();
  await later(5000);
  expect(refresh, "ya no pregunta más").toHaveBeenCalledOnce();
});

test("si el servidor no contesta lo dice y sigue preguntando", async () => {
  vi.useFakeTimers();
  render(<Progress run={run({ status: "running" })} />);
  answer.mockImplementationOnce(() => Promise.reject(new Error("sin red")));
  await later(1100);
  expect(screen.getByRole("alert").textContent).toContain("No hemos podido conectar");
  answer.mockReturnValue(ok(run({ status: "running", sessions_done: 1, sessions_total: 2 })));
  await later(1100);
  expect(screen.getByRole("alert").textContent).toBe("");
});
