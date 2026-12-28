import { PageHeader } from "./ui";

export function NoAccess() {
  return (
    <PageHeader title="No tienes acceso a esta página">
      Esta sección es solo para la administración.
    </PageHeader>
  );
}
