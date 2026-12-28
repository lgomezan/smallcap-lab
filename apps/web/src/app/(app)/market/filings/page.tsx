import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { MarketTabs } from "@/components/tabs";
import { buttonClass, Notice, PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import type { Filing, Issuer } from "@/lib/api/types";
import { describeForm, describeItems, endOfDay, FIRST_FILINGS, FORMS } from "@/lib/filings";
import { formatDate, formatDateTime, formatNewYork } from "@/lib/labels";
import { chooseDay, marketDay, marketHref, textParam } from "@/lib/market";

export const metadata: Metadata = { title: "Documentos de la SEC" };

const PAGE_SIZE = 30;
const PATH = "/market/filings";
const box = "min-h-11 w-full rounded-lg border border-line-strong bg-bg px-3";
const named = ({ cik, name_today, former_names }: Issuer) =>
  [name_today, former_names && `antes ${former_names}`, `CIK ${Number(cik)}`]
    .filter(Boolean)
    .join(", ");

export default async function FilingsPage({ searchParams }: PageProps<"/market/filings">) {
  const params = await searchParams;
  const api = await serverApi();
  const issuers = unwrap(await api.GET("/api/v1/sec/issuers"));
  const today = marketDay(new Date().toISOString());
  const { day, moved } = chooseDay(textParam(params, "fecha"), FIRST_FILINGS, today);
  const header = (
    <>
      <PageHeader title="Documentos de la SEC">
        Elige una empresa y un día, y verás qué documentos suyos eran ya públicos.
      </PageHeader>
      <MarketTabs
        place={{ datos: textParam(params, "datos"), fecha: textParam(params, "fecha") }}
      />
    </>
  );
  const [first] = issuers;
  if (!first)
    return (
      <>
        {header}
        <Notice>
          Todavía no se ha descargado ninguna empresa. Quien administra la aplicación puede hacerlo
          con un comando, explicado en el archivo README.
        </Notice>
      </>
    );

  const asked = textParam(params, "cik");
  const issuer = issuers.find((one) => one.cik === asked) ?? first;
  const wanted = textParam(params, "tipo");
  const form = FORMS.has(wanted) ? wanted : "";
  const requested = Number(textParam(params, "pagina"));
  const page = Number.isInteger(requested) && requested >= 1 && requested <= 1000 ? requested : 1;
  const { items, total, timing, updated_at } = unwrap(
    await api.GET("/api/v1/sec/issuers/{cik}/filings", {
      params: {
        path: { cik: issuer.cik },
        query: {
          as_of: endOfDay(day),
          form: form || undefined,
          limit: PAGE_SIZE,
          offset: (page - 1) * PAGE_SIZE,
        },
      },
    }),
  );
  const pageHref = (number: number) =>
    marketHref(PATH, {
      datos: textParam(params, "datos"),
      cik: issuer.cik,
      fecha: day,
      tipo: form,
      pagina: number > 1 ? String(number) : undefined,
    });
  const link = "inline-flex min-h-11 items-center font-medium underline underline-offset-4";

  return (
    <>
      {header}
      <div className="space-y-5">
        <Notice>
          <strong>Documentos reales y públicos.</strong> No tienen relación con las empresas ni los
          precios inventados del resto de Mercado. Que un documento aparezca aquí no es una
          recomendación.
        </Notice>
        <Form
          action={PATH}
          className="flex flex-wrap items-end gap-3 rounded-xl border border-line bg-surface p-4 sm:p-5"
        >
          <input type="hidden" name="datos" value={textParam(params, "datos")} />
          <div className="min-w-0 flex-1 basis-full">
            <label htmlFor="cik" className="mb-1.5 block text-sm font-medium">
              Empresa
            </label>
            <select key={issuer.cik} id="cik" name="cik" defaultValue={issuer.cik} className={box}>
              {issuers.map((one) => (
                <option key={one.cik} value={one.cik}>
                  {named(one)}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="fecha" className="mb-1.5 block text-sm font-medium">
              Fecha
            </label>
            <input
              key={day}
              id="fecha"
              name="fecha"
              type="date"
              min={FIRST_FILINGS}
              max={today}
              defaultValue={day}
              className={box}
            />
          </div>
          <div className="min-w-0 flex-1 basis-56">
            <label htmlFor="tipo" className="mb-1.5 block text-sm font-medium">
              Tipo de documento
            </label>
            <select key={form} id="tipo" name="tipo" defaultValue={form} className={box}>
              <option value="">Todos</option>
              {[...FORMS].map(([code, name]) => (
                <option key={code} value={code}>
                  {code}: {name}
                </option>
              ))}
            </select>
          </div>
          <button type="submit" className={buttonClass("secondary")}>
            Ver documentos
          </button>
        </Form>
        <p className="text-sm text-muted">
          Los nombres son los que la SEC da hoy. En la fecha elegida pudo llamarse de otra forma.
        </p>
        {moved && (
          <p role="status" className="text-sm">
            La fecha pedida no es válida o está fuera de lo posible, así que se muestra la más
            cercana.
          </p>
        )}
      </div>

      <section aria-labelledby="documentos" className="mt-10">
        <h2 id="documentos" className="text-xl">
          Públicos al acabar el {formatDate(day)}
        </h2>
        <p role="status" className="mt-2 text-sm text-muted">
          {total} {total === 1 ? "documento" : "documentos"}, del más reciente al más antiguo.
        </p>
        {items.length === 0 ? (
          <p className="mt-6">
            {total > 0
              ? "No hay nada en esta página."
              : "Esta empresa no tenía ningún documento público de ese tipo en esa fecha."}
          </p>
        ) : (
          <ul className="mt-4 divide-y divide-line border-y border-line">
            {items.map((filing) => (
              <li key={filing.accession} className="py-4">
                <Document filing={filing} />
              </li>
            ))}
          </ul>
        )}
        {(page > 1 || total > page * PAGE_SIZE) && (
          <nav aria-label="Páginas" className="mt-4 flex justify-between text-sm">
            {page > 1 ? (
              <Link href={pageHref(page - 1)} className={link}>
                Más recientes
              </Link>
            ) : (
              <span />
            )}
            {total > page * PAGE_SIZE && (
              <Link href={pageHref(page + 1)} className={link}>
                Más antiguos
              </Link>
            )}
          </nav>
        )}
      </section>

      <div className="mt-10 max-w-prose space-y-2 text-sm text-muted">
        <p>{timing}</p>
        <p>
          Fuente: SEC EDGAR. Lista descargada el {formatDateTime(updated_at)}: lo posterior no está.
        </p>
      </div>
    </>
  );
}

function Document({ filing }: { filing: Filing }) {
  const name = describeForm(filing.form);
  const sections = describeItems(filing.items);
  return (
    <>
      <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="font-mono font-medium text-accent">{filing.form}</span>
        {name && <span className="font-medium">{name}</span>}
        <a
          href={filing.document_url ?? filing.index_url}
          target="_blank"
          rel="noreferrer"
          aria-label={`Abrir en la SEC el documento ${filing.form} del ${formatDate(filing.filed_on)}`}
          className="text-sm underline underline-offset-4"
        >
          Abrir en la SEC
        </a>
      </p>
      {sections.length > 0 && <p className="mt-1 text-sm">{sections.join(" · ")}</p>}
      <p className="mt-1 text-sm text-muted">
        Presentado el {formatDate(filing.filed_on)}
        {filing.period_end && `, sobre el periodo que acaba el ${formatDate(filing.period_end)}`}.
        Se cuenta como público desde el {formatNewYork(filing.available_at)}.
      </p>
    </>
  );
}
