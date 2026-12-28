"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import { leaveTo } from "@/lib/leave";
import { useHydrated } from "@/lib/use-hydrated";
import { Button, FormError, TextField } from "./ui";

export function PasswordForm() {
  const router = useRouter();
  const hydrated = useHydrated();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    setBusy(true);
    setError(null);
    setSaved(false);
    const result = await attempt(
      api.PUT("/api/v1/me/password", {
        body: {
          current_password: String(values.get("current")),
          new_password: String(values.get("new")),
        },
      }),
    );
    setBusy(false);
    if (result.ok) {
      form.reset();
      setSaved(true);
      router.refresh();
    } else if (result.status === 401) leaveTo("/login?motivo=sesion");
    else setError(result.message);
  }

  return (
    <form method="post" onSubmit={submit} className="space-y-5">
      <TextField
        id="current-password"
        name="current"
        type="password"
        label="Contraseña actual"
        autoComplete="current-password"
        required
        maxLength={128}
      />
      <TextField
        id="new-password"
        name="new"
        type="password"
        label="Contraseña nueva"
        autoComplete="new-password"
        required
        minLength={12}
        maxLength={128}
        hint="Mínimo 12 caracteres. Una frase larga funciona bien."
      />
      <FormError message={error} />
      <Button type="submit" variant="secondary" disabled={busy || !hydrated}>
        {busy ? "Cambiando…" : "Cambiar contraseña"}
      </Button>
      <p role="status" className="text-sm">
        {saved && "Contraseña cambiada."}
      </p>
    </form>
  );
}
