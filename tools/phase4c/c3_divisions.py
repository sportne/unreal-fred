"""C3 playable roof screening. Whole is a pre-foundation review fixture only."""
from collections import Counter
import argparse
import sys
import c2_divisions as state
from divisions import BASE, ROOT, read, dump, sha, inspect, np, sh, screen, candidate, sample, roof_steps

WORK = BASE / "c3/divisions"
WHOLE = BASE / "c3/geo/whole"
CANOPIES = {"VGIN:2316729","VGIN:2316747"}
CONNECTOR = "VGIN:2319951"
CACHE = WORK/"inputs"
SCREEN_PIN = "701a964de14f98f486f952c9977aabb114568f5a20cb486fd937c1f15532485c"
PINS = {"trial3":"1d157ad245ae424afc9c5cf183ab6fe7b802a0cd18821666c0e1410049c61397",
        "final":"159eb00d6dcbc7f74bf471fe1cb4526a63fca3dcbe356029e982030aaf6d411d"}
CREDITS = ("VGIN 2026 Q4 footprints and 2026 Q3 Virginia Parcels (CC0, queried 15 Dec 2026). "
           "USGS 3DEP Northern Virginia 2 and 3 B22 (2022, public domain). "
           "US DOT National Address Database 20260930 via Overture address cache "
           "(LicenseRef-Public-Domain-US, screening only). No OSM inputs. "
           "Roof elevations are estimates in metres NAVD 88. Units are provisional visual groups.")


def playable():
    assert sha(WHOLE/"manifest.json")=="d6012a390de88ff8c34735cd49695febcd9e5f5ffe055eade77a1b74f6ec6cb4"
    shapes, tiles, exempt = {}, {}, {}
    for path in sorted((WHOLE/"tiles").glob("*.json")):
        doc = read(path)
        filtered = []
        for m in doc["meshes"]:
            if m["kind"].startswith("building") and m["collision"]:
                keep=[]
                for o in m["objects"]:
                    assert o["zone"]=="play"
                    key=o["id"]
                    assert key not in tiles
                    tiles[key]=path.stem
                    if o.get("station_canopy"):
                        exempt[key]="Station canopy"
                    else:
                        keep.append(o)
                filtered.append(dict(m,objects=keep))
        current,_,skipped=inspect(dict(doc,meshes=filtered))
        shapes.update(current)
        exempt.update(skipped)
    assert CANOPIES<=exempt.keys() and len(tiles)==6094
    print(len(shapes),"shapes",Counter(exempt.values()),flush=True)
    return shapes, tiles, exempt


def lots(shapes,fetch):
    # Use the same read-only, ID-checked CC0 state envelope request as C2, in an isolated cache.
    original=state.CACHE
    try:
        state.CACHE=CACHE
        return {str(k):v for k,v in state.parcels(shapes,fetch).items()}
    finally:
        state.CACHE=original


def addresses():
    sys.path.insert(1,str(state.NAD.parent/"overturelib"))
    import pyarrow.parquet as pq
    table=pq.read_table(state.NAD,columns=["sources","geometry","number","street"])
    for src, in table["sources"].to_pylist():
        assert (src["provider"],src["dataset"],src["version"],src["license"])==(
            "us_dot","National Address Database","20260930","LicenseRef-Public-Domain-US")
    points=state.project(sh.from_wkb(table["geometry"].to_pylist()))
    return list(zip(points,zip(table["street"].to_pylist(),table["number"].to_pylist())))


def neighborhoods(shapes,parcels,nad,xyz):
    # Query whole footprints including their overhang across each screening grid edge.
    index=sh.STRtree(list(parcels.values()))
    ids=list(parcels)
    addr=sh.STRtree([p for p,label in nad])
    xyz=xyz[np.argsort(xyz[:,0])]
    cells={}
    for k,(g,z,h) in shapes.items():
        ij=tuple(np.floor(np.array(g.centroid.coords[0])/150))
        cells.setdefault(ij,{})[k]=(g,z,h)
    for cell in cells.values():
        x,y,X,Y=sh.total_bounds([g for g,z,h in cell.values()])
        box=sh.box(x,y,X,Y)
        lots_={ids[i]:parcels[ids[i]] for i in index.query(box)}
        ad=[nad[i] for i in addr.query(box)]
        a,b=np.searchsorted(xyz[:,0],[x-.1,X+.1])
        subset=xyz[a:b]
        yield cell,lots_,ad,subset[(subset[:,1]>=y)&(subset[:,1]<=Y)]


def export(phase):
    from c3_divisions_review import reviewed
    plans=reviewed()
    assert not CANOPIES.intersection(plans) and CONNECTOR not in plans
    if phase=="trial3":
        del plans["VGIN:2311045"]  # Historical 16-parent rehearsal.
    geographic_phase="trial3" if phase=="trial3b" else phase
    source=WHOLE.parent/geographic_phase
    out=WORK/("approved" if phase=="final" else phase)
    assert sha(source/"manifest.json")==PINS[geographic_phase] and sha(WORK/"screen.json")==SCREEN_PIN
    manifest=read(source/"manifest.json")
    first=read(WORK/"screen.json")
    for name,digest in first["inputs"].items():
        assert sha(ROOT/name)==digest,name
    shapes,_,_=playable()
    selected={}
    sources={}
    for tile in sorted({first["tiles"][k] for k in plans}):
        path=source/"tiles"/(tile+".json")
        digest=sha(path)
        assert digest==manifest["tiles"][path.name]["sha256"]
        doc=read(path)
        meshes=[]
        for m in doc["meshes"]:
            if not m["kind"].startswith("building"):continue
            objects=[o for o in m["objects"] if o["id"] in plans]
            if not objects:continue
            assert m["collision"] and all(o["zone"]=="play" and not o.get("station_canopy")
                and o["origin_id"]==o["id"] and first["tiles"][o["id"]]==tile for o in objects)
            meshes.append(dict(m,objects=objects))
        current,_,skipped=inspect(dict(doc,meshes=meshes))
        assert not skipped and not selected.keys()&current.keys()
        selected.update(current)
        sources.update({k:digest for k in current})
    assert selected.keys()==plans.keys()
    _,points=state.elevated(selected)
    checks={}
    decisions={}
    for key,d in plans.items():
        poly,z,h=selected[key]
        old,base,top=shapes[key]
        assert old.equals(poly) and abs(h-top)<.00001 and z<=base+.00001,key
        hits=sample(points,poly,z)
        steps,windows=roof_steps(hits,poly.bounds)
        row=first["rows"][key]
        assert row["review"] and len(steps)==len(row["steps"]),key
        obj=candidate(key,selected[key],hits,d["lines"],d["regions"],d["reason"],
                      d.get("frontage"),sources[key],CREDITS)
        for c in obj["children"]:
            stats=c["evidence"]["all_depth"]
            assert stats["n"]>=50 and abs(stats["p60"]-c["roof_m"])<.65,(key,stats)
        checks[key]=dict(tile=first["tiles"][key],base_m=z,original_base_m=base,steps=len(steps),
                         windows=windows,original_samples=row["roof"]["n"],samples=len(hits))
        decisions[key]=obj
    exports={}
    for k,obj in decisions.items():
        path=out/f"{k[5:]}.json"
        dump(path,obj)
        exports[k]=sha(path)
    assert {p.stem for p in out.glob("*.json") if p.stem.isdigit()}=={k[5:] for k in plans}
    dump(out/"handoff.json",dict(phase=phase,testing_only=phase!="final",credits=CREDITS,
         manifest_sha256=PINS[geographic_phase],screen_sha256=SCREEN_PIN,sources=sources,exports=exports,checks=checks))
    print("Verified",len(exports),"parents",sum(len(d["regions"]) for d in plans.values()),"regions")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("--export",choices=[*sorted(PINS),"trial3b"])
    args=parser.parse_args()
    if not __debug__:raise ValueError("Assertions required")
    if args.export:
        return export(args.export)
    shapes,tiles,exempt=playable()
    parcels=lots(shapes,args.fetch)
    nad=addresses()
    _,xyz=state.elevated(shapes)
    rows={}
    for inputs in neighborhoods(shapes,parcels,nad,xyz):
        rows.update(screen(*inputs))
    assert rows.keys()==shapes.keys()
    print("flagged",sum(r["review"] for r in rows.values()),flush=True)
    paths=[WHOLE/"manifest.json",*sorted((WHOLE/"tiles").glob("*.json")),state.NAD,
           *sorted(CACHE.glob("*.json")),*(BASE/f"work/ept_d{k}_play.npy" for k in ("9_0","0_9"))]
    dump(WORK/"screen.json",dict(rows=rows,tiles=tiles,exempt=exempt,
         inputs={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
         unique_xyz=len(xyz),parcels=len(parcels),unique_lots=len({sh.normalize(v).wkb for v in parcels.values()})))
    path=WORK/"screen.npy"
    if path.exists():
        assert np.array_equal(np.load(path),xyz)
    else:
        with path.open("xb") as out:
            np.save(out,xyz)


if __name__=="__main__":
    main()
