import type { Metadata } from "next";
import Link from "next/link";
import { buttonClass, Card, Notice, PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDateTime } from "@/lib/labels";

export const metadata: Metadata = { title: "Estrategias" };

export default async function StrategiesPage() {
  const api = await serverApi();
  const [mine, offered] = await Promise.all([
    api.GET("/api/v1/strategies"),
    api.GET("/api/v1/strategies/templates"),
  ]);
  const strategies = unwrap(mine);
  return (
    <>
      <PageHeader title="Estrategias">
        Convierte una idea en reglas exactas, sin dejar nada por definir. Solo las ves tú.
      </PageHeader>
      <div className="space-y-8">
        <Notice>
          Un backtest dice qué habría pasado con unas reglas y unos datos. Por ahora los datos son
          inventados, y ninguna estrategia se ha demostrado rentable.
        </Notice>
        <section aria-labelledby="mias">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
            <h2 id="mias" className="text-xl">
              Mis estrategias
            </h2>
            <Link href="/strategies/new" className={buttonClass()}>
              Empezar de cero
            </Link>
          </div>
          {strategies.length === 0 ? (
            <p className="text-sm text-muted">
              Todavía no tienes ninguna. Puedes empezar de cero o desde un ejemplo.
            </p>
          ) : (
            <ul className="divide-y divide-line border-y border-line">
              {strategies.map((one) => (
                <li key={one.id}>
                  <Link href={`/strategies/${one.id}`} className="group block py-4">
                    <span className="font-medium break-words underline-offset-4 group-hover:underline">
                      {one.title}
                    </span>
                    <span className="mt-1 line-clamp-2 text-sm break-words text-muted">
                      {one.hypothesis}
                    </span>
                    <span className="mt-1 block text-sm text-muted">
                      Versión {one.versions} · {formatDateTime(one.updated_at)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section aria-labelledby="ejemplos">
          <h2 id="ejemplos" className="text-xl">
            Ejemplos para aprender
          </h2>
          <p className="mt-2 mb-4 max-w-prose text-sm text-muted">
            Enseñan a escribir reglas. No son recomendaciones ni están probados.
          </p>
          <div className="grid items-start gap-5 md:grid-cols-2">
            {unwrap(offered).map(({ id, limitations, rules }) => (
              <Card key={id}>
                <h3 className="text-lg">{rules.metadata.title}</h3>
                <p className="mt-2 text-sm">{rules.metadata.hypothesis}</p>
                <p className="mt-4 text-sm font-medium">Por qué puede fallar</p>
                <ul className="mt-1 mb-5 list-disc space-y-1 pl-5 text-sm text-muted">
                  {limitations.map((limitation) => (
                    <li key={limitation}>{limitation}</li>
                  ))}
                </ul>
                <Link href={`/strategies/new?plantilla=${id}`} className={buttonClass("secondary")}>
                  Usar este ejemplo<span className="sr-only">: {rules.metadata.title}</span>
                </Link>
              </Card>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
