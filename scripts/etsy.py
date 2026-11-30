"""Etsy Open API v3 helper.

Auth model:
  * x-api-key "keystring:shared_secret" comes from the ETSY_API_KEY environment variable. It must NOT be a
    network secret: the cloud proxy strips our Authorization header on hosts that have one.
  * The OAuth access token lasts 1 hour. Every refresh returns a NEW refresh token (90-day life),
    so the latest refresh token must be saved after every refresh. The working copy is
    .secrets/etsy_token.json (gitignored); the durable copy is the private "Token Store" Google Sheet,
    which the agent reads before and writes after each run (see pipelines/*.md).
  * ETSY_KEYSTRING (public client id) comes from the environment; it is not a secret.

Commands:
  auth-url                         print the one-time login URL (PKCE) for the owner
  exchange --code <code>           swap the code from the redirect URL for tokens
  refresh                          refresh the access token; writes the new refresh token to .secrets
  token-for-store                  print ONLY the current refresh token, for the Token Store save (never log/commit it)
  whoami                           user_id + shop_id (stores them in config.json)
  taxonomy --find "Digital Prints"
  create-digital --design <slug>   draft digital listing + image + 2 files (blocked in DRY_RUN)
  activate --listing <id>          draft -> active (blocked in DRY_RUN)
  set-description --listing <id> --file <txt>
  set-tags --listing <id> --tags "a,b,c"
  replace-photo --listing <id> --image <path>   plain art photo first, remove other photos
  listing --listing <id>
  listings [--state active|draft]  our listings with views / favorites
  receipts [--since YYYY-MM-DD]    paid orders with transactions
  search --q "minimalist anime print" [--limit 50]   public market research
"""
import argparse
import base64
import hashlib
import json
import os
import pathlib
import secrets
import sys
import time
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, SECRETS, config, die, dry_run, log, out, request, save_config, would  # noqa: E402

API = "https://api.etsy.com/v3"
TOKEN_FILE = SECRETS / "etsy_token.json"
PKCE_FILE = SECRETS / "etsy_pkce.json"


def keystring():
    k = os.environ.get("ETSY_KEYSTRING", "").strip()
    if not k:
        die("ETSY_KEYSTRING is not set (environment variable on the cloud environment)")
    return k


def api_key_header():
    # Format is keystring:shared_secret, from the environment (never logged).
    k = os.environ.get("ETSY_API_KEY", "").strip()
    if ":" not in k:
        die("ETSY_API_KEY is not set as keystring:shared_secret (environment variable on the cloud environment)")
    return {"x-api-key": k, "User-Agent": "SubtleAnimeArt-shop-agent"}


def read_token():
    if not TOKEN_FILE.exists():
        die("no Etsy token: put the refresh token from the Token Store sheet in .secrets/etsy_token.json "
            '({"refresh_token": "..."}), then run `etsy.py refresh`')
    return json.loads(TOKEN_FILE.read_text())


def write_token(tok):
    SECRETS.mkdir(exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(tok))
    os.chmod(TOKEN_FILE, 0o600)


def token_request(data):
    r = request("POST", f"{API}/public/oauth/token", headers=api_key_header(), data=data)
    if r.status_code >= 400:
        die(f"Etsy token request -> {r.status_code}", body=r.text[:300])
    j = r.json()
    tok = {"access_token": j["access_token"], "refresh_token": j["refresh_token"],
           "expires_at": int(time.time()) + int(j.get("expires_in", 3600)) - 120,
           "refreshed_at": int(time.time())}
    write_token(tok)
    return tok


def access_token():
    tok = read_token()
    if not tok.get("access_token") or tok.get("expires_at", 0) < time.time():
        tok = cmd_refresh(quiet=True)
    return tok["access_token"]


def cmd_refresh(quiet=False):
    old = read_token()
    tok = token_request({"grant_type": "refresh_token", "client_id": keystring(), "refresh_token": old["refresh_token"]})
    rotated = tok["refresh_token"] != old["refresh_token"]
    log("etsy.token_refreshed", refresh_token_rotated=rotated)
    if not quiet:
        # Never print the token. The pipeline reads .secrets/etsy_token.json to save it to the Token Store sheet.
        out({"ok": True, "refresh_token_rotated": rotated, "save_to_token_store": rotated,
             "token_file": str(TOKEN_FILE.relative_to(ROOT))})
    return tok


def H(json_body=True):
    h = {**api_key_header(), "Authorization": f"Bearer {access_token()}"}
    if json_body:
        h["Content-Type"] = "application/json"
    return h


def call(method, path, *, body=None, form=None, files=None, ok=(200, 201, 204)):
    kw = {}
    if files is not None:
        kw.update(headers=H(False), files=files, data=form)
    elif form is not None:
        kw.update(headers={**H(False), "Content-Type": "application/x-www-form-urlencoded"}, data=form)
    else:
        kw.update(headers=H(), data=json.dumps(body) if body is not None else None)
    r = request(method, API + path, **kw)
    if r.status_code not in ok:
        die(f"Etsy {method} {path} -> {r.status_code}", body=r.text[:600])
    return r.json() if r.text else {}


def ids():
    cfg = config()
    if not cfg["etsy"].get("shop_id"):
        cmd_whoami()
        cfg = config()
    return cfg["etsy"]["shop_id"]


# ---------- auth ----------
def cmd_auth_url():
    cfg = config()["etsy"]
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(12)
    SECRETS.mkdir(exist_ok=True)
    PKCE_FILE.write_text(json.dumps({"verifier": verifier, "state": state}))
    q = urllib.parse.urlencode({"response_type": "code", "client_id": keystring(), "redirect_uri": cfg["redirect_uri"],
                                "scope": cfg["scopes"], "state": state, "code_challenge": challenge,
                                "code_challenge_method": "S256"})
    out({"open_this_url": f"https://www.etsy.com/oauth/connect?{q}",
         "then": "Approve, then copy the full address from the browser bar (the page itself may not load) and give it back."})


def cmd_exchange(code):
    if code.startswith("http"):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(code).query)
        pk = json.loads(PKCE_FILE.read_text())
        if qs.get("state", [""])[0] != pk["state"]:
            die("state mismatch: start again with auth-url")
        code = qs["code"][0]
    pk = json.loads(PKCE_FILE.read_text())
    token_request({"grant_type": "authorization_code", "client_id": keystring(), "redirect_uri": config()["etsy"]["redirect_uri"],
                   "code": code, "code_verifier": pk["verifier"]})
    PKCE_FILE.unlink(missing_ok=True)
    log("etsy.authorized")
    out({"ok": True, "token_file": str(TOKEN_FILE.relative_to(ROOT)), "next": "save refresh_token to Token Store sheet"})


def cmd_token_for_store():
    """Print the refresh token so the pipeline can write it to the Token Store sheet. Nothing else uses this."""
    print(read_token()["refresh_token"])


def cmd_whoami():
    me = call("GET", "/application/users/me")
    cfg = config()
    cfg["etsy"]["user_id"], cfg["etsy"]["shop_id"] = me.get("user_id"), me.get("shop_id")
    save_config(cfg)
    out({"user_id": me.get("user_id"), "shop_id": me.get("shop_id")})


def cmd_taxonomy(find):
    nodes = call("GET", "/application/seller-taxonomy/nodes")["results"]
    hits = []

    def walk(n, path):
        p = path + [n["name"]]
        if find.lower() in n["name"].lower():
            hits.append({"id": n["id"], "path": " > ".join(p)})
        for c in n.get("children", []):
            walk(c, p)
    for n in nodes:
        walk(n, [])
    out(hits[:10])


# ---------- listings ----------
def catalog():
    return json.loads((ROOT / "data/catalog.json").read_text())


def section_id(shop_id, title):
    secs = call("GET", f"/application/shops/{shop_id}/sections")["results"]
    s = next((x for x in secs if x["title"].lower() == title.lower()), None)
    if s:
        return s["shop_section_id"]
    if dry_run():
        would("etsy.create_shop_section", title=title); return None
    return call("POST", f"/application/shops/{shop_id}/sections", form={"title": title})["shop_section_id"]


def cmd_create_digital(slug):
    cfg = config()
    d = next((x for x in catalog()["designs"] if x["slug"] == slug), None)
    if not d:
        die(f"design {slug} not in catalog")
    if d.get("etsy_digital_listing_id"):
        out({"exists": d["etsy_digital_listing_id"]}); return
    L = d["listing"]["digital"]
    files = [ROOT / d["files"]["buyer"][s] for s in ("11x14", "16x20")]
    photo = ROOT / d["files"]["web"]
    for f in files + [photo]:
        if not f.exists():
            die(f"missing {f}")
        if f in files and f.stat().st_size > 20 * 1024 * 1024:
            die(f"{f.name} is over Etsy's 20MB digital-file limit")
    e = cfg["etsy"]
    body = {"quantity": 999, "title": L["title"], "description": L["description"], "price": cfg["prices"]["digital"],
            "who_made": e["who_made"], "when_made": e["when_made"], "is_supply": e["is_supply"],
            "taxonomy_id": e["digital_taxonomy_id"], "type": "download", "tags": L["tags"]}
    if dry_run():
        would("etsy.create_draft_digital", design=slug, title=L["title"], price=body["price"], tags=L["tags"],
              files=[f.name for f in files], photo=photo.name)
        out({"dry_run": True, "would_create_draft": {k: body[k] for k in ("title", "price", "type", "who_made")},
             "files": [f"{f.name} ({f.stat().st_size/1e6:.1f} MB)" for f in files]})
        return
    shop = ids()
    if not body["taxonomy_id"]:
        die("set etsy.digital_taxonomy_id in config.json (etsy.py taxonomy --find 'Digital Prints')")
    sec = section_id(shop, e["shop_section_title"])
    if sec:
        body["shop_section_id"] = sec
    form = {k: (",".join(v) if isinstance(v, list) else str(v).lower() if isinstance(v, bool) else v) for k, v in body.items()}
    lst = call("POST", f"/application/shops/{shop}/listings", form=form)
    lid = lst["listing_id"]
    log("etsy.draft_created", design=slug, listing_id=lid)
    with open(photo, "rb") as fh:
        call("POST", f"/application/shops/{shop}/listings/{lid}/images", files={"image": (photo.name, fh, "image/jpeg")}, form={"rank": 1})
    for i, f in enumerate(files, 1):
        with open(f, "rb") as fh:
            call("POST", f"/application/shops/{shop}/listings/{lid}/files", files={"file": (f.name, fh, "image/png")},
                 form={"name": f.name, "rank": i})
    log("etsy.draft_files_uploaded", listing_id=lid, files=[f.name for f in files])
    out({"listing_id": lid, "state": "draft", "url": f"https://www.etsy.com/listing/{lid}"})


def patch(lid, fields, action):
    if dry_run():
        would(action, listing_id=lid, fields=list(fields)); out({"dry_run": True, "would": action, "listing_id": lid}); return
    form = {k: (",".join(v) if isinstance(v, list) else v) for k, v in fields.items()}
    r = call("PATCH", f"/application/shops/{ids()}/listings/{lid}", form=form)
    log(action, listing_id=lid, fields=list(fields))
    out({"ok": True, "listing_id": lid, "state": r.get("state"), "url": r.get("url")})


def cmd_replace_photo(lid, image):
    """Make the plain art image the only photo (removes Printify mockups). Removes photos, never listings."""
    image = pathlib.Path(image)
    if dry_run():
        would("etsy.replace_photo", listing_id=lid, image=image.name); out({"dry_run": True}); return
    shop = ids()
    old = call("GET", f"/application/listings/{lid}/images")["results"]
    with open(image, "rb") as fh:
        call("POST", f"/application/shops/{shop}/listings/{lid}/images", files={"image": (image.name, fh, "image/jpeg")}, form={"rank": 1})
    for im in old:
        call("DELETE", f"/application/shops/{shop}/listings/{lid}/images/{im['listing_image_id']}")
    log("etsy.photo_replaced", listing_id=lid, removed=len(old))
    out({"ok": True, "removed_old_photos": len(old)})


def slim(l):
    return {k: l.get(k) for k in ("listing_id", "title", "state", "price", "views", "num_favorers", "url",
                                  "tags", "creation_timestamp", "listing_type", "quantity")} | \
        {"price": (l["price"]["amount"] / l["price"]["divisor"]) if isinstance(l.get("price"), dict) else l.get("price")}


def cmd_listings(state):
    shop = ids()
    res = call("GET", f"/application/shops/{shop}/listings?state={state}&limit=100")["results"]
    out([slim(x) for x in res])


def cmd_receipts(since):
    shop = ids()
    q = "limit=100&was_paid=true"
    if since:
        q += f"&min_created={int(time.mktime(time.strptime(since, '%Y-%m-%d')))}"
    res = call("GET", f"/application/shops/{shop}/receipts?{q}")["results"]
    rows = []
    for r in res:
        rows.append({"receipt_id": r["receipt_id"], "created": r["create_timestamp"], "status": r.get("status"),
                     "is_shipped": r.get("is_shipped"), "refunds": len(r.get("refunds") or []),
                     "total": r["grandtotal"]["amount"] / r["grandtotal"]["divisor"],
                     "items": [{"listing_id": t["listing_id"], "title": t["title"], "qty": t["quantity"],
                                "price": t["price"]["amount"] / t["price"]["divisor"],
                                "variation": "; ".join(v.get("formatted_value", "") for v in t.get("variations", [])),
                                "is_digital": t.get("is_digital")} for t in r.get("transactions", [])]})
    out(rows)


def cmd_search(q, limit):
    res = call("GET", "/application/listings/active?" + urllib.parse.urlencode(
        {"keywords": q, "limit": limit, "sort_on": "score", "includes": "Shop"}))["results"]
    out([{"listing_id": x["listing_id"], "title": x["title"], "price": x["price"]["amount"] / x["price"]["divisor"],
          "tags": x.get("tags"), "views": x.get("views"), "favorites": x.get("num_favorers"), "shop_id": x.get("shop_id"),
          "type": x.get("listing_type")} for x in res])


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    for n in ("auth-url", "refresh", "whoami", "token-for-store"):
        s.add_parser(n)
    p = s.add_parser("exchange"); p.add_argument("--code", required=True)
    p = s.add_parser("taxonomy"); p.add_argument("--find", required=True)
    p = s.add_parser("create-digital"); p.add_argument("--design", required=True)
    for n in ("activate", "listing"):
        p = s.add_parser(n); p.add_argument("--listing", required=True)
    p = s.add_parser("set-description"); p.add_argument("--listing", required=True); p.add_argument("--file", required=True)
    p = s.add_parser("set-tags"); p.add_argument("--listing", required=True); p.add_argument("--tags", required=True)
    p = s.add_parser("replace-photo"); p.add_argument("--listing", required=True); p.add_argument("--image", required=True)
    p = s.add_parser("listings"); p.add_argument("--state", default="active")
    p = s.add_parser("receipts"); p.add_argument("--since")
    p = s.add_parser("search"); p.add_argument("--q", required=True); p.add_argument("--limit", type=int, default=50)
    a = ap.parse_args()
    {"auth-url": cmd_auth_url, "refresh": lambda: cmd_refresh(), "whoami": cmd_whoami,
     "token-for-store": cmd_token_for_store}.get(a.cmd, lambda: None)()
    if a.cmd == "exchange": cmd_exchange(a.code)
    elif a.cmd == "taxonomy": cmd_taxonomy(a.find)
    elif a.cmd == "create-digital": cmd_create_digital(a.design)
    elif a.cmd == "activate": patch(a.listing, {"state": "active"}, "etsy.activate")
    elif a.cmd == "listing": out(slim(call("GET", f"/application/listings/{a.listing}")))
    elif a.cmd == "set-description": patch(a.listing, {"description": pathlib.Path(a.file).read_text()}, "etsy.update_description")
    elif a.cmd == "set-tags": patch(a.listing, {"tags": [t.strip() for t in a.tags.split(",")]}, "etsy.update_tags")
    elif a.cmd == "replace-photo": cmd_replace_photo(a.listing, a.image)
    elif a.cmd == "listings": cmd_listings(a.state)
    elif a.cmd == "receipts": cmd_receipts(a.since)
    elif a.cmd == "search": cmd_search(a.q, a.limit)


if __name__ == "__main__":
    main()
