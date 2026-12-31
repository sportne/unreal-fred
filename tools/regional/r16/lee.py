"""R16 Lee Avenue finish over the integrated BN walk and Arc houses.

Use desktop Python -B. Distances below are metres along the first straight
of VGIN 353652 from its south end, then east toward the porches. See lee.md.
"""
import argparse
from dataclasses import replace
from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R16/lee"
sys.path[:0] = [str(HERE.parent / "streetscene"), str(HERE.parent / "blocks"),
                str(ROOT / "Saved/regional-rollout/R9/sites/lib")]
import foliage_check as foliage
import lowplants
import understory
from expansion import bnpublic as bn, public
from expansion.plants import kit
from foliage_check import np, sh, load, plan, _heights

ROLL = foliage.ROLLOUT
TRANSFER = ROLL / "R12C/Hverify"
if not TRANSFER.exists():
    TRANSFER = ROLL / "R12C/live"
ACTORS = OUT / "actors.json"
if not ACTORS.exists():
    ACTORS = ROOT / "Saved/R15/city_actors.json"
SOD, SOIL = .014, .017
START, END = 81.7, 134.0
CURB, EDGE, INNER, BACK = 4.901, 5.54, 7.28, 7.73
# The spring study had no sidewalk strip. Its two wells now sit in the
# existing BN lawn. In particular, the old 715 location is within BN_Drive.
STEMS = {"713": (110.81, 8.52), "715": (122.92, 8.94)}
# Reuse the trial habits, stable planting IDs, broken groups and spacing.
# The two groups at 715 share just 1.55 m between the path and the drive.
BEDS = {
    "porch":   (103.27, 8.80, {}),
    "border":  (108.42, 8.58, {}),
    "thicket": (118.55, 9.77, dict(length=1.13, depth=1.08, spacing=.55)),
    "drift":   (118.59, 8.43, dict(length=1.09, depth=.97, spacing=.54)),
    "low":     (131.43, 8.47, {}),
    "landing": (129.09, 8.85, dict(length=1.72, depth=1.04)),
}
STOCK = {
    lowplants.CLUMP: "SM_Lee_Clump_e2ed8db1a83e",
    lowplants.HEDGE: "SM_Lee_Hedge_1fc0080f1ad3",
    lowplants.SHRUB: "SM_Lee_Shrub_9dfd8b4f906b",
}


class Lee:
    def __init__(self):
        road = load(ROOT / "Saved/roads6/plan/region.json")["links"]["353652"]
        a, b = np.array(road["xy"][:2])
        assert road["name"] == "Lee Ave" and np.linalg.norm(b-a) > END
        along = (b-a) / np.linalg.norm(b-a)
        self.axes = np.array([along, [along[1], -along[0]]])
        self.a = a
        self.yaw = np.degrees(np.arctan2(-along[1], along[0]))
        self.lawn = self.local(bn.lawns())
        self.entrances = self.local(bn.STREET.reserved())
        self.walk = self.local(bn.walks()["BNL"])
        self.yards = self.local(sh.union_all(list(bn.yards().values())))
        self.surfaces = {"sod": [], "loam": []}
        self.rows, self.soil = {}, {}
        self.terrain = {}
        for key in ("SiteSlab", "ground", "Curb"):
            layer = bn.layers()[key]
            bounds = self.station(layer[:, :, :2])
            keep = ((bounds.min(1) < [140, 14]) & (bounds.max(1) > [75, 4])).all(1)
            self.terrain[key] = layer[keep]

    def station(self, xy):
        return (np.asarray(xy) - self.a) @ self.axes.T

    def world(self, st):
        return np.asarray(st) @ self.axes + self.a

    def local(self, geom):
        return sh.transform(geom, lambda uv: self.station(uv @ bn.GRID))

    def grade(self, xy, layer="ground"):
        z = _heights(self.terrain[layer], xy)
        assert np.isfinite(z).all(), "Missing grade"
        return z

    def lay(self, area, layer, lift, material):
        """Clip to source faces, including interior grade breaks."""
        grid = sh.transform(area, lambda st: self.world(st) @ bn.GRID.T)
        lo, hi = np.array(grid.bounds).reshape(2, 2)
        count = 0.
        for uv, xy, z in public._pieces(bn.GROUND, grid, [layer]):
            # Keep the existing 1.6 m sod repeat. Only the middle of the
            # Market Square soil map is loam, the outer edge includes brick.
            if material == "loam":
                tex = .5 + (uv - (lo + hi)/2)*[.63, -.63]/(hi-lo)
            else:
                tex = (uv - self.sod_origin)*[1., -1.]/1.6
                tex -= np.rint(tex.mean(axis=1, keepdims=True))
            part = np.dstack((xy * [100, -100], (z + lift - 10)*100, tex))
            self.surfaces[material].append(part)
            count += sh.area(sh.polygons(xy)).sum()
        assert abs(count-area.area) < 1e-5, (area.area, count)

    def verge(self):
        # Restore the street edge and narrow the excessive BN rear extension.
        # A complete strip at the front would block the mouths of the drives.
        # Follow each angled cut to the house and project it through the verge.
        assert bn.DATA["walks"]["BNL"][1]["offset"][1] == BACK
        mouth = self.yards | self.entrances
        cuts = sh.get_parts(mouth & sh.box(START, BACK, END, BACK+.1))
        self.crossings = sh.union_all([sh.box(g.bounds[0]-.05, CURB-.1,
                                             g.bounds[2]+.05, BACK+.1) for g in cuts])
        pieces = sh.get_parts(sh.box(START, CURB, END, EDGE) - self.crossings)
        self.strip = sh.union_all([p for p in pieces if p.area > .35])
        yards = sh.get_parts(self.yards & sh.box(START, BACK, END, BACK+.1))
        apron = sh.union_all([sh.box(g.bounds[0]-.02, INNER-.1, g.bounds[2]+.02, BACK+.1)
                              for g in yards])
        self.returns = sh.box(START, INNER, END, BACK) - self.entrances - apron
        assert (self.strip - self.walk).area < 1e-6
        assert (self.returns - self.walk).area < 1e-6
        self.sod_origin = np.array(bn.lawns().centroid.coords[0])
        self.lay(self.strip, "SiteSlab", SOD, "sod")
        self.lay(self.returns, "ground", SOD, "sod")
        self.paving = (self.walk | self.entrances | self.yards) - self.strip - self.returns

    def seat(self, row):
        """Sink the whole root footprint into the clipped soil on both axes."""
        xy = np.array(row["xyz_m"][:2])
        z = self.grade([xy])[0] + SOIL
        name = row["id"]
        if row["mesh"] in STOCK:
            probes = xy + np.array([[-1, 0], [1, 0], [0, -1], [0, 1]])*.14
            slope = np.linalg.lstsq(probes-xy, self.grade(probes)+SOIL-z, rcond=None)[0]
            row.update(understory.tilt(row["yaw_deg"], slope))
            roots = low_roots(row["mesh"]) * row["scale"] @ understory.basis(row)
            gaps = z + roots[:, 2] - (self.grade(xy+roots[:, :2])+SOIL)
            assert np.ptp(gaps) < .022, (name, gaps.min(), gaps.max())
            z -= gaps.max() + .003
        assert name not in self.rows
        self.rows[name] = dict(row, xyz_m=[*xy, z])

    def plant(self):
        for row in load(foliage.HERE / "foliage.json")["placements"]:
            house = row["id"].split("_")[1]
            x, y = STEMS[house]
            assert np.linalg.norm(self.station(row["xyz_m"][:2]) - [x, y]) < 2.2
            if house == "715":
                row["yaw_deg"] = 135  # Turn the low branch away from BN_Drive.
            self.seat(dict(row, xyz_m=[*self.world([x, y]), 0]))
            bed = self.bed("Lee_"+house+"_soil", x, y, 1.56, 1.24)
            self.sow(bed, understory.beneath(bed), trunk=True)
        for pocket in understory.POCKETS:
            x, y, tweaks = BEDS[pocket.name]
            p = replace(pocket, **tweaks)
            bed = self.bed(f"Lee_{p.house}_{p.name}_soil", x, y, p.length, p.depth)
            self.sow(bed, understory.group(p, bed))

    def bed(self, name, x, y, length, depth):
        return dict(id=name, scale=[length/1.56, depth/1.24, 1],
                    xyz_m=[*self.world([x, y]), 0], yaw_deg=self.yaw, pitch_deg=0, roll_deg=0)

    def sow(self, bed, plants, trunk=False):
        # Form a rounded soil edge around the planted roots. A rectangular
        # well on a single plane can float on the grade breaks at this row.
        patches = []
        for row in plants:
            self.seat(row)
            root = self.rows[row["id"]]
            offsets = low_roots(row["mesh"]) * row["scale"] @ understory.basis(root)
            roots = self.station(offsets[:, :2]+root["xyz_m"][:2])
            rim = .135 if row["mesh"] == lowplants.CLUMP else .21
            patches.append(sh.MultiPoint(roots).convex_hull.buffer(rim, quad_segs=4))
        if trunk:
            patches.append(sh.Point(self.station(bed["xyz_m"][:2])).buffer(.44, quad_segs=5))
        area = sh.union_all(patches).convex_hull.simplify(.005)
        assert self.lawn.contains(area), (bed["id"], area.bounds)
        self.soil[bed["id"]] = area
        self.lay(area, "ground", SOIL, "loam")

    def placements(self):
        result = {}
        for key, r in self.rows.items():
            mesh = r["mesh"]
            solid = {}
            if mesh in STOCK:
                mesh = "/Game/World/Regional/Downtown/" + STOCK[mesh]
            else:
                assert mesh == "/Game/Streetscape/SM_Fred_StreetTree"
                solid["trunk_cm"] = [12., 220.]
            result[key] = dict(mesh=mesh, scale=r["scale"],
                               xyz_cm=((np.array(r["xyz_m"])-[0, 0, 10])*[100, -100, 100]).tolist(),
                               rotation=[r.get("pitch_deg", 0), r["yaw_deg"], r.get("roll_deg", 0)],
                               **solid)
        return result


@cache
def low_roots(mesh):
    raw = np.array([v for xyz, _, _ in lowplants.geometry(mesh)[lowplants.PALETTE]
                    for v in xyz if v[2] == 0.])
    assert len(raw)
    return np.unique(raw, axis=0) / 100


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transfer", type=Path, default=TRANSFER)
    parser.add_argument("--actors", type=Path, default=ACTORS)
    args = parser.parse_args()
    import lee_check
    scene = Lee()
    scene.verge()
    scene.plant()
    routes = lee_check.verify(scene, args.transfer, args.actors)
    assert OUT.resolve() == OUT
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "surfaces.npz", **{k: np.concatenate(v) for k, v in scene.surfaces.items()})
    for key, value in dict(materials=dict(sod=kit.SOD, loam=kit.SOIL),
                           placements=scene.placements(), routes=routes).items():
        (OUT / (key+".json")).write_text(json.dumps(value, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
