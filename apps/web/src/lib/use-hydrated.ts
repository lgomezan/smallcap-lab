import { useSyncExternalStore } from "react";

const subscribe = () => () => {};

/**
 * False until React controls the page. Buttons and controlled fields stay disabled until then:
 * React ignores whatever was chosen before, and the form would send something else.
 */
export function useHydrated(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
}
