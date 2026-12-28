"use client";

import { ErrorPanel } from "@/components/error-panel";

export default function RootError({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="grid min-h-dvh place-items-center p-6">
      <ErrorPanel reset={reset} />
    </main>
  );
}
