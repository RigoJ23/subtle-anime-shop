"""Pricing math for the store-manager.

Profit = price - Printify cost (product + US shipping) - Etsy fees.
Etsy fees = listing $0.20 + transaction 6.5% of total + processing (3% + $0.25)
          (+ Offsite Ads 15% in the worst case).
Physical prints ship free, so "total" = item price.

Usage:
  python scripts/pricing.py margin --price 29 --cost 13.03
  python scripts/pricing.py margin --price 6 --cost 0            # digital
  python scripts/pricing.py check-change --old 29 --new 33
  python scripts/pricing.py table --costs '{"11x14":13.03,"16x20":14.64}'
"""
import argparse
import json
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from scripts.common import config, out  # noqa: E402


def fees(price: float, offsite_ads: bool = False, f=None) -> dict:
    f = f or config()["fees"]
    d = {
        "listing": f["listing"],
        "transaction": round(price * f["transaction_pct"], 2),
        "processing": round(price * f["processing_pct"] + f["processing_fixed"], 2),
        "offsite_ads": round(price * f["offsite_ads_pct"], 2) if offsite_ads else 0.0,
    }
    d["total"] = round(sum(d.values()), 2)
    return d


def margin(price: float, cost: float) -> dict:
    f = config()["fees"]
    normal, worst = fees(price, False, f), fees(price, True, f)
    p_norm = round(price - cost - normal["total"], 2)
    p_worst = round(price - cost - worst["total"], 2)
    floor = f["margin_floor_pct"]
    # the lowest price that still clears the floor in the worst case
    pct = f["transaction_pct"] + f["processing_pct"] + f["offsite_ads_pct"] + floor
    min_price = round((cost + f["listing"] + f["processing_fixed"]) / (1 - pct), 2)
    return {
        "price": price, "printify_cost": cost,
        "fees_normal": normal, "fees_worst_case": worst,
        "profit_normal": p_norm, "margin_normal_pct": round(100 * p_norm / price, 1),
        "profit_worst_case": p_worst, "margin_worst_case_pct": round(100 * p_worst / price, 1),
        "floor_pct": round(floor * 100), "min_price_for_floor": min_price,
        "passes_floor": p_worst >= floor * price,
    }


def check_change(old: float, new: float) -> dict:
    cap = config()["fees"]["max_price_change_pct"]
    pct = (new - old) / old
    return {"old": old, "new": new, "change_pct": round(pct * 100, 1),
            "cap_pct": round(cap * 100), "allowed": abs(pct) <= cap + 1e-9}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("margin"); m.add_argument("--price", type=float, required=True); m.add_argument("--cost", type=float, required=True)
    c = sub.add_parser("check-change"); c.add_argument("--old", type=float, required=True); c.add_argument("--new", type=float, required=True)
    t = sub.add_parser("table"); t.add_argument("--costs", required=True, help='JSON {"11x14": cost, "16x20": cost}')
    a = ap.parse_args()
    if a.cmd == "margin":
        out(margin(a.price, a.cost))
    elif a.cmd == "check-change":
        out(check_change(a.old, a.new))
    else:
        prices = config()["prices"]
        costs = json.loads(a.costs)
        rows = {size: margin(prices[size], cost) for size, cost in costs.items()}
        rows["digital"] = margin(prices["digital"], 0.0)
        out({k: {x: v[x] for x in ("price", "printify_cost", "profit_normal", "margin_normal_pct",
                                    "profit_worst_case", "margin_worst_case_pct", "passes_floor", "min_price_for_floor")}
             for k, v in rows.items()})


if __name__ == "__main__":
    main()
