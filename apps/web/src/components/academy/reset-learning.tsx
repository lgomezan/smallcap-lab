"use client";

import { ConfirmDelete } from "@/components/confirm-delete";
import { api } from "@/lib/api/client";

export const ResetLearning = () => (
  <ConfirmDelete
    label="Reiniciar mi aprendizaje"
    confirm="Borrar mi avance y empezar de cero"
    then="/app"
    remove={() => api.DELETE("/api/v1/me/progress")}
  />
);
