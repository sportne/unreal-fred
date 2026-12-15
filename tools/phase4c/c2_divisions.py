"""C2 evidence adapter. Fetch state parcels once with --fetch, screen locally, then apply explicit decisions with --review."""
import argparse
import json
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

from divisions import BASE, ROOT, ROT, area, cloud, dump, inspect, np, read, sample, sh, sha
import pyproj

C2 = BASE / "c2"
SOURCE = C2 / "blender/checks/Whole1/publish/current.json"
PIN = "6f0dd14bc736a3d189cce459eeec4b4b8914b14957d54fa42d57bf761a579833"
WORK = C2 / "revision/geography"
UPDATED = C2 / "blender/checks/Base1/publish/current.json"
UPDATED_PIN = "b6ea1c513311f563be5a32ce6aa751ed4b8bb2934b5bca0de539d7f4adf109b8"
REFRESH = WORK / "Base1"
UPDATED_EVIDENCE = "e23d8b62934a1bc3857bf6bbe5cd6c64e8e2a723e00623cc618237736f2f8bc5"
TARGET = "VGIN:2317680"
CACHE = WORK / "inputs"
EVIDENCE = CACHE / "evidence.json"
EVIDENCE_PIN = "f91f2559e2324763153f6159e4ec191511f49d4bdba7fce86dd8fd01c2aa2489"
NAD = ROOT / "Saved/research/review/address.parquet"
URL = "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer/0/query"
XY = pyproj.Transformer.from_crs(4326, "+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs", always_xy=True)
CREDITS = ("VGIN 2026 Q4 footprints, Virginia Parcels 2026 Q3 queried 15 Dec 2026 (CC0). "
           "USGS 3DEP Northern VA 2/3 B22, 2022 (public domain), unique XYZ. "
           "USDOT National Address Database 20260930 via Overture address cache, US public domain, screening only. "
           "Estimates of visible massing in metres NAVD 88. Grouping is provisional, not cadastral.")


def project(geometry):
    return sh.transform(geometry, lambda a: np.column_stack(XY.transform(*a.T)) @ ROT)


def parcels(shapes, fetch):
    """Compare the envelope ID set with independently paged GeoJSON, retaining duplicate rows for audit."""
    bounds = sh.total_bounds([sh.transform(g,lambda a:a @ ROT.T) for g,_,_ in shapes.values()])
    box = XY.transform_bounds(*(bounds + [-2,-2,2,2]),direction="INVERSE")
    params = dict(geometry=",".join(f"{x:.8f}" for x in box), geometryType="esriGeometryEnvelope",
                  inSR=4326, spatialRel="esriSpatialRelIntersects", where="1=1")
    def request(name, **kwargs):
        target = CACHE / (name+".json")
        query = URL+"?"+urlencode({**params,**kwargs})
        if fetch and not target.exists():
            with urlopen(query,timeout=45) as reply:
                doc = json.load(reply)
            if "error" in doc or doc.get("exceededTransferLimit"):
                raise ValueError(str(doc.get("error","Incomplete response")))
            dump(target,dict(url=query,data=doc))
        record = read(target)
        assert record["url"]==query
        return record["data"]
    ids = request("ids",returnIdsOnly="true",f="json")
    assert ids["objectIdFieldName"].upper()=="OBJECTID"
    expected = sorted(ids["objectIds"])
    assert len(set(expected))==len(expected)>0
    print(len(expected),"state parcel records",flush=True)
    results = {}
    for i in range(0,len(expected),180):
        page = expected[i:i+180]
        geo = request(f"lots_{i:04d}",objectIds=",".join(map(str,page)),outFields="OBJECTID",
                      returnGeometry="true",outSR=4326,f="geojson")
        assert sorted(f["properties"]["OBJECTID"] for f in geo["features"])==page
        for f in geo["features"]:
            assert set(f["properties"])=={"OBJECTID"}
            g = sh.make_valid(project(sh.geometry.shape(f["geometry"])))
            assert not g.is_empty
            results[f["properties"]["OBJECTID"]] = g
    assert sorted(results)==expected
    return results


def prepare(shapes, fetch):
    lots = parcels(shapes,fetch)
    sys.path.insert(1,str(NAD.parent/"overturelib"))
    import pyarrow.parquet as pq
    rows = pq.read_table(NAD,columns=["sources","geometry","street","number"])
    for sources in rows["sources"].to_pylist():
        source, = sources
        assert (source["provider"],source["dataset"],source["version"],source["license"]) == (
            "us_dot","National Address Database","20260930","LicenseRef-Public-Domain-US")
    points = project(sh.from_wkb(rows["geometry"].to_pylist()))
    polygons = [g for g,_,_ in shapes.values()]
    inside = sh.STRtree(polygons)
    ids = np.unique(inside.query(points,predicate="within")[0])
    labels = list(zip(rows["street"].to_pylist(),rows["number"].to_pylist()))
    nad = [[points[i].x,points[i].y,*labels[i]] for i in ids]
    pooled, unique = elevated(shapes)
    source_files = [SOURCE,NAD,*(BASE/f"work/ept_d{k}_play.npy" for k in ("9_0","0_9")),
                    CACHE/"ids.json",*sorted(CACHE.glob("lots_*.json"))]
    meta = dict(inputs={f.relative_to(ROOT).as_posix():sha(f) for f in source_files},sources=CREDITS,
                rows=len(lots),unique_parcels=len({sh.normalize(g).wkb for g in lots.values()}),
                inside_addresses=len(nad),pooled=len(pooled),unique=len(unique))
    dump(CACHE/"provenance.json",meta)
    write_evidence(EVIDENCE,dict(sources=CREDITS,vgin_parcels={str(i):sh.geometry.mapping(g) for i,g in lots.items()},
                                 nad=nad,usgs_xyz=unique.tolist()))


def write_evidence(path, data):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not path.exists():
        with path.open("x",encoding="utf8") as out:
            json.dump(data,out,separators=(",",":"),allow_nan=False)


def elevated(shapes):
    # Restrict the large pooled cloud to the same inset and base filter the area workflow uses.
    pts = cloud(sh.total_bounds([g for g,_,_ in shapes.values()]))
    pts = pts[np.argsort(pts[:,0])]
    groups = []
    for g,z,_ in shapes.values():
        i,j = np.searchsorted(pts[:,0],[g.bounds[0]-1,g.bounds[2]+1])
        groups.append(sample(pts[i:j],g,z))
    pooled = np.vstack(groups)
    unique = np.unique(pooled,axis=0)
    print("elevated samples",len(pooled),"unique",len(unique),flush=True)
    return pooled,unique


def apply_review():
    from c2_divisions_review import reviewed, HOLDS
    first = read(WORK/"screen/review.json")
    proposals = reviewed()
    held = {f"VGIN:{i}":reason for reason,ids in HOLDS.items() for i in ids}
    assert len(held)==sum(map(len,HOLDS.values())) and not proposals.keys() & held.keys()
    assert proposals.keys() | held.keys()=={k for k,r in first["rows"].items() if r["review"]}
    assert first["evidence_sha256"]==sha(EVIDENCE)==EVIDENCE_PIN
    approved = {k:dict(pin=first["rows"][k]["pin"], **d) for k,d in proposals.items()}
    review = WORK/"approved.json"
    dump(review,dict(seed_sha256=first["seed_sha256"],evidence_sha256=EVIDENCE_PIN,
                     approved=approved,held=held))
    archive = WORK/"Whole1"
    report = area(SOURCE,SOURCE,EVIDENCE,archive,review)
    assert not report["skipped"] and report["exports"].keys()==approved.keys()
    dump(WORK/"review.json",report)
    for k in approved:
        path = WORK/f"{k[5:]}.json"
        if k!=TARGET or not path.exists():
            dump(path,read(archive/path.name))
    assert {f"VGIN:{p.stem}" for p in WORK.glob("*.json") if p.stem.isdecimal()}==approved.keys()


def foundation_review(original):
    from c2_divisions_review import reviewed
    assert sha(UPDATED)==UPDATED_PIN and sha(EVIDENCE)==EVIDENCE_PIN
    shapes,_,skipped = inspect(read(UPDATED))
    assert not skipped and shapes.keys()==original.keys()
    for k,(g,z,h) in shapes.items():
        old,base,top = original[k]
        assert g.equals(old) and abs(h-top)<.000002 and z<=base
    evidence = REFRESH/"evidence.json"
    if not evidence.exists():
        write_evidence(evidence,dict(read(EVIDENCE),usgs_xyz=elevated(shapes)[1].tolist()))
    assert sha(evidence)==UPDATED_EVIDENCE
    first = area(UPDATED,UPDATED,evidence,REFRESH/"screen")
    before = read(WORK/"Whole1/review.json")
    changed = []
    for k,r in first["rows"].items():
        previous = before["rows"][k]
        assert all(r[p]==previous[p] for p in ("review","steps","parcels","distinct_addresses"))
        if previous["pin"]!=r["pin"]:
            changed.append(k)
    assert len(changed)==30 and set(changed)&before["exports"].keys()=={TARGET}
    plan = dict(pin=first["rows"][TARGET]["pin"],**reviewed()[TARGET])
    review = REFRESH/"approved.json"
    dump(review,dict(seed_sha256=UPDATED_PIN,evidence_sha256=UPDATED_EVIDENCE,approved={TARGET:plan}))
    fresh = area(UPDATED,UPDATED,evidence,REFRESH,review)
    assert set(fresh["exports"])=={TARGET}
    exports = {**before["exports"], **fresh["exports"]}
    for k,digest in before["exports"].items():
        path = WORK/f"{k[5:]}.json"
        assert sha(WORK/"Whole1"/path.name)==digest and sha(path) in (digest,exports[k])
    target = WORK/f"{TARGET[5:]}.json"
    old = read(WORK/"Whole1"/target.name)
    new = read(REFRESH/target.name)
    assert old["evidence"]["base_m"]==8.965 and new["evidence"]["base_m"]==8.595
    for a,b in zip(old["children"],new["children"],strict=True):
        assert all(a[p]==b[p] for p in ("id","unit","role","roof_m"))
        assert abs(b["roof_m"]-b["evidence"]["all_depth"]["p60"])<.15
    if sha(target)!=exports[TARGET]:
        pending = target.with_suffix(".pending")
        dump(pending,new)
        assert sha(pending)==exports[TARGET] and sha(target)==before["exports"][TARGET]
        pending.replace(target)
    dump(WORK/"handoff.json",dict(exports=exports,foundation_changes=changed,
                                 sources={k:UPDATED_PIN if k==TARGET else PIN for k in exports}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--base1",action="store_true",help="Recheck corrected foundations after --review")
    args = parser.parse_args()
    if not __debug__ or sha(SOURCE)!=PIN:
        raise ValueError("Use the approved C2 Whole1 snapshot with assertions enabled")
    shapes,_,skipped = inspect(read(SOURCE))
    assert len(shapes)==976 and not skipped
    if not EVIDENCE.exists():
        prepare(shapes,args.fetch)
    if args.base1:
        foundation_review(shapes)
    elif args.review:
        apply_review()
    else:
        report = area(SOURCE,SOURCE,EVIDENCE,WORK/"screen")
        print("review",sum(r["review"] for r in report["rows"].values()))


if __name__=="__main__":
    main()
