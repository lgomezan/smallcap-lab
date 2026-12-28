"use client";

import { useRouter } from "next/navigation";
import { startTransition } from "react";
import { Button } from "./ui";

export function ErrorPanel({ reset }: { reset: () => void }) {
  const router = useRouter();
  return (
    <div role="alert" className="max-w-md">
      <h1 className="text-2xl">No hemos podido cargar esta página</h1>
      <p className="mt-3 text-muted">
        El servidor no ha devuelto los datos. No se ha perdido nada de lo que tenías guardado.
      </p>
      <Button
        className="mt-6"
        onClick={() =>
          startTransition(() => {
            router.refresh();
            reset();
          })
        }
      >
        Reintentar
      </Button>
    </div>
  );
}
