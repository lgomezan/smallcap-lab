/**
 * Full page load, on purpose: used whenever the identity changes, so no private page of the
 * previous session survives in the client-side router cache.
 */
export function leaveTo(path: "/app" | "/login" | "/login?motivo=sesion" | "/onboarding"): void {
  window.location.assign(path);
}
