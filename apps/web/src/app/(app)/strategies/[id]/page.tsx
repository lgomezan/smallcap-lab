import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { DeleteStrategy } from "@/components/strategy/delete";
import { Checks, RuleChanges, RuleLines } from "@/components/strategy/rules";
import { buttonClass, Card, Notice, Tag } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDateTime } from "@/lib/labels";
import { textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Estrategia" };

export default async function StrategyPage({
  params,
  searchParams,
}: PageProps<"/strategies/[id]">) {
  const [{ id }, search] = await Promise.all([params, searchParams]);
  const api = await serverApi();
  const strategy = unwrap(
    await api.GET("/api/v1/strategies/{strategy_id}", { params: { path: { strategy_id: id } } }),
  );
  const asked = textParam(search, "version");
  const number = asked ? Number(asked) : strategy.versions;
  if (!strategy.history.some((v) => v.number === number)) notFound();
  const path = { strategy_id: id, number };
  const [version, changes] = await Promise.all([
    number === strategy.versions
      ? strategy.version
      : api
          .GET("/api/v1/strategies/{strategy_id}/versions/{number}", { params: { path } })
          .then(unwrap),
    number > 1
      ? api
          .GET("/api/v1/strategies/{strategy_id}/changes", {
            params: { path: { strategy_id: id }, query: { before: number - 1, after: number } },
          })
          .then(unwrap)
      : null,
  ]);
  const { origin } = strategy;

  return (
    <>
      <Breadcrumbs items={[{ href: "/strategies", label: "Estrategias" }]} />
      <header className="mb-6">
        <h1 className="text-3xl break-words sm:text-4xl">{version.definition.metadata.title}</h1>
        <p className="mt-3 flex flex-wrap gap-2">
          <Tag>
            Versión {number} de {strategy.versions}
          </Tag>
          <Tag>Sin probar</Tag>
        </p>
        {origin.kind === "template" && (
          <p className="mt-3 text-sm text-muted">Empezó a partir de un ejemplo.</p>
        )}
        {origin.kind === "idea" && (
          <p className="mt-3 text-sm text-muted">
            Alguna regla salió de leer la hipótesis, y la añadiste tú.
          </p>
        )}
        {origin.case_id && (
          <p className="mt-3 text-sm">
            <Link href={`/market/cases/${origin.case_id}`} className="underline underline-offset-4">
              Ver el caso del que sale
            </Link>
          </p>
        )}
        {origin.copied_from && (
          <p className="mt-3 text-sm">
            <Link
              href={`/strategies/${origin.copied_from}?version=${origin.copied_version}`}
              className="underline underline-offset-4"
            >
              Ver la estrategia copiada
            </Link>
          </p>
        )}
      </header>
      <div className="space-y-5">
        <Notice>
          Las reglas están guardadas, pero los backtests todavía no están disponibles. No se sabe si
          esta estrategia funciona.
        </Notice>
        <Checks checks={version.checks} />
        <div className="flex flex-wrap gap-3">
          {number === strategy.versions && (
            <Link href={`/strategies/${id}/edit`} className={buttonClass()}>
              Crear versión nueva
            </Link>
          )}
          <Link
            href={`/strategies/new?copia=${id}&version=${number}`}
            className={buttonClass("secondary")}
          >
            Duplicar
          </Link>
          <a
            href={`/api/v1/strategies/${id}/versions/${number}`}
            download={`estrategia-${id.slice(0, 8)}-v${number}.json`}
            className={buttonClass("secondary")}
          >
            Descargar
          </a>
        </div>
        <Card>
          <h2 className="mb-4 text-xl">Reglas</h2>
          <RuleLines lines={version.lines} />
          <p className="mt-5 text-sm text-muted">
            Huella de las reglas:{" "}
            <span className="font-mono" title={version.sha256}>
              {version.sha256.slice(0, 16)}…
            </span>
          </p>
        </Card>
        {changes && (
          <Card>
            <h2 className="mb-1 text-xl">Cambios desde la versión {number - 1}</h2>
            <p className="mb-4 text-sm break-words text-muted">Motivo: {version.reason}</p>
            <RuleChanges changes={changes} />
          </Card>
        )}
        {strategy.versions > 1 && (
          <Card>
            <h2 className="mb-3 text-xl">Versiones</h2>
            <ul className="divide-y divide-line border-y border-line text-sm">
              {strategy.history.map((one) => (
                <li key={one.number}>
                  <Link
                    href={`/strategies/${id}?version=${one.number}`}
                    aria-current={one.number === number ? "true" : undefined}
                    className="block py-3 underline-offset-4 hover:underline"
                  >
                    <span className={one.number === number ? "font-medium" : ""}>
                      Versión {one.number}
                    </span>
                    <span className="text-muted">
                      {" "}
                      · {formatDateTime(one.created_at)} · {one.reason}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        )}
        <DeleteStrategy id={id} />
      </div>
    </>
  );
}
