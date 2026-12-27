import type { paths } from "@scl/contracts";
import createClient from "openapi-fetch";

/** Browser client. The custom header is the API's CSRF check. */
export const api = createClient<paths>({
  baseUrl: typeof window === "undefined" ? undefined : window.location.origin,
  headers: { "X-SCL-Request": "1" },
  fetch: (request) => globalThis.fetch(request),
});
