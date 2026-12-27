export const NETWORK_ERROR =
  "No hemos podido conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo.";
const GENERIC_ERROR = "Algo ha fallado en el servidor. Inténtalo de nuevo en unos minutos.";

/** Reads the message of the API error envelope; never shows raw technical output. */
export function errorMessage(error: unknown): string {
  if (typeof error === "object" && error !== null && "error" in error) {
    const body = (error as { error: unknown }).error;
    if (typeof body === "object" && body !== null && "message" in body) {
      const { message } = body as { message: unknown };
      if (typeof message === "string" && message) return message;
    }
  }
  return GENERIC_ERROR;
}

type Outcome<T> =
  { ok: true; data: T | undefined } | { ok: false; status: number; message: string };

/** Turns an openapi-fetch call into a result that forms can render without try/catch. */
export async function attempt<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<Outcome<T>> {
  try {
    const { data, error, response } = await call;
    if (response.ok) return { ok: true, data };
    return { ok: false, status: response.status, message: errorMessage(error) };
  } catch {
    return { ok: false, status: 0, message: NETWORK_ERROR };
  }
}
