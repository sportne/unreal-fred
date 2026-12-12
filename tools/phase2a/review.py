"""Prepare the Blender reference views and pack the offline comparison."""
from pathlib import Path
import base64
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Saved/phase2a"
WEB = ROOT / "docs/phase2a"
LIDAR = ROOT / "Saved/research/lidar"
sys.path[:0] = [str(LIDAR / "packages"), str(OUT / "packages")]
import numpy as np
import shapely

# Rotate the street frame into east and north. u increases toward Princess Anne.
R = np.array([[-2, 1], [-1, -2]]) / np.sqrt(5)
SHOTS = [
    ("MS01", "Caroline Street", 6.5, 7, 7, 55, 0, "Check the building line and visibility of the alley mouth."),
    ("MS02", "Alley entrance", 7, 41.4, 81, 41.2, 6, "Look for the rising floor and the way the two walls frame the museum."),
    ("MS03", "Market Square", 51, 41.4, 81, 40.7, 6, "Compare the central roof and lower wings. The arcade is still a solid wall."),
    ("MS04", "North approach", 77.6, 24, 91, 23, 2, "This steep patch represents unresolved stairs. Landings and rails need a site check."),
    ("MS05", "Upper landing", 91, 21, 42, 41.2, -6, "Check how the north corner screens the square and the return view."),
    ("MS06", "William Street", 93, 6, 4, 6, -4, "Follow the downhill line toward Caroline. Opposite buildings are outside this study."),
]


def load_points():
    ring = json.loads((ROOT / "data/market-square.geojson").read_bytes())["features"][0]
    xy = (np.array(ring["geometry"]["coordinates"][0])-[-77.45962408, 38.30369769]) * [87469.00659678514,111002.2313198129]
    p = np.load(LIDAR / "returns.npy")
    valid = ((p[:,6].astype(int) & 4) == 0) & (p[:,4] == 0) & ~np.isin(p[:,3],[7,18])
    inside = shapely.contains_xy(shapely.Polygon(xy), p[:,0], p[:,1])
    cloud = p[valid & inside,:3]
    ground = p[valid & (p[:,3]==2),:3]
    assert len(cloud)==51388 and np.sum(valid & inside & (p[:,3]==2))==20652
    return cloud, ground, xy


def cameras(ground):
    views = []
    for key, label, u, v, tu, tv, dz, note in SHOTS:
        x,y = [u,v] @ R.T
        hits = ground[np.hypot(ground[:,0]-x,ground[:,1]-y)<1.5,2]
        assert len(hits), key
        eye = float(np.median(hits)) + 1.65
        views.append(dict(id=key, label=label, eye=[x,y,eye], target=[*([tu,tv] @ R.T),eye+dz],
                          fov=58, note=note, samples=len(hits)))
    return views


def pack(array, dtype="<f4"):
    return base64.b64encode(np.asarray(array,dtype=dtype).tobytes()).decode("ascii")


def prepare(ref_only):
    OUT.mkdir(parents=True,exist_ok=True)
    points, ground, ring = load_points()
    views = cameras(ground)
    source = dict(points=points.round(4).tolist(), views=views)
    (OUT/"review.json").write_text(json.dumps(source,separators=(",",":")))
    print(len(points),"returns",[(v["id"],round(v["eye"][2],2),v["samples"]) for v in views])
    if ref_only:
        return
    from scipy.spatial import cKDTree
    tree = cKDTree(ground[:,:2])
    meshes = []
    for layer in ("ground","buildings"):
        for mesh in json.loads((OUT/(layer+".json")).read_bytes())["meshes"]:
            vertices = np.array(mesh["vertices"])
            faces = np.array(mesh["faces"])
            assert vertices.shape[1]==3 and np.isfinite(vertices).all()
            assert faces.shape[1]==3 and faces.min()>=0 and faces.max()<len(vertices)
            data = dict(name=mesh["name"],kind=mesh["kind"],v=pack(vertices),f=pack(faces,"<u4"))
            if layer=="ground":
                xy = vertices[:,:2]
                u,v = (xy @ R).T
                support = tree.query(xy)[0] <= 1.5
                uncertain = ((u>69)&(u<80)&(v>26)&(v<56)) | ((u>76)&(u<94)&(v>19)&(v<26))
                data["codes"] = pack(np.where(uncertain,2,np.where(support,0,1)), "u1")
            else:
                data.update(confidence=mesh["confidence"],evidence=mesh["evidence"],
                            top=round(float(vertices[:,2].max()),1))
            meshes.append(data)
    data = dict(points=pack(points.round(4)), views=views, ring=ring.tolist(), meshes=meshes)
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB/"block.js").write_text("window.BLOCK="+json.dumps(data,separators=(",",":"))+";\n",encoding="utf-8")
    print(len(meshes),"meshes,",(WEB/"block.js").stat().st_size,"bytes")


if __name__=="__main__":
    prepare("--reference-only" in sys.argv)
