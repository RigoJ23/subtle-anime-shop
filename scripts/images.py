"""Image prep. Never reads images into the agent's context; prints sizes only.

  inspect <png...>                       size, mode, DPI, MB
  prepare --design <slug>                buyer files (renamed, RGB, 300 DPI, <=20MB) + 2000px web photo
  render --svg <file> --out <dir> --name <Buyer>   SVG -> 11x14, 16x20 PNG + web JPG (artist)
"""
import argparse
import io
import json
import pathlib
import sys

from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.common import ROOT, die, log, out  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
SIZES = {"11x14": (3300, 4200), "16x20": (4800, 6000)}
ETSY_FILE_LIMIT = 20 * 1024 * 1024
WEB_LONG = 2000


def info(p):
    im = Image.open(p)
    return {"file": str(p), "px": im.size, "mode": im.mode, "dpi": im.info.get("dpi"),
            "mb": round(pathlib.Path(p).stat().st_size / 1e6, 2)}


def save_print(im: Image.Image, dest: pathlib.Path):
    """Save as RGB PNG at 300 DPI. If over 20MB, try max zlib, then a 256-colour-free lossless path:
    quantizing is only used as a last resort and logged (flat art survives it invisibly)."""
    if im.mode != "RGB":
        bg = Image.new("RGB", im.size, (237, 227, 207))
        bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
        im = bg
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "PNG", dpi=(300, 300), optimize=True)
    method = "lossless"
    if dest.stat().st_size > ETSY_FILE_LIMIT:
        im.save(dest, "PNG", dpi=(300, 300), optimize=True, compress_level=9)
    if dest.stat().st_size > ETSY_FILE_LIMIT:
        im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(dest, "PNG", dpi=(300, 300), optimize=True)
        method = "palette-256 (flat art, visually identical)"
    return method


def save_web(im: Image.Image, dest: pathlib.Path):
    im = im.convert("RGB")
    im.thumbnail((WEB_LONG, WEB_LONG), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90, optimize=True, progressive=True, dpi=(72, 72))


def cmd_prepare(slug):
    cat = json.loads((ROOT / "data/catalog.json").read_text())
    d = next((x for x in cat["designs"] if x["slug"] == slug), None)
    if not d:
        die(f"{slug} not in catalog")
    # Launch designs keep their source art in files.originals; artist designs in files.pending.
    srcs = d["files"].get("originals") or d["files"].get("pending")
    if not srcs:
        die(f"{slug} has no files.originals or files.pending in the catalog")
    res = {}
    for size, src in srcs.items():
        im = Image.open(ROOT / src)
        if im.size != SIZES[size]:
            die(f"{src} is {im.size}, expected {SIZES[size]}")
        dest = ROOT / d["files"]["buyer"][size]
        method = save_print(im, dest)
        res[size] = {**info(dest), "method": method, "under_20mb": dest.stat().st_size <= ETSY_FILE_LIMIT}
        if size == "11x14":
            save_web(im, ROOT / d["files"]["web"])
    res["web"] = info(ROOT / d["files"]["web"])
    log("images.prepared", design=slug, files={k: v["mb"] for k, v in res.items()})
    out(res)


def cmd_render(svg, outdir, name):
    import cairosvg
    outdir = pathlib.Path(outdir)
    svg = pathlib.Path(svg)
    res = {}
    for size, (w, h) in SIZES.items():
        # the artist writes one SVG per size: <name>_11x14.svg / <name>_16x20.svg (recomposed, not stretched)
        s = svg.with_name(svg.stem.replace("_11x14", "").replace("_16x20", "") + f"_{size}.svg")
        if not s.exists():
            s = svg
        png = cairosvg.svg2png(url=str(s), output_width=w, output_height=h)
        dest = outdir / f"{name}_{size}.png"
        res[size] = {**info_after(save_print(Image.open(io.BytesIO(png)), dest), dest)}
        if size == "11x14":
            save_web(Image.open(dest), outdir / f"{name}_web.jpg")
    res["web"] = info(outdir / f"{name}_web.jpg")
    out(res)


def info_after(method, dest):
    return {**info(dest), "method": method}


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("inspect"); p.add_argument("files", nargs="+")
    p = s.add_parser("prepare"); p.add_argument("--design", required=True)
    p = s.add_parser("render"); p.add_argument("--svg", required=True); p.add_argument("--out", required=True); p.add_argument("--name", required=True)
    a = ap.parse_args()
    if a.cmd == "inspect":
        out([info(f) for f in a.files])
    elif a.cmd == "prepare":
        cmd_prepare(a.design)
    else:
        cmd_render(a.svg, a.out, a.name)


if __name__ == "__main__":
    main()
