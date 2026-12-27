import type { Metadata } from "next";
import { cookies } from "next/headers";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "SmallCap Lab", template: "%s · SmallCap Lab" },
  description: "Aprende sobre Small Caps y pon a prueba tus ideas sin arriesgar capital.",
  robots: { index: false, follow: false },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const theme = (await cookies()).get("scl_theme")?.value === "light" ? "light" : "dark";
  return (
    <html lang="es" data-theme={theme}>
      <body>{children}</body>
    </html>
  );
}
