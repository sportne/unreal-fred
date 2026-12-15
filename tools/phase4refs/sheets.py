"""Verification contact sheets: each panel = photo thumbnail + mini-map (footprints, camera, field of view,
numbered candidate units) + caption (title, date, licence, candidate ids/addresses). Used by the reviewer to verify
associations by eye; decisions go to verify.py. Local only: Saved/phase4c/references/sheets/.

  python tools/phase4refs/sheets.py [--source commons] [--start 0] [--count 6] [--ids C123,C456] [--zone play]
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

PW, PH, MW = 600, 400, 300
COLORS = [(230, 25, 75), (60, 180, 75), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240), (240, 50, 230), (128, 128, 0)]


def font(sz):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def panel(s, inv_by, polys_near, img_path, md):
    P = Image.new("RGB", (PW + MW, PH + 110), (250, 250, 250))
    d = ImageDraw.Draw(P)
    if img_path.exists():
        im = Image.open(img_path).convert("RGB")
        im.thumbnail((PW, PH))
        P.paste(im, ((PW - im.width) // 2, (PH - im.height) // 2))
    else:
        d.text((20, 20), "image not downloaded", fill=(200, 0, 0), font=font(18))
    # mini map (200 m square) drawn on its own canvas so footprints never spill over the photo
    cx, cy = s["camera_local"]
    sc = MW / 200.0
    ox, oy = 0, 0
    Mp = Image.new("RGB", (MW, MW), (235, 235, 228))
    pd = d
    d = ImageDraw.Draw(Mp)

    def T(x, y):
        return ox + MW / 2 + (x - cx) * sc, oy + MW / 2 - (y - cy) * sc
    cand = [c["unit"] for c in s["candidates"] if c["photo_target"]][:8]
    for uid, fp in polys_near:
        col = COLORS[cand.index(uid) % 8] if uid in cand else (170, 170, 170)
        d.polygon([T(x, y) for x, y in fp], fill=col if uid in cand else (205, 205, 200), outline=(90, 90, 90))
    for k, uid in enumerate(cand):
        u = inv_by[uid]
        x, y = T(*u["centroid"])
        d.text((x - 4, y - 8), str(k + 1), fill=(0, 0, 0), font=font(15))
    h = s.get("heading")
    if h is not None:
        for a in (h - 33, h + 33):
            r = math.radians(a)
            d.line([T(cx, cy), T(cx + 90 * math.sin(r), cy + 90 * math.cos(r))], fill=(0, 0, 0), width=2)
    d.ellipse([T(cx, cy)[0] - 5, T(cx, cy)[1] - 5, T(cx, cy)[0] + 5, T(cx, cy)[1] + 5], fill=(0, 0, 0))
    d.text((ox + 4, oy + 2), "N^ 200 m", fill=(0, 0, 0), font=font(12))
    P.paste(Mp, (PW, 0))
    d = pd
    # captions
    f = font(14)
    d.text((6, PH + 2), f"{s['photo_id']}  {s['title'][5:95]}", fill=(0, 0, 0), font=f)
    d.text((6, PH + 20), f"date {str(md.get('date'))[:19]}  {md.get('license')}  heading {h}  "
                         f"{'(pos = object loc.)' if s.get('camera_is_object_location') else ''}", fill=(60, 60, 60), font=f)
    y = PH + 38
    for k, uid in enumerate(cand[:8]):
        u = inv_by[uid]
        c = next(c for c in s["candidates"] if c["unit"] == uid)
        txt = f"{k + 1} {uid.replace('B:', '')} {', '.join(u.get('addresses', [])[:2])[:40]} | {c['dist_m']}m r{c['rays']} " \
              f"{'F' if c['facade_facing'] else '-'} {'+'.join(e.split(':')[0][:6] for e in c['evidence'])}"
        d.text((6 + (k % 2) * (PW + MW) // 2, y + (k // 2) * 17), txt[:62], fill=COLORS[k % 8], font=font(13))
    return P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="commons")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, default=4)
    ap.add_argument("--ids", default="")
    ap.add_argument("--zone", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--queue", action="store_true", help="next undecided photos, one per uncovered unit")
    ap.add_argument("--heading-only", action="store_true")
    ap.add_argument("--text-only", action="store_true", help="only photos whose title/description names an address or place")
    a = ap.parse_args()
    D = rc.REFS / a.source
    sel = rc.read_json(D / "selection.json")["selected"]
    md = rc.read_json(D / "meta.json", {})
    inv = rc.read_json(rc.REFS / "inventory/buildings.json")["units"]
    by = {u["id"]: u for u in inv}
    if a.queue:
        # next undecided photos whose best target candidate has no verified/partial photo yet (one photo per unit)
        import verify
        dec = verify.load()
        decided = {p for (p, u) in dec}
        done_units = {u for (p, u), r in dec.items() if r["decision"] in ("verified", "partial")}
        q, taken = [], set()
        import re
        # personal photo-a-day / event series and road-survey 'View <dir> along' shots (headings unreliable): last
        diary = re.compile(r"\b20\d\d-36[56]-\d+|Daily Shoot|150th Anniversary|\d\d \d\d \d\d View (north|south|east|west)", re.I)
        sel = sorted(sel, key=lambda s: bool(diary.search(s["title"])))
        for s in sel:
            if s["photo_id"] in decided or not (D / "img" / f"{s['photo_id']}.jpg").exists():
                continue
            tc = [c for c in s["candidates"] if c["photo_target"] and (not a.zone or c["zone"] == a.zone)]
            if a.heading_only and s.get("heading") is None:
                continue
            if a.text_only and not any(e.startswith(("address_text", "place_text")) for c in s["candidates"] for e in c["evidence"]):
                continue
            if not tc:
                continue
            top = tc[0]["unit"]
            if top in done_units or top in taken:
                continue
            taken.add(top)
            q.append(s)
        sel = q
    elif a.ids:
        want = a.ids.split(",")
        sel = [s for s in sel if s["photo_id"] in want]
    elif a.zone:
        sel = [s for s in sel if any(c["zone"] == a.zone and c["photo_target"] for c in s["candidates"])]
    sel = [s for s in sel if (D / "img" / f"{s['photo_id']}.jpg").exists()]
    sel = sel[a.start:a.start + a.count]
    import numpy as np
    cent = np.array([u["centroid"] for u in inv])
    panels = []
    for s in sel:
        cx, cy = s["camera_local"]
        near = np.where((abs(cent[:, 0] - cx) < 140) & (abs(cent[:, 1] - cy) < 140))[0]
        polys = [(inv[k]["id"], inv[k]["footprint_local"]) for k in near if inv[k]["kind"] not in ("source_replaced", "source_no_mass")]
        polys.sort(key=lambda t: by[t[0]]["kind"] == "storefront")
        panels.append(panel(s, by, polys, D / "img" / f"{s['photo_id']}.jpg", md.get(s["title"], {})))
    if not panels:
        print("no panels")
        return
    W, H = panels[0].size
    cols = 1 if len(panels) == 1 else 2
    rows = math.ceil(len(panels) / cols)
    sheet = Image.new("RGB", (W * cols, H * rows), (255, 255, 255))
    for k, p in enumerate(panels):
        sheet.paste(p, ((k % cols) * W, (k // cols) * H))
    out = rc.REFS / "sheets" / f"{a.name or a.source}_{a.zone or 'all'}_{a.start:04d}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=82)
    print(out, [s["photo_id"] for s in sel])


if __name__ == "__main__":
    main()
