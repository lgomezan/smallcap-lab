import { afterEach, expect, it, vi } from "vitest";
import { forwardedHeaders } from "./config";

afterEach(() => vi.unstubAllEnvs());

const asked = () =>
  new Headers({
    "x-scl-proxy": "inventada",
    "x-scl-client-ip": "9.9.9.9",
    "x-forwarded-for": "1.2.3.4, 10.0.0.1",
    cookie: "a=1",
  });

it("never lets the visitor write the headers that the API believes", () => {
  vi.stubEnv("VERCEL", "");
  vi.stubEnv("SCL_PROXY_SECRET", "");
  const headers = forwardedHeaders(asked());
  expect(headers.get("x-scl-proxy")).toBeNull();
  expect(headers.get("x-scl-client-ip")).toBeNull();
  expect(headers.get("cookie")).toBe("a=1");
});

it("adds the key, and the address only where the host guarantees it", () => {
  vi.stubEnv("SCL_PROXY_SECRET", "clave");
  vi.stubEnv("VERCEL", "1");
  const headers = forwardedHeaders(asked());
  expect(headers.get("x-scl-proxy")).toBe("clave");
  expect(headers.get("x-scl-client-ip")).toBe("1.2.3.4");
});
