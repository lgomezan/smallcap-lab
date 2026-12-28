import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { BlockDataset } from "./block-dataset";

const refresh = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh }) }));
const fetchMock = vi.fn<(request: Request) => Promise<Response>>();

beforeEach(() => {
  refresh.mockReset();
  fetchMock.mockReset();
  fetchMock.mockImplementation(async () => new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetchMock);
});

it("blocks with a reason", async () => {
  render(<BlockDataset id="1" blocked={false} />);
  await userEvent.type(screen.getByLabelText("Motivo"), "Precios erróneos");
  await userEvent.click(screen.getByRole("button", { name: "Bloquear estos datos" }));
  await waitFor(() => expect(refresh).toHaveBeenCalled());
  const request = fetchMock.mock.calls[0]![0];
  expect([request.method, await request.json()]).toEqual(["PUT", { reason: "Precios erróneos" }]);
});

it("lifts the block, and says so if it cannot", async () => {
  fetchMock.mockImplementation(async () =>
    Response.json({ error: { message: "Nadie lo ha bloqueado." } }, { status: 404 }),
  );
  render(<BlockDataset id="1" blocked />);
  await userEvent.click(screen.getByRole("button", { name: "Quitar el bloqueo" }));
  expect(await screen.findByText("Nadie lo ha bloqueado.")).toBeTruthy();
  expect(fetchMock.mock.calls[0]![0].method).toBe("DELETE");
  expect(refresh).not.toHaveBeenCalled();
});
