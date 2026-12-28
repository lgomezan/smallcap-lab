import { CircleAlert, Info } from "lucide-react";
import type { ComponentProps, ReactNode } from "react";

const BUTTON = {
  primary: "bg-accent text-accent-ink hover:opacity-90",
  secondary: "border border-line-strong text-ink hover:bg-raised",
} as const;

export function buttonClass(variant: keyof typeof BUTTON = "primary"): string {
  return `inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-5 text-sm font-semibold transition-colors disabled:opacity-60 ${BUTTON[variant]}`;
}

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ComponentProps<"button"> & { variant?: keyof typeof BUTTON }) {
  return <button type="button" className={`${buttonClass(variant)} ${className}`} {...props} />;
}

export function Card({ className = "", ...props }: ComponentProps<"section">) {
  return (
    <section
      className={`rounded-xl border border-line bg-surface p-5 sm:p-6 ${className}`}
      {...props}
    />
  );
}

export function Tag({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex rounded-md border border-line px-2 py-0.5 text-xs font-medium whitespace-nowrap text-muted">
      {children}
    </span>
  );
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-8 max-w-2xl">
      <h1 className="text-3xl sm:text-4xl">{title}</h1>
      {children && <p className="mt-3 text-muted">{children}</p>}
    </header>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="flex gap-3 rounded-lg bg-accent-soft p-4 text-sm">
      <Info aria-hidden className="mt-0.5 size-4 shrink-0 text-accent" />
      <div>{children}</div>
    </div>
  );
}

/** Stays mounted so that screen readers announce the error when it appears. */
export function FormError({ message }: { message: string | null }) {
  return (
    <div role="alert">
      {message && (
        <p className="flex gap-3 rounded-lg bg-danger-soft p-4 text-sm text-danger">
          <CircleAlert aria-hidden className="mt-0.5 size-4 shrink-0" />
          {message}
        </p>
      )}
    </div>
  );
}

export function TextField({
  label,
  hint,
  id,
  ...props
}: ComponentProps<"input"> & { label: string; id: string; hint?: string }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <input
        id={id}
        aria-describedby={hint ? `${id}-hint` : undefined}
        className="min-h-11 w-full rounded-lg border border-line-strong bg-surface px-3"
        {...props}
      />
      {hint && (
        <p id={`${id}-hint`} className="mt-1.5 text-sm text-muted">
          {hint}
        </p>
      )}
    </div>
  );
}
