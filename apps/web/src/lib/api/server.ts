import "server-only";

import type { paths } from "@scl/contracts";
import createClient from "openapi-fetch";
import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { cache } from "react";
import { apiInternalUrl, proxyHeaders } from "./config";
import type { User } from "./types";

/** Per-request API client that forwards only this visitor's cookies. */
export async function serverApi() {
  const cookie = (await cookies()).toString();
  return createClient<paths>({
    baseUrl: apiInternalUrl(),
    headers: { cookie, ...proxyHeaders() },
    fetch: (request) => fetch(request, { cache: "no-store", signal: AbortSignal.timeout(10_000) }),
  });
}

/** Returns the data. Expired sessions go to the login page and wrong addresses to the 404 page. */
export function unwrap<T>(result: { data?: T; response: Response }): T {
  if (result.response.status === 401) redirect("/login?motivo=sesion");
  if ([404, 422].includes(result.response.status)) notFound();
  if (result.data === undefined) throw new Error(`API respondió ${result.response.status}`);
  return result.data;
}

export type Visitor =
  { state: "signed-in"; user: User } | { state: "anonymous" } | { state: "unavailable" };

export const getVisitor = cache(async (): Promise<Visitor> => {
  const api = await serverApi();
  try {
    const { data, response } = await api.GET("/api/v1/me");
    if (data) return { state: "signed-in", user: data };
    return { state: response.status === 401 ? "anonymous" : "unavailable" };
  } catch {
    return { state: "unavailable" };
  }
});
