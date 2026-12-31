"""Offline local curb edits. All geometry calculations use EN, NAVD88 metres."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

from network import ROOT, OUT as DATA, np, sh, roads
from network_ground import driveways, block_data, Surface, surfaces, walk_plans
from cross_geometry import frame, regular, CM

OUT = DATA.parent / "ramp"
PILOT = {"353025e_left", "353026s_right", "353514e_right"}
START = .265
REAR = 1.625
EXTENT = 1.55
FLAT = .85


@dataclass
class Landing:
    key: str
    center: np.ndarray
    along: np.ndarray
    out: np.ndarray
    extent: float = EXTENT
    dense: bool = False

    def world(self, points):
        return self.center + points @ np.array([self.along, self.out])

    def local(self, xy):
        return (xy - self.center) @ np.array([self.along, self.out]).T

    def footprint(self):
        return regular(self.center, self.along, self.out, self.extent, START, REAR)


def landings(links, include_core=False):
    """Only new paint. The initial pass excludes the whole C1 tile."""
    report = json.loads((DATA / "markings.json").read_bytes())
    area = {}
    for row in report["markings"]:
        if row["role"] != "crossing":
            continue
        arm = row["arm"]
        p = links[int(arm[:-1])]
        line = sh.LineString(p["xy"][::1 if arm.endswith("s") else -1])
        origin, along, right = frame(line, row["station"])
        for side, sign in (("right", 1), ("left", -1)):
            rec = row["access"][side]
            if rec["status"] != "raised curb" or row["skew"]:
                continue
            edge = origin + sign * right * (p["width"] / 2)
            if not include_core and abs(edge).max() <= 253:
                continue
            key = arm + "_" + side
            area[key] = Landing(key, edge, along, right * sign)
    return area


def path_asset(file, origin):
    return dict(asset="/Game/" + Path(file).relative_to("Content").with_suffix("").as_posix(),
                origin_cm=origin)


def source_faces(m):
    pin = m["readback"]
    return np.frombuffer(roads.checked(pin["path"], pin["sha256"]),
                         dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", 6)])


def packages(items):
    """List potential source packages. No actor edits, no editor calls."""
    keys = list(items)
    patches = sh.STRtree([row.footprint() for row in items.values()])
    owners = {k: set() for k in items}
    meshes = json.loads(roads.checked("Saved/regional-rollout/R2-test/mesh_map.json", roads.INDEX))
    assets = {}
    for name, m in meshes.items():
        if m["kind"] != "terrain":
            continue
        source = source_faces(m)
        local = source["xyz"][source["slot"] != 0]
        origin = m["actor_origin_ue_cm"]
        xy = (local[:, :, :2] + origin[:2]) / CM[:2]
        faces, ids = patches.query(sh.polygons(xy), predicate="intersects")
        if not len(faces):
            continue
        tile = m["area"]
        assets[tile] = path_asset(m["package"], origin)
        for i in np.unique(ids):
            group = owners[keys[i]]
            group.add(tile)
            subset = faces[ids == i]
            if tile in ("C314", "C320"):
                bins = np.floor((local[subset, :, :2].mean(1, dtype=float) + 100000) / 25000).astype(int)
                for n in np.unique(bins[:, 0] + bins[:, 1] * 8):
                    key = f"{tile}_{n:02d}"
                    file = f"Content/RegionalBatches/R8e/{name}_{n:02d}.uasset"
                    assets[key] = path_asset(file, origin)
                    group.add(key)
            bins = np.floor(xy[subset].mean(1) * [1, -1] / 250).astype(int)
            for a, b in np.unique(bins, axis=0):
                cell = f"X{100+a}Y{100+b}"
                files = list((ROOT / "Content/World/Regional/CityBlocks").glob(f"SM_{cell}_Surface*.uasset"))
                for f in files:
                    key = cell if len(files) == 1 else cell + "_" + f.stem.split("_")[2]
                    assets[key] = path_asset(f.relative_to(ROOT), [int(a*25000+12500), int(b*25000+12500), 0])
                    group.add(key)
    spec = {k: sorted(v) for k, v in owners.items()}
    return spec, assets


def inspect():
    spec, assets = packages(landings(roads.sources()[0]))
    OUT.mkdir(parents=True, exist_ok=True)
    pilot = set().union(*(spec[k] for k in PILOT))
    for name, data in (("inputs", {k:assets[k] for k in sorted(pilot)}),
                       ("all_inputs", assets), ("owners", spec)):
        (OUT / (name+".json")).write_text(json.dumps(data, sort_keys=True, indent=2))
    print(len(spec), "candidate landings", len(assets), "packages", sorted(pilot), "pilot")


def dtype(channels):
    return np.dtype([("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("normal", "<f4", (3, 3)),
                     ("uv", "<f4", (channels, 3, 2))])


def load(key, folder=OUT / "input"):
    spec = json.loads((folder / (key + ".json")).read_bytes())
    data = (folder / (key + ".bin")).read_bytes()
    if sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("Changed source " + key)
    tri = np.frombuffer(data, dtype=dtype(spec["uv_count"]))
    assert len(tri) == spec["count"]
    return spec, tri


if __name__ == "__main__":
    inspect()
