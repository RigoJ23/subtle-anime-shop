"""Live steps for the shop. Run ONLY by GitHub Actions (.github/workflows/live.yml), never by a Claude session.

Claude's scheduled runs do the prep (research, art, pricing, copy, checks) in DRY_RUN and commit it to main.
This script does every write to Etsy, Printify and the tracker sheet's approval rows:

  python scripts/live.py login     # renew the Etsy login, save the new token to the Token Store sheet
  python scripts/live.py drafts    # new designs -> Printify product (saved) + Etsy digital draft + Pending Approval row "Waiting"
  python scripts/live.py publish   # rows the owner marked "Approved" -> live; "Rejected" -> catalog status rejected
  python scripts/live.py all       # login, drafts, publish (what the workflow runs)

Nothing goes live unless the owner typed "Approved" in the Pending Approval tab (CLAUDE.md rule 4).
With DRY_RUN=true: the Etsy login is still renewed and saved (housekeeping), everything else only logs.

Environment (GitHub secrets): ETSY_API_KEY, ETSY_KEYSTRING, PRINTIFY_TOKEN, GOOGLE_SERVICE_ACCOUNT_JSON.
Never prints a token or key.
"""
import argparse
import base64
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, SECRETS, config, dry_run, log, out, request  # noqa: E402
from scripts.pricing import margin  # noqa: E402

CAT = ROOT / "data/catalog.json"
PENDING = "Pending Approval"
SUMMARY = []  # short lines for the job summary


def note(line):
    SUMMARY.append(line)
    print(line, flush=True)


# ---------------- Google Sheets (service account, no extra libraries) ----------------
_gtoken = {}


def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def google_token():
    if _gtoken.get("exp", 0) > time.time() + 60:
        return _gtoken["tok"]
    raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        sys.exit("GOOGLE_SERVICE_ACCOUNT_JSON is not set (GitHub secret)")
    sa = json.loads(raw)
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now = int(time.time())
    head = _b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claim = _b64(json.dumps({"iss": sa["client_email"], "scope": "https://www.googleapis.com/auth/spreadsheets",
                             "aud": "https://oauth2.googleapis.com/token", "iat": now, "exp": now + 3600}).encode())
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = _b64(key.sign(f"{head}.{claim}".encode(), padding.PKCS1v15(), hashes.SHA256()))
    r = request("POST", "https://oauth2.googleapis.com/token",
                data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": f"{head}.{claim}.{sig}"})
    if r.status_code >= 400:
        sys.exit(f"Google login failed ({r.status_code}). Check the service account JSON secret.")
    _gtoken.update(tok=r.json()["access_token"], exp=now + 3500)
    return _gtoken["tok"]


def sheets(method, sheet_id, path, **kw):
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{sheet_id}/values/{path}"
    r = request(method, url, headers={"Authorization": f"Bearer {google_token()}"}, **kw)
    if r.status_code >= 400:
        hint = " Share the sheet with the service account's email as Editor." if r.status_code in (403, 404) else ""
        sys.exit(f"Google Sheets {method} {path.split('?')[0]} -> {r.status_code}.{hint}")
    return r.json()


def get_values(sheet_id, rng):
    from urllib.parse import quote
    return sheets("GET", sheet_id, quote(rng)).get("values", [])


def update_values(sheet_id, rng, values):
    from urllib.parse import quote
    return sheets("PUT", sheet_id, f"{quote(rng)}?valueInputOption=USER_ENTERED", json={"values": values})


def append_values(sheet_id, rng, values):
    from urllib.parse import quote
    return sheets("POST", sheet_id, f"{quote(rng)}:append?valueInputOption=USER_ENTERED&insertDataOption=INSERT_ROWS",
                  json={"values": values})


# ---------------- helpers ----------------
def run(script, *args):
    """Run one of our scripts and return its JSON output. Raises on failure (without echoing secrets)."""
    p = subprocess.run([sys.executable, f"scripts/{script}", *args], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ})
    txt = p.stdout.strip()
    try:
        data = json.loads(txt) if txt else {}
    except json.JSONDecodeError:
        data = {"raw": txt[-500:]}
    if p.returncode != 0:
        raise RuntimeError(f"{script} {args[0]} failed: {data.get('error', '') or p.stderr.strip()[-300:]}")
    return data


def load_cat():
    return json.loads(CAT.read_text())


def save_design(slug, **fields):
    cat = load_cat()
    d = next(x for x in cat["designs"] if x["slug"] == slug)
    d.update(fields)
    CAT.write_text(json.dumps(cat, indent=2, ensure_ascii=False) + "\n")
    return d


def design(slug):
    return next((x for x in load_cat()["designs"] if x["slug"] == slug), None)


def money(x):
    return f"${float(x):.2f}"


def real_costs(pid):
    c = run("printify.py", "costs", "--product", pid)
    return {s: c[s]["total"] for s in ("11x14", "16x20")}


def margins(prices, costs):
    return {s: margin(float(prices[s]), float(costs[s])) for s in ("11x14", "16x20")}


# ---------------- steps ----------------
def cmd_login():
    g = config()["google"]
    vals = get_values(g["token_sheet_id"], g["token_cell"])
    if not vals or not vals[0] or not vals[0][0].strip():
        sys.exit("Token Store sheet is empty: do the one-time Etsy login (README → Etsy login)")
    SECRETS.mkdir(exist_ok=True)
    tf = SECRETS / "etsy_token.json"
    tf.write_text(json.dumps({"refresh_token": vals[0][0].strip()}))
    os.chmod(tf, 0o600)
    res = run("etsy.py", "refresh")
    if res.get("save_to_token_store"):
        new = json.loads(tf.read_text())["refresh_token"]
        stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        start = g["token_cell"].split("!")[0]
        for attempt in (1, 2):
            try:
                update_values(g["token_sheet_id"], f"{start}!A2:B2", [[new, stamp]])
                break
            except SystemExit:
                if attempt == 2:
                    raise SystemExit("Etsy token renewed but NOT saved to the Token Store. Etsy login may be needed.")
                time.sleep(5)
    note("Etsy login renewed and saved.")


def pending_rows():
    g = config()["google"]
    rows = get_values(g["tracker_sheet_id"], f"{PENDING}!A:P")
    return [(i + 1, r + [""] * (16 - len(r))) for i, r in enumerate(rows) if i > 0]


def cmd_drafts():
    cfg = config()
    g = cfg["google"]
    checks = {(c["design"], c["kind"]): c for c in run("launch.py", "check")}
    have_row = {r[2] for _, r in pending_rows() if r[3] == "new design"}
    todo = [d for d in load_cat()["designs"]
            if d.get("status") == "pending-approval" and d.get("listing") and not d.get("etsy_digital_listing_id")]
    if not todo:
        note("Drafts: nothing new.")
    for d in todo:
        slug = d["slug"]
        try:
            bad = [c for k, c in checks.items() if k[0] == slug and not c["ok"]]
            if bad:
                note(f"Drafts: {slug} skipped, listing check failed: {bad[0]['issues']}")
                continue
            run("images.py", "prepare", "--design", slug)
            pid = d.get("printify_product_id")
            if not pid:
                r = run("printify.py", "create", "--design", slug)
                if r.get("dry_run"):
                    note(f"Drafts (dry run): would create Printify product + Etsy draft for {slug}")
                    continue
                pid = r["product_id"]
                save_design(slug, printify_product_id=pid)
            costs = real_costs(pid)
            prices = d.get("prices") or cfg["prices"]
            m = margins(prices, costs)
            save_design(slug, costs=costs, margin_check={s: {"worst_case_pct": m[s]["margin_worst_case_pct"],
                                                             "passes_floor": m[s]["passes_floor"]} for s in m})
            r = run("etsy.py", "create-digital", "--design", slug)
            if r.get("dry_run"):
                note(f"Drafts (dry run): would create Etsy digital draft for {slug}")
                continue
            lid = r.get("listing_id") or r.get("exists")
            save_design(slug, etsy_digital_listing_id=lid)
            ok = all(m[s]["passes_floor"] for s in m)
            status = "Waiting" if ok else "Blocked – margin"
            if slug not in have_row:
                L = d["listing"]
                append_values(g["tracker_sheet_id"], f"{PENDING}!A:P", [[
                    dt.date.today().isoformat(), d["name"], slug, "new design",
                    L["physical"]["title"], L["digital"]["title"],
                    money(prices["11x14"]), money(prices["16x20"]), money(prices["digital"]),
                    f"{m['11x14']['margin_worst_case_pct']}%", f"{m['16x20']['margin_worst_case_pct']}%",
                    d["files"]["web"], pid, str(lid), status, ""]])
            note(f"Drafts: {d['name']} ready for your approval (Etsy draft {lid}, status {status}).")
        except RuntimeError as e:
            note(f"Drafts: {slug} FAILED: {e}")


def cmd_publish():
    cfg = config()
    g = cfg["google"]
    acted = False
    for rownum, r in pending_rows():
        status, kind, slug = r[14].strip(), r[3].strip(), r[2].strip()
        d = design(slug)
        if status == "Rejected" and d and d.get("status") == "pending-approval":
            save_design(slug, status="rejected", rejected_at=dt.date.today().isoformat())
            note(f"Publish: {slug} marked rejected in the catalog.")
            continue
        if status != "Approved":
            continue
        acted = True
        if kind != "new design":
            note(f"Publish: row {rownum} ({kind}) is Approved, but change rows aren't automated yet. Left as is.")
            continue
        if not d or not d.get("printify_product_id") or not d.get("etsy_digital_listing_id"):
            note(f"Publish: row {rownum} ({slug}) has no Printify product or Etsy draft yet. Left as is.")
            continue
        try:
            pid, dig = d["printify_product_id"], str(d["etsy_digital_listing_id"])
            prices = d.get("prices") or cfg["prices"]
            m = margins(prices, real_costs(pid))
            if not all(m[s]["passes_floor"] for s in m):
                if not dry_run():
                    update_values(g["tracker_sheet_id"], f"{PENDING}!O{rownum}", [["Blocked – margin"]])
                note(f"Publish: {slug} blocked, margin under the floor with today's Printify costs.")
                continue
            if dry_run():
                note(f"Publish (dry run): would publish {slug} (Printify {pid}, Etsy draft {dig}).")
                continue
            phys = d.get("etsy_physical_listing_id")
            if not phys:
                run("printify.py", "publish", "--product", pid, "--design", slug)
                for _ in range(20):
                    ext = (run("printify.py", "product", "--product", pid).get("external") or {})
                    if ext.get("id"):
                        phys = str(ext["id"])
                        save_design(slug, etsy_physical_listing_id=phys)
                        break
                    time.sleep(30)
                if not phys:
                    note(f"Publish: {slug} sent to Printify, but the Etsy listing didn't appear within 10 min. Next run continues.")
                    continue
            run("etsy.py", "replace-photo", "--listing", phys, "--image", d["files"]["web"])
            run("etsy.py", "activate", "--listing", dig)
            pu, du = f"https://www.etsy.com/listing/{phys}", f"https://www.etsy.com/listing/{dig}"
            files = run("launch.py", "crosslink", "--design", slug, "--physical-url", pu, "--digital-url", du)
            run("etsy.py", "set-description", "--listing", phys, "--file", files["physical"])
            run("etsy.py", "set-description", "--listing", dig, "--file", files["digital"])
            run("printify.py", "set-description", "--product", pid, "--file", files["physical"])
            today = dt.date.today().isoformat()
            save_design(slug, status="live", published_at=today, links={"physical": pu, "digital": du})
            update_values(g["tracker_sheet_id"], f"{PENDING}!O{rownum}", [["Published"]])
            append_values(g["tracker_sheet_id"], "Catalog!A:J", [[
                d["name"], slug, d.get("anime_internal", ""), pu, du,
                money(prices["11x14"]), money(prices["16x20"]), money(prices["digital"]), pid, today]])
            log("live.published", design=slug, physical=phys, digital=dig)
            note(f"Publish: {d['name']} is LIVE. Physical {pu} · Digital {du}")
        except RuntimeError as e:
            note(f"Publish: {slug} FAILED: {e}")
    if not acted:
        note("Publish: no rows marked Approved.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["login", "drafts", "publish", "all"])
    a = ap.parse_args()
    note(f"Mode: DRY_RUN={'true' if dry_run() else 'false'}")
    steps = {"login": [cmd_login], "drafts": [cmd_drafts], "publish": [cmd_publish],
             "all": [cmd_login, cmd_drafts, cmd_publish]}[a.cmd]
    for s in steps:
        s()
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a") as f:
            f.write("## SubtleAnimeArt live run\n\n" + "\n".join(f"- {x}" for x in SUMMARY) + "\n")
    if any("FAILED" in x for x in SUMMARY):
        sys.exit(1)  # makes GitHub email you about the failed run


if __name__ == "__main__":
    main()
