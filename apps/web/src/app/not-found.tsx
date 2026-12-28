import Link from "next/link";
import { buttonClass } from "@/components/ui";

export default function NotFound() {
  return (
    <main className="grid min-h-dvh place-items-center p-6">
      <div className="max-w-md">
        <h1 className="text-2xl">Esta página no existe</h1>
        <p className="mt-3 text-muted">
          Puede que el enlace sea antiguo o que la sección todavía no esté construida.
        </p>
        <Link href="/app" className={`${buttonClass()} mt-6`}>
          Ir al inicio
        </Link>
      </div>
    </main>
  );
}
