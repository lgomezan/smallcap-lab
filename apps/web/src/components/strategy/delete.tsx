"use client";

import { ConfirmDelete } from "@/components/confirm-delete";
import { api } from "@/lib/api/client";

export const DeleteStrategy = ({ id }: { id: string }) => (
  <ConfirmDelete
    label="Borrar estrategia"
    confirm="Borrarla con todas sus versiones"
    then="/strategies"
    remove={() =>
      api.DELETE("/api/v1/strategies/{strategy_id}", { params: { path: { strategy_id: id } } })
    }
  />
);
