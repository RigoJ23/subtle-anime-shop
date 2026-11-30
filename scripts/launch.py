"""Turn data/launch/collection-01-listings.md into catalog.json entries, text copied exactly.

  python scripts/launch.py parse     # writes/updates the 3 launch designs in data/catalog.json
  python scripts/launch.py check     # titles <140, 13 tags <=20 chars, disclosure, IP check
  python scripts/launch.py crosslink --design <slug> --physical-url URL --digital-url URL
                                     # writes the final descriptions with real links to art/buyer/<slug>_*.txt
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, log, out  # noqa: E402
from scripts.ipcheck import scan  # noqa: E402

SRC = ROOT / "data/launch/collection-01-listings.md"
CAT = ROOT / "data/catalog.json"
DISCLOSURE = "Designed by me using AI tools as part of my process."
PH_DIGITAL = "[link to the digital listing]"
PH_PHYSICAL = "[link to the physical listing]"


def to_plain(md: str) -> str:
    """Etsy descriptions are plain text: drop markdown ** and * but keep the words exactly."""
    md = re.sub(r"\*\*(.+?)\*\*", r"\1", md)
    md = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", md)
    return md.strip()


def section(text, start, end_pat=r"\n---\n|\n## "):
    i = text.index(start) + len(start)
    m = re.search(end_pat, text[i:])
    return text[i: i + m.start()] if m else text[i:]


def parse():
    t = SRC.read_text()
    end_phys = to_plain(section(t, "## End block: physical listings\n"))
    end_dig = to_plain(section(t, "## End block: digital listings\n"))
    designs = []
    for m in re.finditer(r"## Design (\d+): (.+?)\n(.*?)(?=\n---\n|\Z)", t, re.S):
        n, name, body = int(m.group(1)), m.group(2).strip(), m.group(3)
        internal = re.search(r"\*\*Internal:\*\* (.+?)\.", body).group(1)
        src = re.search(r"`art/originals/(.+?)_\*`", body).group(1)
        buyer = re.findall(r"`([A-Za-z]+_(?:11x14|16x20)\.png)`", body)
        ptitle = re.search(r"\*\*Physical title:\*\* (.+)", body).group(1).strip()
        dtitle = re.search(r"\*\*Digital title:\*\* (.+)", body).group(1).strip()
        tags = [x.strip() for x in re.search(r"\*\*Tags \(physical\):\*\* (.+)", body).group(1).split(",")]
        swap = re.search(r'\(Digital: swap "(.+?)" for "(.+?)"\)', body)
        dtags = [swap.group(2) if x == swap.group(1) else x for x in tags]
        art = body.split("**Description (art part):**", 1)[1].strip()
        stem = buyer[0].split("_")[0]
        slug = re.sub(r"(?<!^)(?=[A-Z])", "-", stem).lower()
        designs.append({
            "slug": slug, "number": n, "name": name, "collection": "Collection 01",
            "anime_internal": internal, "concept_internal": f"{name} ({internal})",
            "status": "launch-pending",
            "files": {
                "originals": {s: f"art/originals/{src}_{s}.png" for s in ("11x14", "16x20")},
                "buyer": {s: f"art/buyer/{stem}_{s}.png" for s in ("11x14", "16x20")},
                "web": f"art/web/{stem}_web.jpg",
            },
            "listing": {
                "physical": {"title": ptitle, "tags": tags, "description": f"{art}\n\n{end_phys}"},
                "digital": {"title": dtitle, "tags": dtags, "description": f"{art}\n\n{end_dig}"},
            },
            "printify_product_id": None, "etsy_physical_listing_id": None, "etsy_digital_listing_id": None,
        })
    cat = json.loads(CAT.read_text()) if CAT.exists() else {"designs": []}
    by = {d["slug"]: d for d in cat["designs"]}
    for d in designs:
        old = by.get(d["slug"], {})
        for k in ("printify_product_id", "etsy_physical_listing_id", "etsy_digital_listing_id", "status", "links", "costs"):
            if old.get(k):
                d[k] = old[k]
        by[d["slug"]] = {**old, **d}
    cat["designs"] = sorted(by.values(), key=lambda x: (x.get("collection", ""), x.get("number", 99)))
    CAT.write_text(json.dumps(cat, indent=2, ensure_ascii=False) + "\n")
    log("launch.parsed", designs=[d["slug"] for d in designs])
    return designs


def check():
    cat = json.loads(CAT.read_text())
    rep = []
    for d in cat["designs"]:
        for kind in ("physical", "digital"):
            L = d["listing"][kind]
            issues = []
            if len(L["title"]) >= 140: issues.append(f"title {len(L['title'])} chars")
            if len(L["tags"]) != 13: issues.append(f"{len(L['tags'])} tags")
            issues += [f"tag too long: {t} ({len(t)})" for t in L["tags"] if len(t) > 20]
            if not L["description"].rstrip().endswith(DISCLOSURE): issues.append("AI disclosure not last line")
            hits = scan(L["title"] + " " + " ".join(L["tags"]) + " " + L["description"])
            if hits: issues.append(f"IP terms: {hits}")
            for f in list(d["files"]["buyer"].values()) + [d["files"]["web"]]:
                if scan(pathlib.Path(f).name): issues.append(f"file name: {f}")
            rep.append({"design": d["slug"], "kind": kind, "title_len": len(L["title"]),
                        "tags": len(L["tags"]), "ok": not issues, "issues": issues})
    return rep


def crosslink(slug, phys_url, dig_url):
    cat = json.loads(CAT.read_text())
    d = next(x for x in cat["designs"] if x["slug"] == slug)
    p = d["listing"]["physical"]["description"].replace(PH_DIGITAL, dig_url)
    g = d["listing"]["digital"]["description"].replace(PH_PHYSICAL, phys_url)
    outdir = ROOT / "data/launch/final"
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"{slug}_physical.txt").write_text(p)
    (outdir / f"{slug}_digital.txt").write_text(g)
    return {"physical": str((outdir / f'{slug}_physical.txt').relative_to(ROOT)),
            "digital": str((outdir / f'{slug}_digital.txt').relative_to(ROOT))}


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    s.add_parser("parse"); s.add_parser("check")
    p = s.add_parser("crosslink"); p.add_argument("--design", required=True)
    p.add_argument("--physical-url", required=True); p.add_argument("--digital-url", required=True)
    a = ap.parse_args()
    if a.cmd == "parse":
        out([{"slug": d["slug"], "physical_title": d["listing"]["physical"]["title"]} for d in parse()])
    elif a.cmd == "check":
        out(check())
    else:
        out(crosslink(a.design, a.physical_url, a.digital_url))


if __name__ == "__main__":
    main()
