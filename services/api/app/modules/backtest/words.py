"""Codes of the engine, in words."""

from app.modules.backtest.engine import Reason

REASONS = {
    Reason.NO_SLOT: "sin sitio en la cartera",
    Reason.NOT_ENOUGH_CASH: "sin dinero suficiente",
    Reason.TOO_EXPENSIVE: "una acción ya supera el máximo por posición",
    Reason.TOO_VOLATILE: "demasiado volátil para el riesgo elegido",
    Reason.TOO_ILLIQUID: "volumen demasiado bajo",
    Reason.VOLUME_UNKNOWN: "volumen desconocido",
    Reason.VOLATILITY_UNKNOWN: "volatilidad desconocida",
    Reason.NO_PRICE: "nadie negoció ese día",
    Reason.SUSPENDED: "suspendida",
    Reason.DELISTED: "excluida de la bolsa",
    Reason.NOTHING_LEFT: "sin acciones tras un split inverso",
    Reason.END_OF_PERIOD: "fin del periodo",
}

CLOSED_BY = {
    "sale": "Vendida",
    "split": "Un split inverso no dejó ninguna acción",
    "delisting": "Dejó de cotizar",
    "delisting_nothing": "Dejó de cotizar. Supuesto: no se cobró nada",
    "delisting_last_price": "Dejó de cotizar. Supuesto: se cobró el último precio",
}

MOVES = {
    "buy": "Compra",
    "sell": "Venta",
    "dividend": "Dividendo",
    "split": "Split",
    "delisting": "Pago por la exclusión",
    "delisting_nothing": "Exclusión sin importe conocido: se supone cero",
    "delisting_last_price": "Exclusión sin importe conocido: se supone el último precio",
}
