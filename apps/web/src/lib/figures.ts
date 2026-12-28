/** Arithmetic and SYNTHETIC data behind the lesson figures. Nothing here is a real price. */

export type Level = { price: number; shares: number };

export const ORDER_BOOK: { asks: Level[]; bids: Level[] } = {
  asks: [
    { price: 4.05, shares: 300 },
    { price: 4.1, shares: 400 },
    { price: 4.2, shares: 300 },
    { price: 4.35, shares: 600 },
    { price: 4.6, shares: 900 },
  ],
  bids: [
    { price: 3.95, shares: 500 },
    { price: 3.9, shares: 600 },
    { price: 3.8, shares: 800 },
  ],
};

/** Market buy: takes the cheapest shares first and keeps going up. */
export function marketBuy(asks: Level[], shares: number) {
  let left = shares;
  let cost = 0;
  const fills = asks.map((level) => {
    const taken = Math.min(level.shares, left);
    left -= taken;
    cost += taken * level.price;
    return { ...level, taken };
  });
  const filled = shares - left;
  const average = filled ? cost / filled : 0;
  return { fills, cost, average, slippage: average / asks[0]!.price - 1 };
}

export function dilution(before: number, issued: number, owned: number) {
  const after = before + issued;
  return { after, stakeBefore: owned / before, stakeAfter: owned / after, lost: issued / after };
}

export const gainToRecover = (loss: number) => 1 / (1 - loss) - 1;

export type Plan = {
  account: number;
  riskPercent: number;
  entry: number;
  stop: number;
  open: number;
};

/** Whole shares, never more than the account can pay for (no margin). Null if it makes no sense. */
export function positionSize({ account, riskPercent, entry, stop, open }: Plan) {
  const valid = [account, riskPercent, entry, stop, open].every((n) => Number.isFinite(n) && n > 0);
  if (!valid || stop >= entry) return null;
  // The tiny margin absorbs binary rounding: 100 / (5 - 4.9) must give 1000 shares, not 999.
  const byRisk = Math.floor((account * riskPercent) / 100 / (entry - stop) + 1e-6);
  const affordable = Math.floor(account / entry + 1e-6);
  const shares = Math.min(byRisk, affordable);
  const exit = Math.min(stop, open);
  return {
    shares,
    capped: affordable < byRisk,
    invested: shares * entry,
    planned: shares * (entry - stop),
    actual: shares * (entry - exit),
  };
}

export type Bar = { open: number; high: number; low: number; close: number; volume: number };

const bar = ([open, high, low, close, volume]: [number, number, number, number, number]): Bar => ({
  open,
  high,
  low,
  close,
  volume: volume * 1000,
});

export const BARS: Bar[] = (
  [
    [4.9, 5.05, 4.8, 4.95, 180],
    [4.95, 5.2, 4.9, 5.15, 210],
    [5.15, 5.25, 5.0, 5.05, 190],
    [5.05, 5.1, 4.8, 4.85, 230],
    [4.85, 4.95, 4.7, 4.75, 240],
    [4.75, 4.95, 4.72, 4.92, 170],
    [4.92, 5.12, 4.88, 5.08, 160],
    [5.08, 5.22, 5.02, 5.1, 200],
    [5.1, 5.15, 4.9, 4.95, 150],
    [4.95, 5.05, 4.85, 5.0, 170],
    [5.0, 5.18, 4.95, 5.12, 220],
    [5.12, 5.25, 5.05, 5.2, 260],
    [5.3, 6.05, 5.25, 5.95, 940],
    [5.95, 6.1, 5.6, 5.7, 520],
    [5.72, 5.95, 5.55, 5.9, 310],
  ] as [number, number, number, number, number][]
).map(bar);

/** Volume against the mean of the previous sessions, never including the session itself. */
export function relativeVolume(bars: Bar[], index: number, window = 10): number | null {
  if (index < window) return null;
  const previous = bars.slice(index - window, index);
  return bars[index]!.volume / (previous.reduce((sum, b) => sum + b.volume, 0) / window);
}

/** A 1-for-10 reverse split takes effect at the open of the session with this index. */
export const REVERSE_SPLIT = {
  at: 10,
  ratio: 10,
  closes: [
    0.68, 0.66, 0.69, 0.64, 0.61, 0.62, 0.58, 0.55, 0.53, 0.5, 5.0, 4.85, 4.95, 4.7, 4.4, 4.55, 4.3,
    4.35, 4.1, 4.05,
  ],
};

export function adjustedCloses({ at, ratio, closes }: typeof REVERSE_SPLIT): number[] {
  return closes.map((close, index) => (index < at ? close * ratio : close));
}
