#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Side-by-side reference vs render sheets (Pillow). Run on the box or anywhere with Pillow:
  python compare_refs.py --shots <dir with CAM_*.png + manifest.json> --refs <refs dir> --out compare/
Also prints simple luminance / saturation stats so the grade can be matched numerically."""
import argparse, json, os
from PIL import Image, ImageDraw, ImageStat

def stats(im):
    hsv = im.convert("HSV"); st = ImageStat.Stat(hsv)
    l = ImageStat.Stat(im.convert("L"))
    return dict(lum=round(l.mean[0], 1), lum_sd=round(l.stddev[0], 1), sat=round(st.mean[1], 1))

def fit(im, h):
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", required=True); ap.add_argument("--refs", required=True)
    ap.add_argument("--out", default="compare"); ap.add_argument("--height", type=int, default=720)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    man_p = os.path.join(a.shots, "manifest.json")
    shots = json.load(open(man_p, encoding="utf-8")) if os.path.exists(man_p) else \
        [dict(name=os.path.splitext(f)[0], ref=None) for f in sorted(os.listdir(a.shots)) if f.endswith(".png")]
    report = []
    for s in shots:
        rp = os.path.join(a.shots, s["name"] + ".png")
        if not os.path.exists(rp):
            print("missing render", rp); continue
        ren = Image.open(rp).convert("RGB")
        ref = None
        if s.get("ref"):
            cands = [f for f in os.listdir(a.refs) if f.startswith(os.path.splitext(s["ref"])[0])]
            if cands:
                ref = Image.open(os.path.join(a.refs, cands[0])).convert("RGB")
        tiles = [("RENDER " + s["name"], fit(ren, a.height))]
        if ref is not None:
            tiles.insert(0, ("REF " + s["ref"], fit(ref, a.height)))
        W = sum(t[1].width for t in tiles) + 10 * (len(tiles) + 1)
        sheet = Image.new("RGB", (W, a.height + 50), (24, 24, 26)); d = ImageDraw.Draw(sheet); x = 10
        row = dict(name=s["name"], render=stats(ren))
        if ref is not None:
            row["ref"] = stats(ref)
        for label, im in tiles:
            sheet.paste(im, (x, 40)); d.text((x, 12), label, fill=(230, 230, 230)); x += im.width + 10
        sheet.save(os.path.join(a.out, "cmp_%s.jpg" % s["name"]), quality=90)
        report.append(row); print(row)
    json.dump(report, open(os.path.join(a.out, "compare_stats.json"), "w"), indent=2)

if __name__ == "__main__":
    main()
