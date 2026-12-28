import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { OnboardingForm } from "./onboarding-form";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, refresh: vi.fn() }) }));

const empty = { completed: false, goals: [], locale: "es" as const };
const fetchMock = vi.fn<(request: Request) => Promise<Response>>();

beforeEach(() => {
  push.mockReset();
  fetchMock.mockReset();
  fetchMock.mockImplementation(async () => Response.json({ completed: true }));
  vi.stubGlobal("fetch", fetchMock);
});

it("does not save until the risk notice is confirmed, even when skipping", async () => {
  render(<OnboardingForm initial={empty} />);
  await userEvent.click(screen.getByRole("button", { name: "Omitir preguntas" }));
  expect(screen.getByRole("alert").textContent).toMatch(/aviso de riesgos/);
  expect(fetchMock).not.toHaveBeenCalled();
});

it("sends the chosen answers with the CSRF header", async () => {
  render(<OnboardingForm initial={empty} />);
  await userEvent.click(screen.getByRole("radio", { name: /Empiezo desde cero/ }));
  await userEvent.click(screen.getByRole("checkbox", { name: "Gestionar el riesgo" }));
  await userEvent.selectOptions(screen.getByLabelText("¿Cuánto tiempo tienes?"), "60");
  await userEvent.click(screen.getByRole("checkbox", { name: /He leído/ }));
  await userEvent.click(screen.getByRole("button", { name: "Guardar y continuar" }));
  await waitFor(() => expect(push).toHaveBeenCalledWith("/app"));
  const request = fetchMock.mock.calls[0]![0];
  expect(request.headers.get("x-scl-request")).toBe("1");
  expect(await request.json()).toEqual({
    experience_level: "none",
    goals: ["manage_risk"],
    weekly_minutes: 60,
    locale: "es",
    risk_acknowledged: true,
  });
});

it("shows the server error and keeps the answers", async () => {
  fetchMock.mockImplementation(async () =>
    Response.json({ error: { message: "La base de datos no está disponible." } }, { status: 503 }),
  );
  render(<OnboardingForm initial={empty} />);
  await userEvent.click(screen.getByRole("radio", { name: /Empiezo desde cero/ }));
  await userEvent.click(screen.getByRole("checkbox", { name: /He leído/ }));
  await userEvent.click(screen.getByRole("button", { name: "Guardar y continuar" }));
  expect((await screen.findByText(/base de datos no está disponible/)).textContent).toBeTruthy();
  expect(screen.getByRole<HTMLInputElement>("radio", { name: /Empiezo desde cero/ }).checked).toBe(
    true,
  );
  expect(push).not.toHaveBeenCalled();
});
