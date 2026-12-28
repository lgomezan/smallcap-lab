import type { Metadata } from "next";
import Link from "next/link";
import { cache } from "react";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { TermView } from "@/components/academy/term-view";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";
import { formatDate } from "@/lib/labels";

type Props = PageProps<"/glossary/[slug]">;

const getTerm = cache(async (slug: string) =>
  unwrap(await (await serverApi()).GET("/api/v1/glossary/{slug}", { params: { path: { slug } } })),
);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await getTerm((await params).slug)).content.title };
}

export default async function TermPage({ params }: Props) {
  const term = await getTerm((await params).slug);
  return (
    <>
      <Breadcrumbs items={[{ href: "/glossary", label: "Glosario" }]} />
      <PageHeader title={term.content.title}>{term.content.summary}</PageHeader>
      <TermView
        content={term.content}
        sources={term.sources}
        related={term.related}
        lessons={term.lessons}
      />
      <Link
        href={`/mentor?about=${term.slug}`}
        className="mt-8 inline-flex min-h-11 items-center font-medium underline underline-offset-4"
      >
        Preguntar al mentor sobre este término
      </Link>
      <p className="mt-10 max-w-prose border-t border-line pt-5 text-sm text-muted">
        Versión {term.version}, publicada el {formatDate(term.published_at)}. Texto redactado con
        ayuda de IA a partir de las fuentes citadas y pendiente de revisión por una persona experta.
      </p>
    </>
  );
}
