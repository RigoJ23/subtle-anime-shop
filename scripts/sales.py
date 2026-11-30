"""Sales ledger + weekly numbers. Inputs are the JSON outputs of etsy.py receipts and printify.py orders.

  python scripts/sales.py ingest --receipts r.json --orders o.json
        -> appends new rows to data/sales/ledger.jsonl, prints {"new_rows": [...], "flags": [...]}
           (rows are shaped for the Sales tab: date, receipt, item, size, type, price, etsy_fees, printify_cost, profit)
  python scripts/sales.py week [--days 7]
        -> totals, margin, best/worst listings for the weekly report
"""
import argparse
import datetime as dt
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, config, log, out  # noqa: E402
from scripts.pricing import fees  # noqa: E402

LEDGER = ROOT / "data/sales/ledger.jsonl"
STUCK_DAYS = 5      # Printify order not shipped after this many days -> flag
LATE_DAYS = 12      # shipped but not delivered


def ledger():
    if not LEDGER.exists():
        return []
    return [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()]


def catalog_by_listing():
    cat = json.loads((ROOT / "data/catalog.json").read_text())
    m = {}
    for d in cat["designs"]:
        for k in ("etsy_physical_listing_id", "etsy_digital_listing_id"):
            if d.get(k):
                m[int(d[k])] = (d["name"], "physical" if "physical" in k else "digital", d)
    return m


def ingest(receipts, orders):
    cfg = config()
    seen = {(r["receipt_id"], r["listing_id"], r["size"]) for r in ledger()}
    bylist = catalog_by_listing()
    by_receipt = {str(o.get("external_id")): o for o in orders}
    new, flags = [], []
    for r in receipts:
        o = by_receipt.get(str(r["receipt_id"]))
        for it in r["items"]:
            name, kind, d = bylist.get(int(it["listing_id"]), (it["title"][:40], "digital" if it.get("is_digital") else "physical", None))
            size = "digital" if kind == "digital" else ("16x20" if "16" in (it.get("variation") or "") else "11x14")
            price = it["price"] * it["qty"]
            cost = None
            if kind == "physical":
                if o:
                    vid = cfg["printify"]["variants"].get(size)
                    li = next((x for x in o["line_items"] if x.get("variant_id") == vid), None) or (o["line_items"] or [None])[0]
                    cost = round((li["cost"] + li["shipping"]), 2) if li else None
                if cost is None:
                    flags.append({"type": "no_printify_order", "receipt_id": r["receipt_id"], "item": name})
            else:
                cost = 0.0
            f = fees(price)["total"]
            key = (r["receipt_id"], int(it["listing_id"]), size)
            if key in seen:
                continue
            row = {"date": dt.datetime.fromtimestamp(r["created"]).date().isoformat(), "receipt_id": r["receipt_id"],
                   "listing_id": int(it["listing_id"]), "item": name, "size": size, "type": kind, "price": round(price, 2),
                   "etsy_fees": f, "printify_cost": cost, "profit": None if cost is None else round(price - f - cost, 2),
                   "refunded": bool(r.get("refunds"))}
            new.append(row)
            if r.get("refunds"):
                flags.append({"type": "refund", "receipt_id": r["receipt_id"], "item": name})
    now = time.time()
    for o in orders:
        age = (now - dt.datetime.fromisoformat(o["created_at"].replace("Z", "+00:00").replace(" ", "T")).timestamp()) / 86400
        st = (o.get("status") or "").lower()
        if st in ("failed", "canceled", "cancelled", "has-issues", "on-hold"):
            flags.append({"type": f"printify_{st}", "order_id": o["id"], "receipt_id": o.get("external_id")})
        elif st not in ("fulfilled", "shipped", "delivered") and age > STUCK_DAYS:
            flags.append({"type": "stuck", "order_id": o["id"], "status": st, "age_days": round(age, 1)})
        elif st in ("shipped",) and age > LATE_DAYS and not any(s.get("delivered_at") for s in o.get("shipments", [])):
            flags.append({"type": "late", "order_id": o["id"], "age_days": round(age, 1)})
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a") as fh:
        for row in new:
            fh.write(json.dumps(row) + "\n")
    log("sales.ingested", new_rows=len(new), flags=len(flags))
    return {"new_rows": new, "flags": flags}


def week(days):
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    rows = [r for r in ledger() if r["date"] >= since and not r.get("refunded")]
    rev = round(sum(r["price"] for r in rows), 2)
    prof = round(sum(r["profit"] or 0 for r in rows), 2)
    per = {}
    for r in rows:
        k = f'{r["item"]} ({r["type"]})'
        per.setdefault(k, {"sales": 0, "revenue": 0.0, "profit": 0.0})
        per[k]["sales"] += 1; per[k]["revenue"] += r["price"]; per[k]["profit"] += r["profit"] or 0
    ranked = sorted(per.items(), key=lambda kv: kv[1]["profit"], reverse=True)
    return {"since": since, "orders": len({r["receipt_id"] for r in rows}), "items": len(rows), "revenue": rev,
            "profit": prof, "margin_pct": round(100 * prof / rev, 1) if rev else None,
            "best": ranked[:3], "worst": ranked[-3:][::-1] if len(ranked) > 3 else []}


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("ingest"); p.add_argument("--receipts", required=True); p.add_argument("--orders", required=True)
    p = s.add_parser("week"); p.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    if a.cmd == "ingest":
        r = json.loads(pathlib.Path(a.receipts).read_text())
        o = json.loads(pathlib.Path(a.orders).read_text())
        out(ingest(r, o.get("orders", o)))
    else:
        out(week(a.days))


if __name__ == "__main__":
    main()
