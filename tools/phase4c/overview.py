"""Annotated whole-world overview: docs/phase4c/review/overview.html (self-contained) + overview.png.

Layers: hillshade, scenery tiers, playable draft, river/bank, boundary corridors, exits (by kind, owner gates),
coverage classes (100 m), authored ownership, seam, unresolved decisions. Everything is DRAFT/PROPOSED.
"""
import base64
import html
import io
import json

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

from common import DOCS, OUT, np, read_json
from grid import WORLD, dem_grid
from render import Map, hillshade

RV = DOCS / "review"
PX = 0.12  # px per m for the base map
KIND_COL = {"mainline_bridge": "#d7301f", "river_bridge": "#fc8d59", "rail_bridge": "#7f0000", "mainline": "#b30000",
            "road_at_grade": "#2b8cbe", "road_under": "#6a51a3", "road_over": "#9e9ac8", "ramp": "#cc4c02",
            "rail": "#252525", "trail": "#238b45"}
CLS_COL = {"built": None, "open_space": None, "open_or_streets": None, "water": None,
           "open_unverified": "#fdae61", "missing_buildings": "#d73027", "built_partial_gap": "#f46d43", "terrain_gap": "#a50026"}


def feats(path):
    return {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(path)["features"]}


def base_png():
    z, B, step = dem_grid(10)
    hs = hillshade(z, step)
    rgb = np.stack([hs * 150 + 90] * 3, -1)
    m = Map(WORLD, PX, bg=(255, 255, 255))
    m.raster(np.clip(rgb, 0, 255).astype(np.uint8))
    return m


def main():
    RV.mkdir(parents=True, exist_ok=True)
    bd = feats(OUT / "boundary/boundary_local.geojson")
    sc = feats(OUT / "boundary/scenery_local.geojson")
    own = feats(OUT / "protect/ownership_local.geojson")
    exits = read_json(OUT / "boundary/exits.json")
    rep = read_json(OUT / "boundary/boundary_report.json")
    srep = read_json(OUT / "boundary/scenery.json")
    cov = read_json(OUT / "coverage/coverage.json")
    grid = read_json(OUT / "coverage/grid.json")
    crd = read_json(OUT / "coordinates/coordinates.json")
    inv = read_json(OUT / "protect/inventory.json")
    gb = read_json(OUT / "greybox/report.json") if (OUT / "greybox/report.json").exists() else None

    m = base_png()
    m.geom(sc["scenery_far"], fill=(255, 237, 160, 70))
    m.geom(sc["scenery_near"], fill=(254, 196, 79, 80))
    m.geom(bd["river_nhd"], fill=(110, 160, 230, 200))
    m.geom(bd["playable_draft"], fill=(120, 200, 120, 70))
    m.geom(bd["corridor_us1"], fill=(215, 48, 31, 200), outline=(215, 48, 31), width=2)
    m.geom(bd["corridor_va3"], fill=(150, 40, 200, 200), outline=(150, 40, 200), width=2)
    m.geom(bd["river_reach"], fill=(60, 120, 220, 200))
    m.geom(bd["islands"], fill=(120, 200, 120, 220), outline=(0, 90, 0), width=1)
    m.geom(bd["bridge_far_approaches"], fill=(255, 120, 0, 200), outline=(160, 60, 0), width=1)
    m.geom(bd["under_deck_ground"], fill=(80, 80, 80, 160))
    m.geom(bd["far_shore_edge"], outline=(0, 200, 255), width=3)
    m.geom(bd["far_shore_uncertain"], outline=(255, 140, 0), width=5)
    m.geom(bd["near_bank"], outline=(0, 90, 160), width=1)
    m.geom(own["pilot_ring"], fill=(255, 0, 255, 200))
    # North arrow + scale bar
    m.d.line(m.px([(WORLD[0] + 300, WORLD[1] + 300), (WORLD[0] + 1300, WORLD[1] + 300)]), fill=(0, 0, 0), width=4)
    m.text((WORLD[0] + 300, WORLD[1] + 420), "1 km", font=m.small)
    m.d.line(m.px([(WORLD[0] + 300, WORLD[3] - 900), (WORLD[0] + 300, WORLD[3] - 300)]), fill=(0, 0, 0), width=4)
    m.text((WORLD[0] + 300, WORLD[3] - 220), "N (true at anchor)", font=m.small, anchor="mm")
    buf = io.BytesIO(); m.im.save(buf, "PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()

    W, H = m.W, m.H

    def P(x, y):
        return (x - WORLD[0]) * PX, (WORLD[3] - y) * PX

    def path(g):
        out = []
        for p in sh.get_parts(g):
            if p.geom_type == "Polygon":
                rings = [p.exterior, *p.interiors]
                out.append(" ".join("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in (P(*c) for c in r.coords)) + "Z" for r in rings))
            elif p.geom_type == "LineString":
                out.append("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in (P(*c) for c in p.coords)))
        return " ".join(out)

    svg = [f'<svg id="map" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">',
           f'<image href="data:image/png;base64,{b64}" x="0" y="0" width="{W}" height="{H}"/>']
    # coverage layer
    svg.append('<g id="lyr-coverage" style="display:none">')
    s = 100 * PX
    for c in grid:
        col = CLS_COL.get(c["cls"])
        if col:
            x, y = P(c["x"], c["y"] + 100)
            svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{col}" fill-opacity="0.55"><title>{c["cls"]} ({c["zone"]}) - {html.escape(c["fallback"])}; conf {c["confidence"]}</title></rect>')
    svg.append("</g>")
    # lidar workunit layer
    svg.append('<g id="lyr-lidar" style="display:none">')
    for c in grid:
        k = "+".join(sorted(x.split("_")[2] for x in c["lidar"])) or "none"
        col = {"2": "#1b9e77", "3": "#7570b3", "2+3": "#e7298a", "none": "#d95f02"}[k]
        x, y = P(c["x"], c["y"] + 100)
        svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{col}" fill-opacity="0.35"><title>LiDAR work units: {k}</title></rect>')
    svg.append("</g>")
    # ESTIMATED river bed depth (owner D3), 20 m cells, toggle
    import greybox
    river_full, rapids = greybox.river_water(bd)
    world = sh.union_all([bd["playable_draft"], sc["scenery_near"], sc["scenery_far"]])
    bed = greybox.build_bed(river_full, rapids, world.buffer(300))
    svg.append('<g id="lyr-bed" style="display:none">')
    s20 = 20 * PX
    reach = bd["river_reach"]
    x0, y0, x1, y1 = reach.bounds
    X, Y = np.meshgrid(np.arange(x0, x1, 20.0) + 10, np.arange(y0, y1, 20.0) + 10)
    X, Y = X.ravel(), Y.ravel()
    k = sh.contains_xy(reach, X, Y)
    D = greybox.bed_depth(np.c_[X[k], Y[k]])
    bed_cols = [(0.5, "#c6dbef"), (1.0, "#9ecae1"), (1.5, "#6baed6"), (2.0, "#3182bd"), (9, "#08519c")]
    for x, y, d in zip(X[k], Y[k], D):
        col = next(c for lim, c in bed_cols if d < lim)
        px, py = P(x - 10, y + 10)
        svg.append(f'<rect x="{px:.1f}" y="{py:.1f}" width="{s20:.1f}" height="{s20:.1f}" fill="{col}" fill-opacity="0.9"><title>ESTIMATED depth {d:.2f} m (no bathymetry)</title></rect>')
    svg.append("</g>")
    # far abutments (owner D1)
    rep_ab = rep.get("far_abutments", [])
    svg.append('<g id="lyr-abut">')
    for a in rep_ab:
        x, y = P(*a["abut_xy"])
        tip = html.escape(f'{a["bridge"]} far abutment: {a["evidence"]}; ground {a["ground_z_at_abutment"]} m NAVD88; deck width {a["deck_width"]}')
        svg.append(f'<rect x="{x - 6:.1f}" y="{y - 6:.1f}" width="12" height="12" fill="#ff7800" stroke="#000" stroke-width="1.5"><title>{tip}</title></rect>')
    svg.append("</g>")
    # ownership + seam layer (owner D4: block + streets + legacy street fixed; 2B silhouettes replaced by generated buildings)
    svg.append('<g id="lyr-own">')
    for nm, col in (("context_2B_temporary", "#bdbdbd"), ("legacy_street_2B_kept", "#1b7837"), ("visible_ground_authored", "#e7298a"), ("visible_buildings_authored", "#7b3294")):
        label = {"context_2B_temporary": "2B placeholder silhouettes - REPLACED by generated buildings (D4)",
                 "legacy_street_2B_kept": "legacy SM_RoadExtension street - kept fixed (D4)"}.get(nm, nm)
        svg.append(f'<path d="{path(own[nm])}" fill="{col}" fill-opacity="0.7" stroke="none"><title>{label}</title></path>')
    svg.append(f'<path d="{path(own["seam_outer"])}" fill="none" stroke="#000" stroke-width="1"><title>authored seam (outer edge)</title></path>')
    svg.append("</g>")
    # exits
    svg.append('<g id="lyr-exits">')
    for e in exits:
        x, y = P(*e["local_xy"])
        col = KIND_COL.get(e["kind"], "#000")
        ring = '<circle cx="{0:.1f}" cy="{1:.1f}" r="11" fill="none" stroke="#ff00ff" stroke-width="2.5"/>'.format(x, y) if e["owner_gate"] else ""
        tip = html.escape(f'{e["id"]} | {e["name"]} | {e["kind"]} | level: {e["level"]} ({e["level_source"]}) | visual: {e["visual_treatment"]} | collision: {e["collision_treatment"]} | confidence {e["confidence"]}')
        svg.append(f'<g class="exit">{ring}<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{col}" stroke="#fff" stroke-width="1.5"><title>{tip}</title></circle>'
                   f'<text x="{x + 9:.1f}" y="{y - 6:.1f}" class="lbl">{html.escape(e["id"].replace("X-", "").split("-")[0][:4])} {html.escape(e["name"][:22])}</text></g>')
    svg.append("</g></svg>")

    # Decisions
    gates = [e for e in exits if e["owner_gate"]]
    decided = [
        ("D1 Bridge stops (13 Dec)", "Road bridges are playable to their FAR ABUTMENTS (end of 2022 3DEP class-17 deck returns): "
         + "; ".join(f"{a['bridge']} {a['extension_beyond_water_m']:.0f} m beyond the water, ground {a['ground_z_at_abutment']} m" for a in rep_ab)
         + ". Only the deck is playable beyond the far shore; ground beneath elevated approach decks is scenery (under-deck walls). CSX deck not walkable."),
        ("D2 Islands (13 Dec)", "Islands as-is: reachable on foot through the river, no access aids, no obstacles."),
        ("D3 River (13 Dec)", f"Walk into the river and underwater on a continuous ESTIMATED bed (max {bed['max_depth_m']} m, mean {bed['mean_wet_depth_m']} m; "
         "0.25 m at the shore + 6 %, max 1.0 m in rapids / 2.5 m elsewhere). No water collision, no shore collars, outer limits unchanged; "
         "no swimming or boating yet. Depth is not observed - replace with bathymetry if found."),
        ("D4 Market Square (13 Dec)", "Block and streets fixed, incl. the legacy SM_RoadExtension continuation; SM_Apron replaced by generated terrain; "
         "all 55 2B placeholder silhouettes replaced by generated VGIN buildings; the provisional 60 m reserve is retired."),
    ]
    decisions = [
        ("Boundary corridors", "Include US 1 and VA 3 through the outer shoulder/far sidewalk (proposed rule in boundary_report.json). Owner to accept or move the edge to the inner curb."),
        ("US 1 / VA 3 interchange", "Corridor ends ~80 m beyond the inner face; ramps are exits. Confirm stop location at the interchange."),
        ("Far shoreline", f"Owner rule (13 Dec): the whole reach and its {rep['islands']} islands between the US 1 and VA 3 crossings is playable; the edge follows the FAR shoreline "
                          f"(NHD 2004 refined to the 2022 3DEP water surface). {rep['far_shore_uncertain']['uncertain']} of {rep['far_shore_uncertain']['samples_25m']} 25 m samples "
                          "are uncertain (orange) - confirm against imagery/site."),
        ("Future UE checks", "River walking, underwater camera, collision profiles, deck parapets and abutment blockers are verified offline only; "
                             "they need a live-editor character test (coordinator to start Unreal MCP)."),
        ("Trails / paths", f"{sum(e['kind'] == 'trail' for e in exits)} path exits come from Overture/OSM (ODbL) - reuse terms gate before publication; verify Heritage/Canal Path/VCR Trail stops."),
        ("Grade-separated crossings", f"{sum('UNKNOWN' in e['level'] for e in exits)} crossings have unknown over/under direction."),
        ("Scenery", f"Sightlines reach the world bbox to the S/E ({'yes' if srep['touches_world_edge'] else 'no'}) - backdrop ring or larger DEM needed; Stafford buildings in near scenery (owner decision #4 of brief)."),
        ("Building heights", "VGIN has no heights; Overture/OSM heights cover part of the playable area (ODbL). EPT sampling is the public-domain option; see greybox report for fallback share."),
        ("City GIS layers", "Reference only - permitted use unknown."),
    ]
    stats = dict(
        playable_km2=rep["area_km2"], land_km2=rep["land_km2"], river_in_playable_km2=rep["river_in_playable_km2"],
        islands=f"{rep['islands']} ({rep['islands_m2']} m2)", perimeter_m=rep["perimeter_m"], far_shore_m=rep["far_shore_length_m"],
        far_shore_uncertain_share=rep["far_shore_uncertain"]["share"], land_edge_m=rep["land_edge_length_m"],
        min_pilot_to_edge_m=rep["min_distance_pilot_to_edge_m"], exits=len(exits), owner_gates=len(gates),
        scenery_near_km2=srep["near_km2"], scenery_far_km2=srep["far_km2"],
        transform_pilot_max_mm=round(crd["pilot_block"]["max_dh_m"] * 1000, 2), transform_joins_max_mm=round(crd["street_joins"]["max_dh_m"] * 1000, 2),
        legacy_drift_world_corner_m=crd["world_corners"]["max_dh_m"],
        dem_vs_ept_ground_p50_m=cov["dem_checks"]["usgs_ept_ground_2022"]["dem2m_minus_points"]["p50"],
        protected_files=inv["protected_files"], seam_vertices=inv["seam"]["vertices"], seam_over_25cm=inv["seam"]["over_0_25m"],
    )
    if gb:
        stats.update({f"greybox_{k}": v for k, v in gb.get("summary", {}).items()})
    rows = "".join(
        f'<tr><td>{html.escape(e["id"])}</td><td><span class="sw" style="background:{KIND_COL.get(e["kind"], "#000")}"></span>{e["kind"]}</td><td>{html.escape(e["name"])}</td>'
        f'<td>{html.escape(e["level"])}</td><td>{html.escape(e["level_source"])}</td><td>{html.escape(e["visual_treatment"])}</td><td>{html.escape(e["collision_treatment"])}</td>'
        f'<td>{e["confidence"]}</td><td>{"GATE" if e["owner_gate"] else ""}</td><td>{e["local_xy"][0]}, {e["local_xy"][1]}</td><td>{e["lonlat"][1]:.6f}, {e["lonlat"][0]:.6f}</td></tr>'
        for e in exits)
    cls_rows = "".join(f"<tr><td>{z}</td><td>{html.escape(json.dumps(v))}</td></tr>" for z, v in cov["classes_by_zone"].items())
    legend = "".join(f'<span class="lg"><span class="sw" style="background:{c}"></span>{k}</span>' for k, c in KIND_COL.items())
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Phase 4C whole-world overview (DRAFT)</title>
<style>body{{font:13px/1.4 system-ui,Segoe UI,Arial;margin:0;background:#fafafa;color:#222}} header{{padding:10px 16px;background:#222;color:#fff}}
.wrap{{display:flex;gap:12px;padding:10px}} .mapbox{{overflow:auto;max-height:88vh;border:1px solid #ccc;background:#fff;flex:1 1 60%}}
aside{{flex:0 0 36%;max-height:88vh;overflow:auto}} table{{border-collapse:collapse;width:100%;font-size:12px}} td,th{{border:1px solid #ddd;padding:3px 5px;vertical-align:top}}
th{{background:#eee}} .sw{{display:inline-block;width:10px;height:10px;margin-right:4px;border-radius:50%}} .lg{{margin-right:10px;white-space:nowrap}}
.lbl{{font:11px Arial;fill:#000;paint-order:stroke;stroke:#fff;stroke-width:3px}} .warn{{background:#fff3cd;padding:6px 10px;border:1px solid #e0c060}}
#map{{transform-origin:0 0}} .ctl label{{margin-right:10px}}</style></head><body>
<header><b>Fredericksburg Phase 4C — whole-world overview</b> · DRAFT for owner review · generated offline from public sources · git {inv['git_head'][:7]} · 2026-12-13</header>
<div class="warn">Everything on this page is <b>proposed</b>. Boundary, exits, scenery extent and treatments are not owner decisions. Magenta rings = owner gate. Hover markers/cells for details. No Unreal packages were written.</div>
<div class="ctl" style="padding:6px 16px">Layers:
<label><input type="checkbox" checked onchange="t('lyr-exits',this)"> exits</label>
<label><input type="checkbox" onchange="t('lyr-exits-lbl',this)" checked id="lblchk"> exit labels</label>
<label><input type="checkbox" checked onchange="t('lyr-own',this)"> authored ownership + seam</label>
<label><input type="checkbox" onchange="t('lyr-coverage',this)"> coverage gaps (100 m)</label>
<label><input type="checkbox" onchange="t('lyr-lidar',this)"> LiDAR work units</label>
<label><input type="checkbox" onchange="t('lyr-bed',this)"> ESTIMATED river-bed depth</label>
<label><input type="checkbox" checked onchange="t('lyr-abut',this)"> far abutments</label>
Zoom <input type="range" min="0.5" max="4" step="0.1" value="1" oninput="document.getElementById('map').style.transform='scale('+this.value+')'"></div>
<div class="wrap"><div class="mapbox">{''.join(svg)}</div><aside>
<h3>Legend</h3><p>Green fill: playable draft. Red band: US 1 corridor; purple band: VA 3 corridor (both to the outer shoulder, PROPOSED). Light blue: Rappahannock (NHD); darker blue: playable reach (DEM-refined) with islands in green. Cyan line: far-shore edge; orange: uncertain shoreline; thin blue: near bank (no collars - the river is walkable, D3). Dark orange: bridge decks beyond the far shore, playable to the far abutment (orange squares, D1); dark grey: ground under elevated approach decks (scenery, closed by under-deck walls). Orange tints: near / far scenery (visual only). Magenta: Market Square + authored surfaces; dark green: legacy street continuation (fixed, D4); grey: old 2B silhouettes replaced by generated buildings; black line: authored seam. Bed-depth layer (blue shades &lt;0.5 / 1 / 1.5 / 2 / &ge;2 m) is an ESTIMATE, not bathymetry.</p><p>{legend}</p>
<p>Coverage colours: <span class="lg"><span class="sw" style="background:#fdae61"></span>open_unverified</span><span class="lg"><span class="sw" style="background:#d73027"></span>missing_buildings</span><span class="lg"><span class="sw" style="background:#f46d43"></span>built_partial_gap</span>. LiDAR: green 2_B22, purple 3_B22, pink both, orange none.</p>
<h3>Key figures</h3><table>{''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in stats.items())}</table>
<h3>Owner decisions implemented (13 Dec 2026)</h3><ul>{''.join(f'<li><b>{html.escape(a)}</b> — {html.escape(b)}</li>' for a, b in decided)}</ul>
<h3>Unresolved decisions (owner)</h3><ol>{''.join(f'<li><b>{html.escape(a)}</b> — {html.escape(b)}</li>' for a, b in decisions)}</ol>
<h3>Coverage classes by zone (100 m cells)</h3><table>{cls_rows}</table>
<h3>Pending live-editor inventory</h3><ul>{''.join(f'<li>{html.escape(p)}</li>' for p in inv['pending_live'])}</ul>
</aside></div>
<h3 style="padding:0 16px">Exit inventory ({len(exits)}, {len(gates)} owner gates)</h3><div style="padding:0 16px 20px">
<table><tr><th>ID</th><th>kind</th><th>name</th><th>level</th><th>level source</th><th>visual (proposed)</th><th>collision (proposed)</th><th>conf.</th><th>gate</th><th>local x,y m</th><th>lat, lon</th></tr>{rows}</table></div>
<script>function t(id,c){{if(id=='lyr-exits-lbl'){{document.querySelectorAll('.lbl').forEach(e=>e.style.display=c.checked?'':'none');return}}document.getElementById(id).style.display=c.checked?'':'none'}}</script>
</body></html>"""
    (RV / "overview.html").write_text(page, encoding="utf-8")
    # Static annotated PNG (exits labelled)
    for e in exits:
        c = KIND_COL.get(e["kind"], "#000")
        rgb = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        m.geom(sh.Point(*e["local_xy"]), fill=rgb, r=5)
        if e["owner_gate"]:
            (x, y), = m.px([e["local_xy"]]); m.d.ellipse([x - 9, y - 9, x + 9, y + 9], outline=(255, 0, 255), width=2)
    m.geom(own["visible_ground_authored"], fill=(231, 41, 138, 220))
    for a in rep_ab:
        (x, y), = m.px([a["abut_xy"]]); m.d.rectangle([x - 6, y - 6, x + 6, y + 6], fill=(255, 120, 0), outline=(0, 0, 0), width=2)
    m.text((WORLD[0] + 200, WORLD[3] - 1200), "Phase 4C DRAFT overview — playable (green), corridors (red US 1 / purple VA 3), walkable river reach (blue; bed depth ESTIMATED) to far shore (cyan; orange uncertain), bridge decks to far abutments (orange squares), scenery (orange), exits (dots; magenta ring = owner gate)", font=m.small)
    m.save(RV / "overview.png")
    print("wrote", RV / "overview.html", (RV / "overview.html").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
