import { NextResponse, type NextRequest } from "next/server";
import { apiInternalUrl, forwardedHeaders } from "@/lib/api/config";
import { contentSecurityPolicy } from "@/lib/csp";

/**
 * API calls are forwarded: the browser only talks to the web app, so no CORS is ever needed.
 * Pages get a policy that runs only the scripts signed with this response's nonce.
 */
export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  if (pathname.startsWith("/api/"))
    return NextResponse.rewrite(new URL(pathname + search, apiInternalUrl()), {
      request: { headers: forwardedHeaders(request.headers) },
    });

  const policy = contentSecurityPolicy(
    Buffer.from(crypto.randomUUID()).toString("base64"),
    process.env.NODE_ENV === "development",
  );
  const headers = new Headers(request.headers);
  headers.set("Content-Security-Policy", policy); // Next.js reads the nonce from here
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", policy);
  return response;
}

export const config = { matcher: "/((?!_next/static|_next/image|favicon.ico).*)" };
