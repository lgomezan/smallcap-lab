import path from "node:path";
import type { NextConfig } from "next";

const securityHeaders = [
  // The Content-Security-Policy needs a new nonce per page: see src/proxy.ts
  { key: "Strict-Transport-Security", value: "max-age=31536000" }, // ignored without HTTPS
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
];

const config: NextConfig = {
  poweredByHeader: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
  devIndicators: false,
  // Without this, `next dev` refuses to serve its scripts to the Codespaces address.
  allowedDevOrigins: process.env.SCL_DEV_ORIGIN ? [process.env.SCL_DEV_ORIGIN] : [],
  turbopack: { root: path.join(import.meta.dirname, "../..") },
  headers: async () => [{ source: "/:path*", headers: securityHeaders }],
};

export default config;
