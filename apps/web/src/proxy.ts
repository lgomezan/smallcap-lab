import { NextResponse, type NextRequest } from "next/server";
import { apiInternalUrl } from "@/lib/api/config";

/** Same-origin API: the browser only talks to the web app, so no CORS is ever needed. */
export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  return NextResponse.rewrite(new URL(pathname + search, apiInternalUrl()));
}

export const config = { matcher: "/api/:path*" };
