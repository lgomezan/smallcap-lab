import Link from "next/link";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

const COMPONENTS: Components = {
  // The page title is the only h1, so headings inside the text start at h2.
  h1: ({ children }) => <h2>{children}</h2>,
  h3: ({ children }) => <h2>{children}</h2>,
  h4: ({ children }) => <h3>{children}</h3>,
  a: ({ href = "", children }) =>
    href.startsWith("/") ? (
      <Link href={href}>{children}</Link>
    ) : (
      <a href={href} rel="noreferrer">
        {children}
      </a>
    ),
  table: ({ children }) => (
    <div tabIndex={0} role="region" aria-label="Tabla" className="overflow-x-auto">
      <table>{children}</table>
    </div>
  ),
};

/** Raw HTML is shown as text, never interpreted, and remote images are not loaded. */
export function Markdown({ children }: { children: string }) {
  return (
    <div className="prose">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={COMPONENTS}
        disallowedElements={["img"]}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
