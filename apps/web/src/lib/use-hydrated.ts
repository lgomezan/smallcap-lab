import { useSyncExternalStore } from "react";

const subscribe = () => () => {};

/** False until React controls the page, so forms cannot be submitted natively too early. */
export function useHydrated(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
}
