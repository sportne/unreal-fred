"""Protected-work inventory, ownership masks and seam extraction (read-only on all sources).

Writes Saved/phase4c/protect/{inventory.json, hashes.json, ownership_local.geojson, seam.json, feature_map.json}.
Offline limits: actor transforms, visibility, collision profiles and sky bindings inside the .umap need a
live read-only Unreal MCP inventory (coordinator must initiate). Those fields are marked PENDING_LIVE.
"""
import json
import subprocess

import common  # noqa: F401
import shapely as sh
from shapely.geometry import mapping

import layers
from common import OUT, ROOT, np, sha256, to_local, write_json, read_json

PD = OUT / "protect"
PROTECTED_PREFIXES = ("Content/", "Art/", "Config/", "data/", "tools/phase3m/", "tools/unreal/", "Fredericksburg.uproject")


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=300)
    return r.stdout if r.returncode == 0 else f"ERROR {r.returncode}: {r.stderr[:300]}"


def lin_to_local(v):
    """Legacy linear east/north (pilot assets) -> proposed tmerc (sub-mm inside pilot)."""
    return to_local(np.asarray(v)[:, :2] / common.SCALE + common.ORIGIN)


def mesh_polys(v, faces):
    xy = lin_to_local(v)
    tris = []
    for f in faces:
        for k in range(1, len(f) - 1):
            p = sh.Polygon(xy[[f[0], f[k], f[k + 1]]])
            if p.area > 1e-4:
                tris.append(p)
    return sh.union_all(tris).buffer(0.01).buffer(-0.01) if tris else sh.GeometryCollection()


def boundary_loops(v, faces, z_offset=0.0):
    """Open edges of a triangle mesh (edges used once) -> world-space seam vertices with z and normals."""
    from collections import Counter
    tri = []
    for f in faces:
        for k in range(1, len(f) - 1):
            tri.append((f[0], f[k], f[k + 1]))
    tri = np.array(tri)
    edges = Counter()
    for a, b, c in tri:
        for e in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted(e))] += 1
    open_e = [e for e, n in edges.items() if n == 1]
    V = np.asarray(v, float)
    nrm = np.zeros_like(V)
    fn = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
    for i in range(3):
        np.add.at(nrm, tri[:, i], fn)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    ids = sorted({i for e in open_e for i in e})
    xy = lin_to_local(V[ids])
    return [dict(i=int(i), x=round(float(p[0]), 3), y=round(float(p[1]), 3), z=round(float(V[i, 2] + z_offset), 3),
                 n=[round(float(c), 3) for c in nrm[i]]) for i, p in zip(ids, xy)], open_e


def main():
    PD.mkdir(parents=True, exist_ok=True)
    head = git("rev-parse", "HEAD").strip()
    status = git("status", "--porcelain", "--untracked-files=no")
    files = [l.split("\t", 1) for l in git("ls-files", "-s").splitlines() if "\t" in l]
    lfs = {}
    for l in git("lfs", "ls-files", "-l").splitlines():
        parts = l.split(" ", 2)
        if len(parts) == 3:
            lfs[parts[2].strip()] = parts[0]
    hashes = {}
    total = 0
    for meta, path in files:
        if not path.startswith(PROTECTED_PREFIXES):
            continue
        p = ROOT / path
        if p.exists():
            total += p.stat().st_size
            hashes[path] = dict(blob=meta.split()[1], sha256=sha256(p), bytes=p.stat().st_size, lfs_oid=lfs.get(path))
    # untracked-but-referenced generated evidence
    for extra in ("Saved/phase3m4/site/manifest.json", "Saved/phase3m4/site/site.json", "Saved/phase3m4/site/probes.json",
                  "Saved/phase3m4/site/report.json", "Saved/phase2b/context.json"):
        p = ROOT / extra
        if p.exists():
            hashes[extra] = dict(sha256=sha256(p), bytes=p.stat().st_size, tracked=False)
    write_json(PD / "hashes.json", dict(git_head=head, worktree_clean_tracked=(status.strip() == ""), files=hashes))

    # Ownership masks from placed geometry in world-frame transfers.
    b2 = read_json(ROOT / "Art/MarketSquare-2B.json")
    site = read_json(ROOT / "Saved/phase3m4/site/site.json")
    hidden = set(site["hide"]); nocol = set(site["disable_collision"])
    inst = {i["mesh"]: np.array(i["position"]) for i in site["instances"]}
    vis_ground, col_ground, vis_bldg, col_bldg, ctx = [], [], [], [], []
    seam_pts, feature_map = [], []
    GROUND_KINDS = {"ground", "road", "sidewalk", "alley", "square", "stairs", "WalkLimit"}
    LEGACY_TERRAIN = {"Apron", "RoadExtension"}   # 2B approach plates beyond the 3M4 streets
    legacy, legacy_seam = [], []
    site_union = sh.union_all([mesh_polys(np.asarray(m["vertices"], float) + inst.get(m["name"], 0), m["faces"]) for m in site["meshes"]])
    for m in b2["meshes"]:
        v = np.asarray(m["vertices"], float); poly = mesh_polys(v, m["faces"])
        visible = m["visible"] and m["name"] not in hidden
        collide = m["collision"] and m["name"] not in nocol
        if m["kind"] == "context":
            ctx.append((m["name"], poly, float(v[:, 2].max())))
            continue
        if m["kind"] in LEGACY_TERRAIN:
            # Mixed mesh: part under/inside the 3M4 streets stays protected (clipped copy under 4C ownership
            # in the world map); the remainder is legacy. Owner D4 (13 Dec 2026): SM_RoadExtension (street continuation,
            # visible + collision in Main) is KEPT FIXED; SM_Apron (terrain plate) is replaced by generated terrain.
            inner = poly.intersection(site_union.buffer(0.5))
            legacy.append((m["name"], poly.difference(site_union.buffer(0.5)), round(inner.area), round(poly.area)))
            if m["kind"] == "RoadExtension" and visible:
                pts, _ = boundary_loops(v, m["faces"])
                for p in pts:
                    p["mesh"] = m["name"]
                legacy_seam.extend(pts)
            continue
        tgt_v, tgt_c = (vis_ground, col_ground) if m["kind"] in GROUND_KINDS else (vis_bldg, col_bldg)
        if visible:
            tgt_v.append(poly)
            if m["kind"] in GROUND_KINDS:
                pts, _ = boundary_loops(v, m["faces"])
                for p in pts:
                    p["mesh"] = m["name"]
                seam_pts.extend(pts)
        if collide:
            tgt_c.append(poly)
    for m in site["meshes"]:
        v = np.asarray(m["vertices"], float) + inst.get(m["name"], 0)
        poly = mesh_polys(v, m["faces"])
        vis_ground.append(poly); col_ground.append(poly)
        pts, _ = boundary_loops(v, m["faces"])
        for p in pts:
            p["mesh"] = m["name"]
        seam_pts.extend(pts)
    VG, CG, VB, CB = (sh.union_all(x).buffer(0) for x in (vis_ground, col_ground, vis_bldg, col_bldg))
    ring, fps = layers.pilot()
    authored = sh.union_all([VG, CG, VB, CB, ring])
    # Seam: authored ground outer edge (generated side must clip here and share these vertices).
    outer = sh.union_all([VG, CG]).buffer(0.05).buffer(-0.05)
    outer_poly = max(sh.get_parts(outer), key=lambda p: p.area)
    on_outer = [p for p in seam_pts if outer_poly.exterior.distance(sh.Point(p["x"], p["y"])) < 0.1]
    # one vertex per location (highest surface wins: curb tops over gutters)
    dedup = {}
    for p in on_outer:
        k = (round(p["x"], 1), round(p["y"], 1))
        if k not in dedup or p["z"] > dedup[k]["z"]:
            dedup[k] = p
    on_outer = sorted(dedup.values(), key=lambda p: outer_poly.exterior.project(sh.Point(p["x"], p["y"])))
    import dem
    zd = dem.best(np.array([[p["x"], p["y"]] for p in on_outer])) if on_outer else []
    for p, z in zip(on_outer, zd):
        p["dem_z"] = round(float(z), 3); p["step_to_dem"] = round(float(p["z"] - z), 3)
    # Feature map: VGIN source footprints -> authored replacements (many-to-one / one-to-many).
    blds = layers.buildings()
    tree = sh.STRtree([b["geom"] for b in blds])
    # every footprint near authored work OR overlapping any 2B context silhouette (fix: silhouettes farther than
    # 30 m from authored work were previously unmapped)
    ctx_union = sh.union_all([c[1] for c in ctx])
    near_ids = sorted(set(tree.query(authored.buffer(30), predicate="intersects")) | set(tree.query(ctx_union.buffer(2), predicate="intersects")))
    authored_named = [(m["name"], mesh_polys(np.asarray(m["vertices"], float), m["faces"]), m["kind"]) for m in b2["meshes"]
                      if m["kind"] not in GROUND_KINDS | LEGACY_TERRAIN]
    for i in near_ids:
        b = blds[i]
        hits = []
        for nm, poly, kind in authored_named:
            a = b["geom"].intersection(poly).area if poly.intersects(b["geom"]) else 0
            if a > 1.0:
                hits.append(dict(asset=nm, kind=kind, overlap_m2=round(a, 1), share_of_source=round(a / b["geom"].area, 2)))
        inside_ring = ring.buffer(1).contains(b["geom"].centroid)
        auth_hits = [h for h in hits if h["kind"] != "context"]
        ctx_hits = [h for h in hits if h["kind"] == "context"]
        if inside_ring or auth_hits:
            rule = "SUPPRESS generated shell (authored replacement)"
            if auth_hits and sum(h["share_of_source"] for h in auth_hits) < 0.9:
                rule = "PARTIAL: source footprint spans authored and unauthored parts - check adjoining parts individually (blocks publication)"
        elif ctx_hits:
            rule = "REPLACE 2B temporary silhouette in world map only (Main untouched; owner D4: generated building adopted)"
        else:
            rule = "GENERATE (no authored overlap)"
        feature_map.append(dict(source="VGIN", source_id=b["id"], inside_pilot_ring=bool(inside_ring), matches=hits, rule=rule))
    conflicts = [f for f in feature_map if f["rule"].startswith("PARTIAL")]
    feats = [dict(type="Feature", properties=dict(name=n, layer="ownership"), geometry=mapping(g)) for n, g in
             (("visible_ground_authored", VG), ("collision_ground_authored", CG), ("visible_buildings_authored", VB),
              ("collision_buildings_authored", CB), ("pilot_ring", ring),
              ("context_2B_temporary", sh.union_all([c[1] for c in ctx])),
              ("legacy_2B_terrain", sh.union_all([l[1] for l in legacy])), ("seam_outer", outer_poly.exterior),
              ("legacy_street_2B_kept", sh.union_all([l[1] for l in legacy if l[0] == "SM_RoadExtension"]).buffer(0)),
              ("legacy_apron_2B_replaced", sh.union_all([l[1] for l in legacy if l[0] == "SM_Apron"]).buffer(0)))]
    write_json(PD / "ownership_local.geojson", dict(type="FeatureCollection", features=feats), compact=True)
    write_json(PD / "seam.json", dict(note="Outer edge vertices of the authored 3M4 ground/road/sidewalk/junction meshes in tmerc local m, z NAVD88 (vertex + instance offset). Generated terrain must clip to this edge and reuse these vertices; blend only outside.",
                                       outer_loop_length_m=round(outer_poly.exterior.length, 1), vertices_on_outer=len(on_outer),
                                       all_open_edge_vertices=len(seam_pts), vertices=on_outer,
                                       legacy_street_note="Open-edge vertices of SM_RoadExtension (kept fixed, owner D4); terrain clipped to it reuses these z.",
                                       legacy_street_vertices=legacy_seam), compact=True)
    write_json(PD / "feature_map.json", feature_map)
    inv = dict(
        status="Baseline inventory (offline). Freeze again after 4A/4B acceptance.",
        git_head=head, worktree_clean_tracked=(status.strip() == ""), protected_files=len(hashes), protected_bytes=total,
        lfs_tracked=sum(1 for h in hashes.values() if h.get("lfs_oid")),
        main_map="Content/MarketSquare/L_MarketSquare_Main.umap",
        main_map_sha256=hashes.get("Content/MarketSquare/L_MarketSquare_Main.umap", {}).get("sha256"),
        startup_config={k: hashes.get(k, {}).get("sha256") for k in ("Config/DefaultEngine.ini", "Config/DefaultGame.ini")},
        transfers=dict(base_2B="Art/MarketSquare-2B.json", streets_3M4="Saved/phase3m4/site/site.json (hide/disable_collision lists applied)"),
        hidden_in_main=sorted(hidden), collision_disabled_in_main=sorted(nocol), ground_collision_owner="M_Ground (3M4); SM_Ground hidden + collision disabled",
        masks=dict(visible_ground_m2=round(VG.area), collision_ground_m2=round(CG.area), visible_buildings_m2=round(VB.area),
                   collision_buildings_m2=round(CB.area), visible_minus_collision_ground_m2=round(VG.difference(CG).area),
                   collision_minus_visible_ground_m2=round(CG.difference(VG).area), context_2B_silhouettes=len(ctx),
                   legacy_2B_terrain=[dict(mesh=n, replaceable_m2=round(g.area), protected_overlap_m2=a, total_m2=t) for n, g, a, t in legacy]),
        seam=dict(outer_loop_m=round(outer_poly.exterior.length, 1), vertices=len(on_outer),
                  step_to_dem_p50=round(float(np.median([p["step_to_dem"] for p in on_outer])), 3) if on_outer else None,
                  step_to_dem_max_abs=round(float(max(abs(p["step_to_dem"]) for p in on_outer)), 3) if on_outer else None,
                  over_0_25m=sum(abs(p["step_to_dem"]) > 0.25 for p in on_outer)),
        feature_map=dict(sources=len(feature_map), suppress=sum(f["rule"].startswith("SUPPRESS") for f in feature_map),
                         replace_2B=sum(f["rule"].startswith("REPLACE") for f in feature_map),
                         partial_conflicts=len(conflicts), conflict_ids=[f["source_id"] for f in conflicts]),
        views=b2["views"],
        pending_live=["actor transforms, visibility, collision profiles in L_MarketSquare_Main (read-only MCP)",
                      "sky/daylight/weather sequence bindings", "3L exteriors, Caroline922, OldTownHall actor placements",
                      "matched-daylight captures MS01-MS06, alley mouths, four intersections, outer joins",
                      "4A/4B additions (not present in tree at this revision) - conservative reserve used"],
        reserve_4ab="Provisional: authored footprint + 60 m buffer around the pilot ring is reserved from generation until 4A/4B freeze (PROVISIONAL, replace with measured masks).",
    )
    write_json(PD / "inventory.json", inv)
    print(json.dumps({k: v for k, v in inv.items() if k != "views"}, indent=1)[:3500])


if __name__ == "__main__":
    main()
