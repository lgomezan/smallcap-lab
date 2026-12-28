import type { Metadata } from "next";
import Link from "next/link";
import { AuthForm } from "@/components/auth-form";
import { Notice } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

export const metadata: Metadata = { title: "Iniciar sesión" };

export default async function LoginPage({ searchParams }: PageProps<"/login">) {
  const meta = unwrap(await (await serverApi()).GET("/api/v1/meta"));
  const expired = (await searchParams).motivo === "sesion";

  return (
    <>
      <h1 className="mb-8 text-3xl">Inicia sesión</h1>
      {expired && (
        <div className="mb-6">
          <Notice>Necesitas iniciar sesión para ver esa página.</Notice>
        </div>
      )}
      <AuthForm mode="login" />
      <p className="mt-8 text-sm text-muted">
        {meta.registration_enabled ? (
          <>
            ¿No tienes cuenta?{" "}
            <Link href="/register" className="font-medium text-ink underline underline-offset-4">
              Crea una
            </Link>
            .
          </>
        ) : (
          "El registro público está cerrado: las cuentas las crea la persona que administra la plataforma."
        )}
      </p>
      <p className="mt-3 text-sm text-muted">
        ¿Has olvidado la contraseña? Todavía no hay recuperación por correo; pide a quien administra
        la plataforma que la restablezca.
      </p>
    </>
  );
}
