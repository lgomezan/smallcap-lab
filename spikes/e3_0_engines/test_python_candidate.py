"""python -m pytest spikes/e3_0_engines"""

import copy
import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from compare import differences
from python_candidate import HERE, Market, Unsupported, load, run


def result(scenario):
    return json.loads(json.dumps(vars(run(scenario)), default=str))


def test_it_matches_the_hand_calculation():
    assert differences(json.loads((HERE / "expected.json").read_text()), result(load())) == []


def test_the_same_inputs_give_the_same_result():
    assert result(load()) == result(load())


def test_a_later_session_cannot_be_read():
    market = Market(load())
    market.now = 3
    assert market.bar("GAPX", 3)
    with pytest.raises(LookupError):
        market.bar("GAPX", 4)


def test_changing_the_future_does_not_change_the_past():
    scenario = load()
    changed = copy.deepcopy(scenario)
    for bars in changed["bars"].values():
        bars[6:] = [bar and ["99", "99", 1] for bar in bars[6:]]
    before, after = result(scenario), result(changed)
    for day in scenario["sessions"][:6]:
        assert (before["cash"][day], before["equity"][day]) == (
            after["cash"][day],
            after["equity"][day],
        )


def test_a_delisting_without_a_known_amount_stops_the_run():
    scenario = load()
    scenario["actions"][-1]["amount"] = None
    with pytest.raises(Unsupported, match="DELX"):
        run(scenario)


def test_higher_slippage_costs_more_with_the_same_fills():
    scenario = load()
    scenario["decisions"] = [d for d in scenario["decisions"] if d["symbol"] == "GAPX"]
    equity = []
    for bps in (0, 100, 300):
        scenario["rules"]["slippage_bps"] = bps
        equity.append(run(scenario).equity[scenario["sessions"][-1]])
    # 100 shares bought at 12 and sold at 11, plus two commissions.
    assert equity == [Decimal(9898), Decimal(9875), Decimal(9829)]


def test_every_dollar_is_in_the_ledger():
    final = run(load())
    assert Decimal(10_000) + sum(row["cash"] for row in final.ledger) == final.ledger[-1]["balance"]
