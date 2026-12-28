"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { buttonClass } from "./ui";

const EVERY_MS = 10_000;
const TRIES = 12;

/** On a free host the API sleeps when nobody uses it: this page tries again until it wakes up. */
export function ServiceUnavailable() {
  const router = useRouter();
  const [tries, setTries] = useState(0);
  const waiting = tries < TRIES;
  useEffect(() => {
    if (!waiting) return;
    const timer = setTimeout(() => {
      setTries((n) => n + 1);
      router.refresh();
    }, EVERY_MS);
    return () => clearTimeout(timer);
  }, [tries, waiting, router]);

  return (
    <main className="grid min-h-dvh place-items-center p-6">
      <div className="max-w-md">
        <h1 className="text-2xl">El servidor no responde</h1>
        <p className="mt-3 text-muted">
          La web funciona, pero no puede hablar con la API o con la base de datos. Tus datos no se
          han modificado.
        </p>
        <p role="status" className="mt-3 text-muted">
          {waiting
            ? "Si nadie la ha usado en un rato, puede tardar un minuto o dos en arrancar. Esta página lo sigue intentando sola."
            : "Sigue sin responder después de dos minutos. Avisa a quien administra la aplicación."}
        </p>
        {/* A full load, not a link: the whole page has to be asked for again. */}
        <a href="/app" className={`${buttonClass()} mt-6`}>
          Reintentar
        </a>
      </div>
    </main>
  );
}
