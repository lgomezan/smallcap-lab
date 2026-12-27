import { describe, expect, it } from "vitest";
import { attempt, errorMessage, NETWORK_ERROR } from "./errors";

describe("errorMessage", () => {
  it("uses the API message", () => {
    expect(errorMessage({ error: { code: "X", message: "Mensaje claro" } })).toBe("Mensaje claro");
  });
  it.each([undefined, null, "<html>502</html>", { error: "boom" }, { error: { message: 3 } }])(
    "hides unexpected bodies (%s)",
    (body) => {
      expect(errorMessage(body)).toMatch(/Algo ha fallado en el servidor/);
    },
  );
});

describe("attempt", () => {
  it("reports a network failure instead of throwing", async () => {
    const result = await attempt(Promise.reject(new TypeError("fetch failed")));
    expect(result).toEqual({ ok: false, status: 0, message: NETWORK_ERROR });
  });
  it("treats an empty 204 as success", async () => {
    const result = await attempt(
      Promise.resolve({ response: new Response(null, { status: 204 }) }),
    );
    expect(result.ok).toBe(true);
  });
});
