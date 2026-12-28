import "server-only";

import { chooseDay, textParam } from "../market";
import { serverApi, unwrap } from "./server";
import type { Dataset, Moment } from "./types";

export type MarketContext = {
  datasets: Dataset[];
  dataset: Dataset;
  moment: Moment;
  /** The day in the address was outside the data. */
  moved: boolean;
  /** Goes with every question: what to ask and at what moment. */
  query: { snapshot_id: string; as_of: string };
};

/** The newest version of each source that passed the quality rules. */
function usable(datasets: Dataset[]): Dataset[] {
  const newest = new Map<string, Dataset>();
  for (const dataset of datasets)
    if (dataset.verdict !== "blocked") newest.set(dataset.source_id, dataset);
  // Those with a proven universe first: they are the ones that mislead least.
  return [...newest.values()].sort(
    (a, b) => Number(b.universe_complete) - Number(a.universe_complete),
  );
}

/** Null when there are no data to show. */
export async function marketContext(
  params: Record<string, string | string[] | undefined>,
): Promise<MarketContext | null> {
  const api = await serverApi();
  const datasets = usable(unwrap(await api.GET("/api/v1/datasets")));
  const wanted = textParam(params, "datos");
  const dataset = datasets.find((d) => d.source_id === wanted) ?? datasets[0];
  if (!dataset) return null;
  const { day, moved } = chooseDay(
    textParam(params, "fecha"),
    dataset.first_session,
    dataset.last_session,
  );
  const moment = unwrap(
    await api.GET("/api/v1/market/moments/{day}", { params: { path: { day } } }),
  );
  return {
    datasets,
    dataset,
    moment,
    moved,
    query: { snapshot_id: dataset.snapshot_id, as_of: moment.as_of },
  };
}
