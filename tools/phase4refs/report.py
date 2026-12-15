"""B1 step 4: crosswalk, attribution, coverage reports, gap list/map and a local coverage viewer.

Reads the inventory, local photo list, Commons selection/meta/downloads and verification decisions. Writes:
  Saved/phase4c/references/crosswalk.json, crosswalk.csv     photo <-> unit rows with status (verified/partial/candidate/rejected)
  Saved/phase4c/references/attribution.csv, attribution.md  every stored photo: author, licence, source page, dates
  Saved/phase4c/references/coverage.json                     per-unit status + summary by zone/kind
  Saved/phase4c/references/gaps.csv                          photo targets without verified coverage, ordered for fieldwork
  docs/phase4c/references/gap_map.png, viewer.html, README.md (local review; links into Saved/, not portable)
Statuses per unit (best wins): verified > partial > existing_local (pre-B1 evidence links, authored block only) >
candidate (geometry/text only, not looked at) > missing.
"""
import csv
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402
import verify  # noqa: E402

RANK = {"verified": 4, "partial": 3, "existing_local": 2, "candidate": 1, "missing": 0}


def main():
    inv = rc.read_json(rc.REFS / "inventory/buildings.json")["units"]
    by = {u["id"]: u for u in inv}
    local = rc.read_json(rc.REFS / "local/local_photos.json", {}).get("photos", [])
    C = rc.REFS / "commons"
    sel = rc.read_json(C / "selection.json", {}).get("selected", [])
    md = rc.read_json(C / "meta.json", {})
    dec = verify.load()
    unusable = {p for (p, u), r in dec.items() if u == "*" and r["decision"] in ("photo_unusable", "mislocated")}
    rows = []
    status = {u["id"]: dict(status="missing", photos=[]) for u in inv if u["photo_target"]}

    def bump(uid, st, pid):
        if uid not in status:
            return
        s = status[uid]
        if RANK[st] > RANK[s["status"]]:
            s["status"] = st
        s["photos"].append(dict(photo=pid, status=st))

    for p in local:
        for uid in p["links"]:
            rows.append(dict(photo=p["id"], source="local_existing", unit=uid, status="existing_local", path=p["path"],
                             evidence=p["link_basis"], score=None))
            bump(uid, "existing_local", p["id"])
    downloaded = set()
    for s in sel:
        img = C / "img" / f"{s['photo_id']}.jpg"
        have = img.exists()
        if have:
            downloaded.add(s["photo_id"])
        for c in s["candidates"]:
            if not c["photo_target"]:
                continue
            d = dec.get((s["photo_id"], c["unit"]))
            if s["photo_id"] in unusable and not d:
                st = "rejected"
            elif d:
                st = {"verified": "verified", "partial": "partial"}.get(d["decision"], "rejected" if d["decision"] == "rejected" else "candidate")
            else:
                st = "candidate"
            rows.append(dict(photo=s["photo_id"], source="wikimedia_commons", unit=c["unit"], status=st,
                             decision=d["decision"] if d else None, note=d.get("note") if d else None,
                             path=str(img.relative_to(rc.ROOT)).replace("\\", "/") if have else None,
                             evidence="+".join(c["evidence"]), score=c["score"], dist_m=c["dist_m"], facade_facing=c["facade_facing"]))
            if st != "rejected" and (have or st in ("verified", "partial")):
                bump(c["unit"], st, s["photo_id"])
    # decisions for units that the selector did not list (manual additions)
    listed = {(r["photo"], r["unit"]) for r in rows}
    for (p, u), d in dec.items():
        if u != "*" and (p, u) not in listed and d["decision"] in ("verified", "partial"):
            rows.append(dict(photo=p, source="wikimedia_commons", unit=u, status=d["decision"], decision=d["decision"],
                             note=d.get("note"), path=f"Saved/phase4c/references/commons/img/{p}.jpg", evidence="manual", score=None))
            bump(u, d["decision"], p)
    rc.write_json(rc.REFS / "crosswalk.json", dict(generated=rc.now(), rows=rows), indent=None)
    with open(rc.REFS / "crosswalk.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["photo", "source", "unit", "status", "decision", "note", "path", "evidence", "score", "dist_m", "facade_facing"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    # attribution for every stored photo
    att = []
    selected_ids = {s["photo_id"] for s in sel}
    for side in sorted((C / "img").glob("*.json")) if (C / "img").exists() else []:
        sj = rc.read_json(side)
        m = md.get(sj["title"], {})
        att.append(dict(photo=sj["photo_id"], title=sj["title"], author=m.get("artist") or sj.get("artist"), license=sj.get("license"),
                        license_url=sj.get("license_url"), source_page=sj.get("page"), date_taken=sj.get("date"), uploaded=m.get("uploaded"),
                        retrieved=sj.get("retrieved"), sha256=sj.get("sha256"), in_selection=sj["photo_id"] in selected_ids,
                        file=f"Saved/phase4c/references/commons/img/{sj['photo_id']}.jpg"))
    for p in local:
        att.append(dict(photo=p["id"], title=p.get("subject"), author=p.get("credit"), license=p["rights"], license_url=None,
                        source_page="; ".join(p["notes"]), date_taken=p.get("date"), uploaded=None, retrieved="before B1 (existing local)",
                        sha256=p["sha256"], in_selection=None, file=p["path"]))
    with open(rc.REFS / "attribution.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(att[0].keys()) if att else ["photo"])
        w.writeheader()
        w.writerows(att)
    lic = Counter(a["license"] for a in att if not str(a["photo"]).startswith(("R", "L")))
    with open(rc.REFS / "attribution.md", "w", encoding="utf-8") as f:
        f.write("# B1 reference photographs · attribution (local only, never redistribute or package)\n\n")
        f.write(f"Generated {rc.now()}. Wikimedia Commons files keep their own licences; credit the author and licence if any image is ever shown outside this machine. Existing pre-B1 local images have unverified reuse rights.\n\n")
        f.write("Commons licences: " + ", ".join(f"{k} ({v})" for k, v in lic.most_common()) + "\n\n")
        f.write("| Photo | Author | Licence | Taken | Source |\n|---|---|---|---|---|\n")
        for a in att:
            f.write(f"| {a['photo']} | {str(a['author'])[:60]} | {a['license']} | {str(a['date_taken'])[:10]} | {a['source_page']} |\n")
    # coverage summary
    summ = defaultdict(Counter)
    for uid, s in status.items():
        u = by[uid]
        z = u["zone"]
        summ[z]["targets"] += 1
        summ[z][s["status"]] += 1
        if u["street_facing"] and not u["minor"]:
            summ[z + "_street_facing"]["targets"] += 1
            summ[z + "_street_facing"][s["status"]] += 1
        if u["kind"] in ("authored", "storefront"):
            summ[f"{z}_{u['kind']}"]["targets"] += 1
            summ[f"{z}_{u['kind']}"][s["status"]] += 1
    photos_stored = len(list((C / "img").glob("*.jpg"))) if (C / "img").exists() else 0
    out = dict(generated=rc.now(), photos=dict(commons_discovered=len(rc.read_json(C / "discovered.json", {})), commons_described=len(md),
                                              commons_selected=len(sel), commons_selected_stored=len(downloaded),
                                              commons_stored_total=photos_stored, local_existing=len(local),
                                              decisions=len(dec), photos_unusable=len(unusable),
                                              photos_with_verified_link=len({r["photo"] for r in rows if r["status"] == "verified"})),
               summary={k: dict(v) for k, v in sorted(summ.items())},
               units={uid: s for uid, s in status.items() if s["status"] != "missing"})
    rc.write_json(rc.REFS / "coverage.json", out, indent=1)
    # gaps for fieldwork: missing or candidate-only photo targets, playable street-facing first, grouped by street
    gaps = []
    for uid, s in status.items():
        if s["status"] in ("verified", "partial"):
            continue
        u = by[uid]
        fr = u.get("frontage") or {}
        gaps.append(dict(unit=uid, zone=u["zone"], kind=u["kind"], status=s["status"], priority=u["priority"], street=fr.get("street"),
                         addresses="; ".join(u.get("addresses", [])[:3]), names="; ".join(u.get("place_names", [])[:2]),
                         street_facing=u["street_facing"], minor=u["minor"], lon=u["lonlat"][0], lat=u["lonlat"][1],
                         stand_facing_deg=(fr.get("facing_deg", 0) + 180) % 360 if fr else None))
    gaps.sort(key=lambda g: (g["priority"], g["street"] or "~", g["addresses"]))
    with open(rc.REFS / "gaps.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(gaps[0].keys()))
        w.writeheader()
        w.writerows(gaps)
    gap_map(inv, status)
    viewer(inv, status, rows, sel, md, local, out)
    print(json.dumps(out["photos"]))
    for k, v in out["summary"].items():
        print(k, dict(v))


COL = {"verified": (0, 150, 60), "partial": (120, 200, 80), "existing_local": (70, 120, 230), "candidate": (245, 170, 30),
       "missing": (215, 60, 60), None: (190, 190, 190)}


def gap_map(inv, status):
    from PIL import Image, ImageDraw
    import shapely
    reg = rc.world_regions()
    world = shapely.union_all([reg["playable_draft"], reg["scenery_near"], reg["scenery_far"]])
    x0, y0, x1, y1 = world.bounds
    S = 0.35   # px per m
    W, H = int((x1 - x0) * S) + 20, int((y1 - y0) * S) + 60
    im = Image.new("RGB", (W, H), (250, 250, 247))
    d = ImageDraw.Draw(im)

    def T(x, y):
        return 10 + (x - x0) * S, 50 + (y1 - y) * S
    for name, fill in (("scenery_far", (236, 236, 236)), ("scenery_near", (226, 230, 236)), ("playable_draft", (214, 230, 214))):
        for g in shapely.get_parts(reg[name]):
            if g.geom_type == "Polygon":
                d.polygon([T(*c) for c in g.exterior.coords], fill=fill)
    for u in inv:
        st = status.get(u["id"], {}).get("status") if u["photo_target"] else None
        if u["kind"] in ("source_replaced", "source_no_mass") or (u.get("storefronts") and not u["photo_target"]):
            continue
        d.polygon([T(*c) for c in u["footprint_local"]], fill=COL[st])
    x = 10
    for k in ("verified", "partial", "existing_local", "candidate", "missing"):
        d.rectangle([x, 12, x + 14, 26], fill=COL[k])
        d.text((x + 18, 13), k, fill=(0, 0, 0))
        x += 120
    d.text((x, 13), "green = playable, blue = near scenery, grey = far scenery. Not for publication.", fill=(0, 0, 0))
    rc.DOCS.mkdir(parents=True, exist_ok=True)
    im.save(rc.DOCS / "gap_map.png")
    # downtown zoom
    cx, cy, R, S2 = 300.0, -300.0, 1100.0, 1.1
    im2 = Image.new("RGB", (int(2 * R * S2), int(2 * R * S2)), (250, 250, 247))
    d2 = ImageDraw.Draw(im2)

    def T2(x, y):
        return (x - cx + R) * S2, (cy + R - y) * S2
    for u in inv:
        if abs(u["centroid"][0] - cx) > R or abs(u["centroid"][1] - cy) > R:
            continue
        if u["kind"] in ("source_replaced", "source_no_mass") or (u.get("storefronts") and not u["photo_target"]):
            continue
        st = status.get(u["id"], {}).get("status") if u["photo_target"] else None
        d2.polygon([T2(*c) for c in u["footprint_local"]], fill=COL[st], outline=(255, 255, 255))
    im2.save(rc.DOCS / "gap_map_downtown.png")


def viewer(inv, status, rows, sel, md, local, out):
    """Single local HTML page: SVG map of photo targets coloured by status; click -> photos and attribution."""
    import shapely
    by = {u["id"]: u for u in inv}
    photos = {}
    for s in sel:
        if (rc.REFS / "commons/img" / f"{s['photo_id']}.jpg").exists():
            m = md[s["title"]]
            photos[s["photo_id"]] = dict(src=f"../../../Saved/phase4c/references/commons/img/{s['photo_id']}.jpg", title=s["title"][5:],
                                         page=m.get("page"), lic=m.get("license"), author=(m.get("artist") or "")[:80], date=(m.get("date") or "")[:10])
    for p in local:
        photos[p["id"]] = dict(src="../../../" + p["path"], title=p.get("subject") or p["path"], page=None, lic=p["rights"][:60],
                               author=p.get("credit"), date=p.get("date"))
    links = defaultdict(list)
    for r in rows:
        if r["status"] != "rejected" and r["photo"] in photos:
            links[r["unit"]].append([r["photo"], r["status"]])
    xs = [u["centroid"][0] for u in inv]
    ys = [u["centroid"][1] for u in inv]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    paths = []
    for u in inv:
        if not u["photo_target"]:
            continue
        st = status[u["id"]]["status"]
        c = "#%02x%02x%02x" % COL[st]
        pts = " ".join(f"{x - x0:.1f},{y1 - y:.1f}" for x, y in shapely.Polygon(u["footprint_local"]).simplify(0.8).exterior.coords)
        paths.append(f'<polygon points="{pts}" fill="{c}" data-id="{html.escape(u["id"])}"/>')
    meta = {u["id"]: dict(k=u["kind"], z=u["zone"], a=u.get("addresses", [])[:3], n=u.get("place_names", [])[:2], l=u.get("label"),
                          s=(u.get("frontage") or {}).get("street"), st=status[u["id"]]["status"]) for u in inv if u["photo_target"]}
    page = f"""<!doctype html><meta charset="utf-8"><title>B1 street-level reference coverage (local only)</title>
<style>body{{margin:0;font:13px sans-serif;display:flex;height:100vh}}#m{{flex:1;overflow:hidden;background:#f7f7f4}}
#p{{width:440px;overflow:auto;padding:8px;border-left:1px solid #ccc}}img{{max-width:100%}}polygon{{stroke:#fff;stroke-width:.3}}
polygon:hover{{stroke:#000;stroke-width:1.5}}.k span{{display:inline-block;width:12px;height:12px;margin:0 4px 0 10px}}</style>
<div id="m"><div class="k">{''.join(f'<span style="background:#%02x%02x%02x"></span>{k}' % COL[k] for k in RANK)} · drag to pan, wheel to zoom · PRIVATE local review, do not publish</div>
<svg id="s" width="100%" height="95%" viewBox="0 0 {x1 - x0:.0f} {y1 - y0:.0f}"><g id="g">{''.join(paths)}</g></svg></div>
<div id="p"><h3>B1 coverage</h3><pre>{html.escape(json.dumps(out['photos'], indent=1))}</pre><p>Click a building.</p></div>
<script>
const M={json.dumps(meta)},L={json.dumps(links)},P={json.dumps(photos)};
const s=document.getElementById('s');let vb=s.viewBox.baseVal,drag=null;
s.onwheel=e=>{{e.preventDefault();const f=e.deltaY>0?1.25:0.8,r=s.getBoundingClientRect(),
px=vb.x+(e.clientX-r.left)/r.width*vb.width,py=vb.y+(e.clientY-r.top)/r.height*vb.height;
vb.x=px-(px-vb.x)*f;vb.y=py-(py-vb.y)*f;vb.width*=f;vb.height*=f}};
s.onmousedown=e=>drag=[e.clientX,e.clientY];onmouseup=()=>drag=null;
s.onmousemove=e=>{{if(!drag)return;const r=s.getBoundingClientRect();vb.x-=(e.clientX-drag[0])/r.width*vb.width;
vb.y-=(e.clientY-drag[1])/r.height*vb.height;drag=[e.clientX,e.clientY]}};
s.onclick=e=>{{const id=e.target.dataset.id;if(!id)return;const m=M[id];let h=`<h3>${{id}}</h3><p>${{m.l||''}} ${{m.k}} · ${{m.z}} · ${{m.st}}<br>${{(m.a||[]).join('; ')}}<br>${{(m.n||[]).join('; ')}}<br>street: ${{m.s}}</p>`;
for(const [pid,st] of (L[id]||[])){{const p=P[pid];h+=`<p><b>${{pid}}</b> ${{st}}<br><img src="${{p.src}}" loading="lazy"><br>${{p.title}}<br>${{p.author||''}} · ${{p.lic||''}} · ${{p.date||''}} ${{p.page?`<a href="${{p.page}}">source</a>`:''}}</p>`}}
document.getElementById('p').innerHTML=h}};
</script>"""
    (rc.DOCS / "viewer.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
