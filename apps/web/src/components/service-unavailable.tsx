import { buttonClass } from "./ui";

export function ServiceUnavailable() {
  return (
    <main className="grid min-h-dvh place-items-center p-6">
      <div className="max-w-md">
        <h1 className="text-2xl">El servidor no responde</h1>
        <p className="mt-3 text-muted">
          La web funciona, pero no puede hablar con la API o con la base de datos. Tus datos no se
          han modificado.
        </p>
        <a href="/app" className={`${buttonClass()} mt-6`}>
          Reintentar
        </a>
      </div>
    </main>
  );
}
