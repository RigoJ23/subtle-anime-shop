"""Block anime / character / trademark terms in buyer-facing text and file names.

  python scripts/ipcheck.py --text "some title"     # or
  python scripts/ipcheck.py --file description.txt  # or
  python scripts/ipcheck.py --catalog               # every buyer-facing field in data/catalog.json
Exit code 1 if anything is found.
Generic words that fans also use ("straw hat", "ramen", "ninja", "world tree") are allowed on purpose.
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, out  # noqa: E402

BLOCK = [
    # series names
    "naruto", "boruto", "shippuden", "dragon ball", "dragonball", "dbz", "one piece", "onepiece", "hunter x hunter",
    "hunterxhunter", "hxh", "toei", "shueisha", "toriyama", "oda", "kishimoto", "togashi", "crunchyroll", "funimation",
    # characters
    "luffy", "zoro", "nami", "sanji", "usopp", "chopper", "robin", "franky", "brook", "jinbe", "shanks", "ace", "sabo",
    "buggy", "law", "kaido", "big mom", "whitebeard", "blackbeard", "mihawk",
    "sasuke", "sakura", "kakashi", "hinata", "itachi", "jiraiya", "tsunade", "gaara", "madara", "obito", "minato",
    "kurama", "orochimaru", "ichiraku", "hokage", "konoha", "akatsuki", "sharingan", "rasengan", "uchiha", "uzumaki",
    "goku", "vegeta", "gohan", "piccolo", "frieza", "freeza", "trunks", "krillin", "bulma", "cell", "majin", "buu",
    "kame house", "kamehameha", "shenron", "super saiyan", "saiyan", "capsule corp", "nimbus", "korin",
    "gon", "killua", "kurapika", "leorio", "hisoka", "netero", "ging", "chimera ant", "phantom troupe", "nen", "zoldyck",
    "greed island", "yorknew", "meruem",
    # in-show terms
    "straw hat pirates", "thousand sunny", "going merry", "grand line", "devil fruit", "jolly roger", "dragon balls",
    "hidden leaf", "leaf village", "ramen ichiraku", "hunter exam",
    # marks
    "shonen jump", "jump comics",
]
# short words that are real English words get whole-word matching only
WHOLE = {"ace", "law", "cell", "nami", "robin", "brook", "oda", "gon", "nen", "buu", "ging", "korin", "nimbus", "franky",
         "chopper", "sakura", "hinata", "greed island", "trunks", "cell", "zoro", "goku"}
ALLOWED_PHRASES = ["straw hat", "ramen", "ninja", "world tree", "anime", "japanese", "manga"]


def scan(text: str):
    # split PascalCase / snake_case file names into words: GokuOrbs_11x14 -> "goku orbs 11x14"
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text).replace("_", " ")
    low = text.lower()
    hits = []
    for t in BLOCK:
        pat = r"(?<![a-z])" + re.escape(t) + r"(?![a-z])" if t in WHOLE or len(t) <= 4 else re.escape(t)
        # also catch PascalCase file names like LuffyHat_11x14.png
        squashed = re.sub(r"[^a-z]", "", low)
        if re.search(pat, low) or (t not in WHOLE and len(t) > 4 and t.replace(" ", "") in squashed):
            hits.append(t)
    return sorted(set(hits))


def catalog_fields():
    cat = json.loads((ROOT / "data/catalog.json").read_text())
    for d in cat["designs"]:
        L = d.get("listing", {})
        for kind in ("physical", "digital"):
            x = L.get(kind, {})
            yield d["slug"], f"{kind}.title", x.get("title", "")
            yield d["slug"], f"{kind}.description", x.get("description", "")
            for tag in x.get("tags", []):
                yield d["slug"], f"{kind}.tag", tag
        f = d.get("files", {})
        for p in list(f.get("buyer", {}).values()) + [f.get("web", "")]:
            yield d["slug"], "file_name", pathlib.Path(p).name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text"); ap.add_argument("--file"); ap.add_argument("--catalog", action="store_true")
    a = ap.parse_args()
    problems = []
    if a.text:
        problems += [{"field": "text", "hits": h} for h in [scan(a.text)] if h]
    if a.file:
        problems += [{"field": a.file, "hits": h} for h in [scan(pathlib.Path(a.file).read_text())] if h]
    if a.catalog:
        for slug, field, val in catalog_fields():
            h = scan(val)
            if h:
                problems.append({"design": slug, "field": field, "value": val[:80], "hits": h})
    out({"ok": not problems, "problems": problems})
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
