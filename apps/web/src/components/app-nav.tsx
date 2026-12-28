"use client";

import {
  BookOpenText,
  ChartCandlestick,
  ClipboardList,
  GraduationCap,
  House,
  MessageCircleQuestionMark,
  Settings,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

type Item = {
  href: string;
  label: string;
  short?: string; // where the whole word does not fit
  icon: LucideIcon;
  adminOnly: boolean;
  inHeader?: boolean; // on mobile, the bar has no room for everything
};

const ITEMS: Item[] = [
  { href: "/app", label: "Inicio", icon: House, adminOnly: false },
  { href: "/academy", label: "Academy", icon: GraduationCap, adminOnly: false },
  { href: "/glossary", label: "Glosario", icon: BookOpenText, adminOnly: false },
  { href: "/market", label: "Mercado", icon: ChartCandlestick, adminOnly: false },
  {
    href: "/strategies",
    label: "Estrategias",
    short: "Lab",
    icon: ClipboardList,
    adminOnly: false,
  },
  { href: "/mentor", label: "Mentor", icon: MessageCircleQuestionMark, adminOnly: false },
  { href: "/settings/profile", label: "Ajustes", icon: Settings, adminOnly: false, inHeader: true },
  { href: "/admin/content", label: "Gestión", icon: ShieldCheck, adminOnly: true },
];

/** Side rail on desktop, bottom bar on mobile. Lists only sections that already exist. */
export function AppNav({ isAdmin }: { isAdmin: boolean }) {
  const pathname = usePathname();
  return (
    <nav
      aria-label="Principal"
      className="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-surface lg:static lg:border-0 lg:bg-transparent"
    >
      <ul className="flex lg:flex-col lg:gap-1">
        {ITEMS.filter((item) => isAdmin || !item.adminOnly).map(
          ({ href, label, short, inHeader, icon: Icon }) => {
            const active = pathname.startsWith(`/${href.split("/")[1]}`);
            return (
              <li key={href} className={`min-w-0 flex-1 ${inHeader ? "hidden lg:block" : ""}`}>
                <Link
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={`flex min-h-14 flex-col items-center justify-center gap-1 text-[0.6875rem] font-medium max-[22.5rem]:text-[0.625rem] max-[22.5rem]:tracking-tighter lg:min-h-11 lg:flex-row lg:justify-start lg:gap-3 lg:rounded-lg lg:px-3 lg:text-sm ${
                    active ? "text-ink lg:bg-raised" : "text-muted hover:text-ink"
                  }`}
                >
                  <Icon aria-hidden className={`size-5 ${active ? "text-accent" : ""}`} />
                  {short ? (
                    <>
                      <span className="lg:hidden">{short}</span>
                      <span className="hidden lg:inline">{label}</span>
                    </>
                  ) : (
                    label
                  )}
                </Link>
              </li>
            );
          },
        )}
      </ul>
    </nav>
  );
}
