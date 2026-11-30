"""Printify API helper. The token is injected by the cloud proxy for api.printify.com.

Commands (all print JSON):
  shops
  providers                       # providers + real US cost (product + shipping) for our blueprint
  costs --product <id>            # real cost per variant of a saved product
  create --design <slug>          # create (not publish) the poster product from catalog.json
  publish --product <id>          # publish to Etsy via Printify (blocked in DRY_RUN)
  set-description --product <id> --file <txt>   # update description (cross-links)
  product --product <id>
  orders [--since YYYY-MM-DD]
"""
import argparse
import base64
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, config, die, dry_run, log, out, request, would  # noqa: E402

API = "https://api.printify.com/v1"
API2 = "https://api.printify.com/v2"


def H():
    # the proxy overwrites this header with the real token
    return {"Authorization": f"Bearer {os.environ.get('PRINTIFY_TOKEN', 'proxy-injected')}",
            "Content-Type": "application/json", "User-Agent": "SubtleAnimeArt-shop-agent"}


def get(path, base=API):
    r = request("GET", base + path, headers=H())
    if r.status_code >= 400:
        die(f"Printify GET {path} -> {r.status_code}", body=r.text[:400])
    return r.json()


def send(method, path, body=None):
    r = request(method, API + path, headers=H(), data=json.dumps(body) if body is not None else None)
    if r.status_code >= 400:
        die(f"Printify {method} {path} -> {r.status_code}", body=r.text[:600])
    return r.json() if r.text else {}


def us_shipping(bp, pp):
    rows = get(f"/catalog/blueprints/{bp}/print_providers/{pp}/shipping/standard.json", base=API2).get("data", [])
    res = {}
    for r in rows:
        a = r["attributes"]
        if a["country"]["code"] == "US":
            res[a["variantId"]] = a["shippingCost"]["firstItem"]["amount"] / 100
    return res


def catalog():
    return json.loads((ROOT / "data/catalog.json").read_text())


def upload_image(path: pathlib.Path) -> str:
    body = {"file_name": path.name, "contents": base64.b64encode(path.read_bytes()).decode()}
    return send("POST", "/uploads/images.json", body)["id"]


def product_body(d, images, cfg):
    p = cfg["printify"]
    v = p["variants"]
    prices = cfg["prices"]
    areas = []
    for size, img in images.items():
        areas.append({"variant_ids": [v[size]], "placeholders": [
            {"position": "front", "images": [{"id": img, "x": 0.5, "y": 0.5, "scale": 1, "angle": 0}]}]})
    return {
        "title": d["listing"]["physical"]["title"],
        "description": d["listing"]["physical"]["description"],
        "tags": d["listing"]["physical"]["tags"],
        "blueprint_id": p["blueprint_id"], "print_provider_id": p["print_provider_id"],
        "variants": [{"id": v[s], "price": int(round(prices[s] * 100)), "is_enabled": True} for s in ("11x14", "16x20")],
        "print_areas": areas,
    }


def cmd_create(slug):
    cfg = config()
    d = next((x for x in catalog()["designs"] if x["slug"] == slug), None)
    if not d:
        die(f"design {slug} not in catalog")
    if d.get("printify_product_id"):
        out({"exists": d["printify_product_id"]}); return
    files = {s: ROOT / d["files"]["buyer"][s] for s in ("11x14", "16x20")}
    for f in files.values():
        if not f.exists():
            die(f"missing buyer file {f}; run scripts/images.py prepare first")
    if dry_run():
        body = product_body(d, {s: f"<upload of {files[s].name}>" for s in files}, cfg)
        would("printify.create_product", design=slug, title=body["title"], variants=body["variants"],
              provider=cfg["printify"]["print_provider_id"])
        out({"dry_run": True, "would_create": {k: body[k] for k in ("title", "variants", "print_provider_id")}})
        return
    images = {s: upload_image(f) for s, f in files.items()}
    prod = send("POST", f"/shops/{cfg['printify']['shop_id']}/products.json", product_body(d, images, cfg))
    log("printify.product_created", design=slug, product_id=prod["id"])
    out({"product_id": prod["id"], "costs": variant_costs(prod)})


def variant_costs(prod):
    cfg = config()
    ship = us_shipping(cfg["printify"]["blueprint_id"], prod["print_provider_id"])
    res = {}
    for v in prod["variants"]:
        for size, vid in cfg["printify"]["variants"].items():
            if v["id"] == vid:
                res[size] = {"product": v["cost"] / 100, "shipping_us": ship.get(vid),
                             "total": round(v["cost"] / 100 + (ship.get(vid) or 0), 2), "price": v["price"] / 100}
    return res


def cmd_providers():
    """Real per-provider cost. Product cost is only exposed on a product, so this makes a throwaway
    product in the disconnected test shop (never Etsy) and removes it. Read-only for the real shop."""
    cfg = config()
    bp = cfg["printify"]["blueprint_id"]
    shops = get("/shops.json")
    test = next((s for s in shops if s.get("sales_channel") in ("disconnected", "custom", None)), None)
    provs = get(f"/catalog/blueprints/{bp}/print_providers.json")
    if not test:
        out({"providers": [{"id": p["id"], "title": p["title"]} for p in provs], "note": "no test shop; costs need a product"}); return
    from PIL import Image
    import io
    buf = io.BytesIO(); Image.new("RGB", (1100, 1400), (237, 227, 207)).save(buf, "PNG")
    img = send("POST", "/uploads/images.json", {"file_name": "probe.png", "contents": base64.b64encode(buf.getvalue()).decode()})["id"]
    v = cfg["printify"]["variants"]
    res = []
    for p in provs:
        body = {"title": "COST PROBE", "description": "probe", "blueprint_id": bp, "print_provider_id": p["id"],
                "variants": [{"id": v[s], "price": 3600, "is_enabled": True} for s in v],
                "print_areas": [{"variant_ids": list(v.values()), "placeholders": [{"position": "front", "images": [{"id": img, "x": .5, "y": .5, "scale": 1, "angle": 0}]}]}]}
        prod = send("POST", f"/shops/{test['id']}/products.json", body)
        res.append({"id": p["id"], "title": p["title"], "costs": variant_costs(prod)})
        request("DELETE", f"{API}/shops/{test['id']}/products/{prod['id']}.json", headers=H())  # probe in test shop only
    out({"blueprint": bp, "providers": res})


def cmd_publish(pid, design=None):
    cfg = config()
    body = {"title": True, "description": True, "images": True, "variants": True, "tags": True,
            "keyFeatures": True, "shipping_template": True}
    if dry_run():
        would("printify.publish", product_id=pid, design=design); out({"dry_run": True, "would_publish": pid}); return
    send("POST", f"/shops/{cfg['printify']['shop_id']}/products/{pid}/publish.json", body)
    log("printify.published", product_id=pid, design=design)
    out({"published": pid})


def cmd_set_description(pid, file):
    cfg = config()
    text = pathlib.Path(file).read_text()
    if dry_run():
        would("printify.update_description", product_id=pid, chars=len(text)); out({"dry_run": True}); return
    send("PUT", f"/shops/{cfg['printify']['shop_id']}/products/{pid}.json", {"description": text})
    log("printify.description_updated", product_id=pid)
    out({"updated": pid})


def cmd_orders(since=None):
    cfg = config()
    data = get(f"/shops/{cfg['printify']['shop_id']}/orders.json?limit=50")
    rows = []
    for o in data.get("data", []):
        if since and o["created_at"][:10] < since:
            continue
        rows.append({"id": o["id"], "external_id": (o.get("metadata") or {}).get("shop_order_id"),
                     "status": o["status"], "created_at": o["created_at"],
                     "total_cost": (o.get("total_price", 0) + o.get("total_shipping", 0)) / 100,
                     "line_items": [{"product_id": li.get("product_id"), "variant_id": li.get("variant_id"),
                                     "status": li.get("status"), "cost": li.get("cost", 0) / 100,
                                     "shipping": li.get("shipping_cost", 0) / 100} for li in o.get("line_items", [])],
                     "shipments": [{"carrier": s.get("carrier"), "url": s.get("url"), "delivered_at": s.get("delivered_at")} for s in o.get("shipments", [])]})
    out({"orders": rows})


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("shops"); sub.add_parser("providers")
    for n in ("costs", "publish", "product"):
        s = sub.add_parser(n); s.add_argument("--product", required=True); s.add_argument("--design")
    s = sub.add_parser("create"); s.add_argument("--design", required=True)
    s = sub.add_parser("set-description"); s.add_argument("--product", required=True); s.add_argument("--file", required=True)
    s = sub.add_parser("orders"); s.add_argument("--since")
    a = ap.parse_args()
    cfg = config()
    if a.cmd == "shops":
        out(get("/shops.json"))
    elif a.cmd == "providers":
        cmd_providers()
    elif a.cmd == "costs":
        out(variant_costs(get(f"/shops/{cfg['printify']['shop_id']}/products/{a.product}.json")))
    elif a.cmd == "product":
        p = get(f"/shops/{cfg['printify']['shop_id']}/products/{a.product}.json")
        out({k: p.get(k) for k in ("id", "title", "visible", "is_locked", "external", "print_provider_id")} | {"costs": variant_costs(p)})
    elif a.cmd == "create":
        cmd_create(a.design)
    elif a.cmd == "publish":
        cmd_publish(a.product, a.design)
    elif a.cmd == "set-description":
        cmd_set_description(a.product, a.file)
    elif a.cmd == "orders":
        cmd_orders(a.since)


if __name__ == "__main__":
    main()
