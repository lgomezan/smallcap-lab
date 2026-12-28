import type { Metadata } from "next";
import Link from "next/link";
import { AuthForm } from "@/components/auth-form";
import { Notice } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Crear cuenta" };

export default async function RegisterPage() {
  const meta = unwrap(await (await serverApi()).GET("/api/v1/meta"));

  return (
    <>
      <h1 className="mb-8 text-3xl">Crea tu cuenta</h1>
      {meta.registration_enabled ? (
        <AuthForm mode="register" />
      ) : (
        <Notice>
          El registro público está cerrado durante el piloto. Pide una cuenta a la persona que
          administra la plataforma.
        </Notice>
      )}
      <p className="mt-8 text-sm text-muted">
        ¿Ya tienes cuenta?{" "}
        <Link href="/login" className="font-medium text-ink underline underline-offset-4">
          Inicia sesión
        </Link>
        .
      </p>
    </>
  );
}
