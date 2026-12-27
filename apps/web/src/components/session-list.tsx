"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api/client";
import { attempt } from "@/lib/api/errors";
import type { SessionInfo } from "@/lib/api/types";
import { describeUserAgent, formatDateTime } from "@/lib/labels";
import { Button, FormError, Tag } from "./ui";

export function SessionList({ sessions }: { sessions: SessionInfo[] }) {
  const router = useRouter();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function close(id: string) {
    setBusyId(id);
    setError(null);
    const result = await attempt(
      api.DELETE("/api/v1/me/sessions/{session_id}", { params: { path: { session_id: id } } }),
    );
    setBusyId(null);
    // 404 means it was already closed elsewhere: refreshing shows the true list.
    if (!result.ok && result.status !== 404) setError(result.message);
    router.refresh();
  }

  return (
    <>
      <ul className="divide-y divide-line">
        {sessions.map((session) => {
          const name = describeUserAgent(session.user_agent);
          return (
            <li key={session.id} className="flex flex-wrap items-center justify-between gap-3 py-4">
              <div>
                <p className="font-medium">{name}</p>
                <p className="text-sm text-muted">
                  Última actividad: {formatDateTime(session.last_seen_at)}
                </p>
              </div>
              {session.current ? (
                <Tag>Este dispositivo</Tag>
              ) : (
                <Button
                  variant="secondary"
                  disabled={busyId !== null}
                  onClick={() => close(session.id)}
                  aria-label={`Cerrar la sesión de ${name}`}
                >
                  Cerrar
                </Button>
              )}
            </li>
          );
        })}
      </ul>
      <FormError message={error} />
    </>
  );
}
