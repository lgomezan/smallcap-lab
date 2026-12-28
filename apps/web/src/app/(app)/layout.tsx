import { Settings } from "lucide-react";
import Link from "next/link";
import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { AppNav } from "@/components/app-nav";
import { Brand } from "@/components/brand";
import { LogoutButton } from "@/components/logout-button";
import { ServiceUnavailable } from "@/components/service-unavailable";
import { ThemeToggle } from "@/components/theme-toggle";
import { Tag } from "@/components/ui";
import { getVisitor } from "@/lib/api/server";
import { ROLE_LABELS } from "@/lib/labels";

export default async function AppLayout({ children }: { children: ReactNode }) {
  const visitor = await getVisitor();
  if (visitor.state === "unavailable") return <ServiceUnavailable />;
  if (visitor.state === "anonymous") redirect("/login?motivo=sesion");
  const { user } = visitor;

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <a
        href="#contenido"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-20 focus:rounded-lg focus:bg-accent focus:px-4 focus:py-3 focus:text-accent-ink"
      >
        Saltar al contenido
      </a>
      <div className="lg:sticky lg:top-0 lg:h-dvh lg:border-r lg:border-line lg:bg-surface lg:p-4">
        <Link href="/app" className="mb-8 hidden px-3 py-2 lg:inline-block">
          <Brand />
        </Link>
        <AppNav isAdmin={user.role === "admin"} />
      </div>
      <div className="pb-20 lg:pb-0">
        <header className="flex min-h-16 items-center gap-2 border-b border-line px-4 sm:px-8">
          <Link href="/app" className="mr-auto lg:hidden">
            <Brand />
          </Link>
          <span className="mr-auto hidden lg:block">
            <Tag>Sin datos de mercado reales</Tag>
          </span>
          <span className="hidden max-w-64 truncate text-sm md:block" title={user.email}>
            {user.email}
          </span>
          <span className="hidden md:block">
            <Tag>{ROLE_LABELS[user.role]}</Tag>
          </span>
          <Link
            href="/settings/profile"
            aria-label="Ajustes"
            className="inline-flex size-11 items-center justify-center rounded-lg text-muted hover:bg-raised hover:text-ink lg:hidden"
          >
            <Settings aria-hidden className="size-4" />
          </Link>
          <ThemeToggle />
          <LogoutButton />
        </header>
        <main
          id="contenido"
          tabIndex={-1}
          className="outline-none mx-auto max-w-5xl px-4 py-8 sm:px-8 sm:py-12"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
