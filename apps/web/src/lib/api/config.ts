/** Read at runtime (not at build time), so one build can point at different environments. */
export function apiInternalUrl(): string {
  return process.env.SCL_API_INTERNAL_URL ?? "http://127.0.0.1:8000";
}
