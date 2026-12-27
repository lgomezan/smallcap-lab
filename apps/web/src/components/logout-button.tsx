"use client";

import { LogOut } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";

export function LogoutButton() {
  const [state, setState] = useState<"idle" | "busy" | "failed">("idle");

  async function logout() {
    setState("busy");
    const result = await attempt(api.POST("/api/v1/auth/logout"));
    // Full navigation: drops every cached private page from memory.
    if (result.ok) leaveTo("/login");
    else setState("failed");
  }

  return (
    <>
      <button
        type="button"
        onClick={logout}
        disabled={state === "busy"}
        className="inline-flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-medium text-muted hover:bg-raised hover:text-ink"
      >
        <LogOut aria-hidden className="size-4" />
        <span className="sr-only sm:not-sr-only">Cerrar sesión</span>
      </button>
      <span role="alert" className="text-sm text-danger">
        {state === "failed" && "No se ha podido cerrar la sesión. Inténtalo de nuevo."}
      </span>
    </>
  );
}
