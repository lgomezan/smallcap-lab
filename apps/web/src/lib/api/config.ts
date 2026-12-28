/** Read at runtime (not at build time), so one build can point at different environments. */
export function apiInternalUrl(): string {
  return process.env.SCL_API_INTERNAL_URL ?? "http://127.0.0.1:8000";
}

/** Proves to the API that this server is asking. It never reaches the browser. */
export function proxyHeaders(): Record<string, string> {
  const secret = process.env.SCL_PROXY_SECRET;
  return secret ? { "x-scl-proxy": secret } : {};
}

/** What the browser asked for, with our headers and never with its own version of them. */
export function forwardedHeaders(incoming: Headers): Headers {
  const headers = new Headers(incoming);
  headers.delete("x-scl-proxy");
  headers.delete("x-scl-client-ip");
  for (const [name, value] of Object.entries(proxyHeaders())) headers.set(name, value);
  // Vercel writes this header itself and discards what the visitor sends. Others may not.
  const address = process.env.VERCEL && incoming.get("x-forwarded-for")?.split(",")[0]?.trim();
  if (address) headers.set("x-scl-client-ip", address);
  return headers;
}
