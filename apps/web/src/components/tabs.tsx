"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { marketHref } from "@/lib/market";

type Tab = { href: string; label: string; query?: Record<string, string> };

function Tabs({ label, tabs }: { label: string; tabs: Tab[] }) {
  const pathname = usePathname();
  return (
    <nav aria-label={label} className="mb-8 border-b border-line">
      <ul className="flex flex-wrap gap-x-4 sm:gap-x-6">
        {tabs.map(({ href, label, query = {} }) => {
          const active = pathname === href;
          return (
            <li key={href}>
              <Link
                href={marketHref(href, query)}
                aria-current={active ? "page" : undefined}
                className={`-mb-px flex min-h-11 items-center border-b-2 text-sm font-medium ${
                  active ? "border-accent text-ink" : "border-transparent text-muted hover:text-ink"
                }`}
              >
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

export const AcademyTabs = () => (
  <Tabs
    label="Secciones de Academy"
    tabs={[
      { href: "/academy", label: "Módulos" },
      { href: "/academy/resources", label: "Recursos y referentes" },
    ]}
  />
);

/** The date goes along from one section to the other. */
export const MarketTabs = ({ place }: { place: Record<string, string> }) => (
  <Tabs
    label="Secciones de Mercado"
    tabs={[
      { href: "/market", label: "Empresas", query: place },
      { href: "/market/screener", label: "Screener", query: place },
      { href: "/market/cases", label: "Casos", query: place },
      { href: "/market/filings", label: "Documentos", query: place },
      { href: "/market/quality", label: "Calidad", query: place },
    ]}
  />
);

export const AdminTabs = () => (
  <Tabs
    label="Secciones de Gestión"
    tabs={[
      { href: "/admin/content", label: "Contenido" },
      { href: "/admin/users", label: "Cuentas" },
    ]}
  />
);
