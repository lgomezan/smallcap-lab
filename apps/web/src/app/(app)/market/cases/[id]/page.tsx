import { CalendarClock } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { Choices } from "@/components/choices";
import { DatasetWarning } from "@/components/market/as-of";
import { KnownFacts } from "@/components/market/known";
import { PriceChart } from "@/components/market/price-chart";
import { Timeline } from "@/components/market/timeline";
import { Notebook } from "@/components/research/notebook";
import { Advance, DeleteCase } from "@/components/research/replay";
import { buttonClass, Card, FormError, Notice, Tag } from "@/components/ui";
import { errorMessage } from "@/lib/api/errors";
import { serverApi, unwrap } from "@/lib/api/server";
import type { PriceBasis, ResearchCase, ResearchNote } from "@/lib/api/types";
import {
  formatDate,
  formatDateTime,
  formatNewYork,
  LISTING_LABELS,
  PRICE_BASIS,
} from "@/lib/labels";
import { marketDay, marketHref, monthsBefore, readBasis, splitMarks } from "@/lib/market";

export const metadata: Metadata = { title: "Caso" };

export default async function CasePage({ params, searchParams }: PageProps<"/market/cases/[id]">) {
  const [{ id }, search] = await Promise.all([params, searchParams]);
  const api = await serverApi();
  const path = { params: { path: { case_id: id } } };
  const [found, listed] = await Promise.all([
    api.GET("/api/v1/research/cases/{case_id}", path),
    api.GET("/api/v1/research/cases/{case_id}/notes", path),
  ]);
  const one = unwrap(found);
  const notes = unwrap(listed);
  const day = marketDay(one.as_of);

  return (
    <>
      <Breadcrumbs items={[{ href: "/market/cases", label: "Casos" }]} />
      <header className="mb-6">
        <h1 className="text-3xl break-words sm:text-4xl">{one.title}</h1>
        <p className="mt-3 flex flex-wrap gap-2">
          {one.dataset.label && <Tag>{one.dataset.label}</Tag>}
          <Tag>Empezó el {formatDate(marketDay(one.started_as_of))}</Tag>
        </p>
        {one.run && (
          <p className="mt-3 text-sm">
            Sale de la búsqueda{" "}
            <Link
              href={`/market/screener/runs/${one.run.id}`}
              className="underline underline-offset-4"
            >
              {one.run.name}
            </Link>
          </p>
        )}
      </header>
      <div className="space-y-5">
        <DatasetWarning
          dataset={{ synthetic: one.dataset.synthetic, universe_complete: one.universe_complete }}
        />
        <section
          aria-label="Avance del caso"
          className="rounded-xl border border-line bg-surface p-4 sm:p-5"
        >
          <p className="flex items-start gap-3">
            <CalendarClock aria-hidden className="mt-0.5 size-5 shrink-0 text-accent" />
            <span role="status">
              Has visto hasta el <strong data-testid="as-of">{formatNewYork(one.as_of)}</strong>.
            </span>
          </p>
          <p className="mt-2 text-sm text-muted">
            Lo siguiente no está en esta página: se pide al pulsar. No se puede volver atrás.
          </p>
          <Advance id={id} asOf={one.as_of} canAdvance={one.can_advance} />
        </section>
        <Market one={one} day={day} basis={readBasis(search)} />
        <Card>
          <h2 className="text-xl">Cuaderno</h2>
          <p className="mt-2 max-w-prose text-sm text-muted">
            Cada vez que guardas se crea una versión con la sesión hasta la que habías visto. Las
            anteriores no se pueden cambiar, así que siempre sabrás qué pensabas antes del
            desenlace. La ficha normal sí deja mirar fechas posteriores: eso no queda apuntado.
          </p>
          <Notebook id={id} note={one.note ?? null} />
          <History notes={notes} />
          {notes.length > 0 && (
            <a
              href={`/api/v1/research/cases/${id}/notes.md`}
              download
              className={`${buttonClass("secondary")} mt-6`}
            >
              Descargar estas notas
            </a>
          )}
        </Card>
        <Card>
          <h2 className="text-lg">Convertirlo en reglas</h2>
          <p className="mt-2 mb-4 max-w-prose text-sm text-muted">
            Una estrategia parte de tu hipótesis y define exactamente cuándo comprar y vender.
          </p>
          <Link href={`/strategies/new?caso=${id}`} className={buttonClass("secondary")}>
            Crear estrategia
          </Link>
        </Card>
        <DeleteCase id={id} />
      </div>
    </>
  );
}

async function Market({ one, day, basis }: { one: ResearchCase; day: string; basis: PriceBasis }) {
  const api = await serverApi();
  const path = { instrument_id: one.instrument_id };
  const query = { snapshot_id: one.dataset.snapshot_id, as_of: one.as_of };
  const [found, prices, events] = await Promise.all([
    api.GET("/api/v1/market/instruments/{instrument_id}", { params: { path, query } }),
    api.GET("/api/v1/market/instruments/{instrument_id}/bars", {
      params: {
        path,
        query: { ...query, from: monthsBefore(day, 6), to: day, price_basis: basis },
      },
    }),
    api.GET("/api/v1/market/instruments/{instrument_id}/timeline", {
      params: { path, query: { ...query, limit: 100 } },
    }),
  ]);
  const failed = [found, prices, events].find((r) => [409, 503].includes(r.response.status));
  if (failed) return <FormError message={errorMessage(failed.error)} />;
  const profile = unwrap(found);
  const bars = unwrap(prices);
  const { symbol, name, status } = profile.instrument;
  return (
    <>
      <section aria-labelledby="precios" className="pt-5">
        <h2 id="precios" className="text-xl">
          <span className="mr-2 font-mono text-accent">{symbol}</span>
          {name}
        </h2>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <Choices
            label="Precio"
            options={(Object.keys(PRICE_BASIS) as PriceBasis[]).map((key) => ({
              label: PRICE_BASIS[key].label,
              active: key === basis,
              href: marketHref(`/market/cases/${one.id}`, { precio: PRICE_BASIS[key].param }),
            }))}
          />
          {status !== "listed" && <Tag>{LISTING_LABELS[status]}</Tag>}
        </div>
        <p className="mt-3 mb-4 max-w-prose text-sm text-muted">{PRICE_BASIS[basis].text}</p>
        {bars.bars.length > 0 ? (
          <PriceChart
            key={`${one.as_of} ${basis}`}
            title={`${symbol} · 6 meses · ${PRICE_BASIS[basis].label.toLowerCase()}`}
            label={one.dataset.label}
            data={{ bars: bars.bars, absences: bars.absences, price_basis: bars.price_basis }}
            marks={splitMarks(profile.actions, bars.bars)}
          />
        ) : (
          <Notice>No hay ningún precio en los últimos seis meses.</Notice>
        )}
      </section>
      <div className="grid items-start gap-5 pt-5 lg:grid-cols-2">
        <Card>
          <KnownFacts profile={profile} day={day} />
        </Card>
        <Card>
          <Timeline timeline={unwrap(events)} day={day} />
        </Card>
      </div>
    </>
  );
}

function History({ notes }: { notes: ResearchNote[] }) {
  if (notes.length === 0) return null;
  return (
    <section aria-labelledby="versiones" className="mt-8">
      <h3 id="versiones" className="font-medium">
        Versiones guardadas
      </h3>
      <ul className="mt-2 divide-y divide-line border-y border-line">
        {notes.map((note) => (
          <li key={note.revision}>
            <details>
              <summary className="cursor-pointer py-3 text-sm">
                Versión {note.revision}, viendo hasta el {formatDate(marketDay(note.as_of))}
                <span className="text-muted"> · guardada {formatDateTime(note.created_at)}</span>
              </summary>
              <dl className="space-y-3 pb-4 text-sm break-words whitespace-pre-wrap">
                {[
                  ["Hipótesis", note.hypothesis],
                  ...note.against.map((text, i) => [`Escenario contrario ${i + 1}`, text]),
                  ["Observaciones", note.observations],
                ].map(
                  ([label, text]) =>
                    text && (
                      <div key={label}>
                        <dt className="text-muted">{label}</dt>
                        <dd>{text}</dd>
                      </div>
                    ),
                )}
              </dl>
            </details>
          </li>
        ))}
      </ul>
    </section>
  );
}
