"""Read-only review of Overture footprints against already built roof sections."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "Saved/research/review"
sys.path[:0] = [str(REVIEW / folder) for folder in ("overturelib", "packages")]
import numpy as np
import pyarrow.parquet as pq
import shapely as sh


def roof_plan(mesh):
    triangles = np.array(mesh["vertices"])[mesh["faces"]]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    return sh.union_all(sh.polygons(triangles[normals[:, 2] > 0, :, :2]))


def main():
    block = json.loads((ROOT / "data/market-square.geojson").read_bytes())
    boundary = sh.geometry.shape(block["features"][0]["geometry"])
    data = pq.read_table(REVIEW / "building.parquet", columns=["id", "geometry", "height"])
    inside = data.filter(sh.intersects(boundary, sh.from_wkb(data["geometry"].to_pylist())))
    print(len(inside), "Overture records touching the block,", inside["height"].null_count, "without height")
    meshes = json.loads((ROOT / "Saved/phase2a/buildings.json").read_bytes())["meshes"]
    roofs = {m["name"]: roof_plan(m) for m in meshes if "coefficients" in m["evidence"]}
    for row in inside.to_pylist():
        poly = sh.transform(sh.from_wkb(row["geometry"]), lambda p:
                            (p - [-77.45962408, 38.30369769]) * [87469.00659678514, 111002.2313198129])
        scores = sorted(((poly.intersection(roof).area / poly.area, name)
                         for name, roof in roofs.items()), reverse=True)
        print(row["id"], ", ".join(f"{name} {fraction:.0%}" for fraction, name in scores if fraction >= .04))


if __name__ == "__main__":
    main()
