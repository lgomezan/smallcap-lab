"use client";

import { SunMoon } from "lucide-react";

export function ThemeToggle() {
  function toggle() {
    const root = document.documentElement;
    const theme = root.dataset.theme === "light" ? "dark" : "light";
    root.dataset.theme = theme;
    document.cookie = `scl_theme=${theme}; path=/; max-age=31536000; samesite=lax`;
  }
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label="Cambiar entre tema claro y oscuro"
      className="grid size-11 place-items-center rounded-lg text-muted hover:bg-raised hover:text-ink"
    >
      <SunMoon aria-hidden className="size-5" />
    </button>
  );
}
