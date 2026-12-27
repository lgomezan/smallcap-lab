"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError, TextField } from "./ui";

const COPY = {
  login: { submit: "Iniciar sesión", busy: "Entrando…" },
  register: { submit: "Crear cuenta", busy: "Creando cuenta…" },
} as const;

export function AuthForm({ mode }: { mode: keyof typeof COPY }) {
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = { email: String(form.get("email")), password: String(form.get("password")) };
    setBusy(true);
    setError(null);
    const result = await attempt(
      mode === "login"
        ? api.POST("/api/v1/auth/login", { body })
        : api.POST("/api/v1/auth/register", { body }),
    );
    if (result.ok) {
      leaveTo(mode === "login" ? "/app" : "/onboarding");
      return;
    }
    setBusy(false);
    setError(result.message);
  }

  return (
    // method="post" guarantees a password can never end up in the URL.
    <form method="post" onSubmit={submit} className="space-y-5">
      <TextField
        id="email"
        name="email"
        type="email"
        label="Correo"
        autoComplete="email"
        required
      />
      <TextField
        id="password"
        name="password"
        type="password"
        label="Contraseña"
        required
        maxLength={128}
        minLength={mode === "register" ? 12 : undefined}
        autoComplete={mode === "login" ? "current-password" : "new-password"}
        hint={
          mode === "register" ? "Mínimo 12 caracteres. Una frase larga funciona bien." : undefined
        }
      />
      <FormError message={error} />
      <Button type="submit" disabled={busy || !hydrated} className="w-full">
        {busy ? COPY[mode].busy : COPY[mode].submit}
      </Button>
    </form>
  );
}
