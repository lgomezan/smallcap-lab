"""Compare both candidates with the results worked out by hand in README.md.

    python compare.py

The LEAN side is read from results/, which lean/run_lean.py writes.
"""

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from python_candidate import load, run

HERE = Path(__file__).parent


def differences(expected: dict[str, Any], got: dict[str, Any]) -> list[str]:
    found = []
    for id, want in expected["orders"].items():
        have = got["orders"][id]
        if want["status"] != "filled":
            if have["status"] == "filled":
                found.append(f"order {id}: filled on {have['on']}, expected {want['reason']}")
            continue
        if have["status"] != "filled":
            found.append(
                f"order {id}: {have['status']} ({have.get('reason', '')}), expected a fill"
            )
            continue
        for key in ("on", "quantity", "price"):
            same = (
                want[key] == have[key]
                if key == "on"
                else Decimal(str(want[key])) == Decimal(str(have[key]))
            )
            if not same:
                found.append(f"order {id}: {key} {have[key]}, expected {want[key]}")
    found += [
        f"cash {day}: {got['cash'][day]}, expected {amount}"
        for day, amount in expected["cash"].items()
        if Decimal(got["cash"][day]) != Decimal(amount)
    ]
    if {s: int(n) for s, n in got["positions"].items()} != expected["positions"]:
        found.append(f"positions {got['positions']}, expected {expected['positions']}")
    last = max(got["equity"])
    if Decimal(got["equity"][last]) != Decimal(expected["equity"]):
        found.append(f"equity {got['equity'][last]}, expected {expected['equity']}")
    return found


def python_result() -> dict[str, Any]:
    result = run(load())
    text = json.dumps(vars(result), default=str, indent=2) + "\n"
    (HERE / "results" / "python.json").write_text(text)
    parsed: dict[str, Any] = json.loads(text)
    return parsed


def main() -> None:
    expected = json.loads((HERE / "expected.json").read_text())
    results = {"python": python_result()}
    for mode in ("plain", "adapted"):
        results[f"lean {mode}"] = json.loads((HERE / "results" / f"lean_{mode}.json").read_text())
    for name, got in results.items():
        found = differences(expected, got)
        verdict = f"{len(found)} differences" if found else "matches the hand calculation"
        print(f"\n{name}: {verdict}")
        for row in found:
            print(f"  - {row}")
    probe = json.loads((HERE / "results" / "lean_probe.json").read_text())
    print("\nLEAN, buying at a close already seen:")
    for name, order in probe["orders"].items():
        print(f"  - {name}: {order['status']} {order.get('on', '')} {order.get('price', '')}")


if __name__ == "__main__":
    main()
