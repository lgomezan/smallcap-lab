import type { Metadata } from "next";
import Link from "next/link";
import { cache } from "react";
import { Breadcrumbs } from "@/components/academy/breadcrumbs";
import { ResourceView } from "@/components/academy/resource-view";
import { PageHeader } from "@/components/ui";
import { serverApi, unwrap } from "@/lib/api/server";

type Props = PageProps<"/academy/resources/[slug]">;

const getResource = cache(async (slug: string) =>
  unwrap(
    await (
      await serverApi()
    ).GET("/api/v1/academy/resources/{slug}", { params: { path: { slug } } }),
  ),
);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await getResource((await params).slug)).content.title };
}

export default async function ResourcePage({ params }: Props) {
  const { content, sources, lessons } = await getResource((await params).slug);
  return (
    <>
      <Breadcrumbs
        items={[
          { href: "/academy", label: "Academy" },
          { href: "/academy/resources", label: "Recursos y referentes" },
        ]}
      />
      <PageHeader title={content.title}>{content.summary}</PageHeader>
      <ResourceView content={content} sources={sources} />
      {lessons.length > 0 && (
        <section className="mt-9 max-w-prose">
          <h2 className="text-lg">Lecciones relacionadas</h2>
          <ul className="mt-3 divide-y divide-line border-y border-line">
            {lessons.map((lesson) => (
              <li key={lesson.slug}>
                <Link
                  href={`/academy/lesson/${lesson.slug}`}
                  className="flex min-h-12 items-center justify-between gap-4 hover:bg-raised"
                >
                  <span className="underline underline-offset-4">{lesson.title}</span>
                  <span className="text-sm whitespace-nowrap text-muted">
                    {lesson.module_code} · {lesson.minutes} min
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
