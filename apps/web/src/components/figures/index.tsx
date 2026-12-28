import type { ComponentType } from "react";
import type { FigureName } from "@/lib/api/types";
import { Candles } from "./candles";
import { Dilution } from "./dilution";
import { Drawdown } from "./drawdown";
import { OrderBook } from "./order-book";
import { PositionSize } from "./position-size";
import { Split } from "./split";

const FIGURES: Record<FigureName, ComponentType> = {
  order_book: OrderBook,
  dilution: Dilution,
  candles: Candles,
  split: Split,
  drawdown: Drawdown,
  position_size: PositionSize,
};

export function LessonFigure({ name }: { name: FigureName }) {
  const Component = FIGURES[name];
  return <Component />;
}
