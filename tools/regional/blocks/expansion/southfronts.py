"""Rebuild selected exteriors on published C2 and C3 divisions.

sharedc2 emits each unaffected co-owner once, across all blocks.
"""

import hashlib
import json
import struct
from collections import defaultdict
from dataclasses import replace
from functools import cache

from . import public
from .fronts import Block, c, h, regional, sh
from .westfronts import canopy

HIDE = ("SM_Keep_C2_building_block_0", "SM_Keep_C2_building_block_10")
CUT = (
    2317194,
    2317211,
    2317226,
    2317139,
    2312960,
    2317557,
    2317054,
    2317126,
    2317116,
    2317281,
    2312483,
    2312489,
    2316893,
    2316913,
    2316964,
    2316977,
    2316983,
    2316686,
    2324578,
    2317670,
    2321801,
    2316385,
    2320211,
    2317680,
    2324601,
    2321822,
    2310069,
    2310965,
    2310972,
    2310998,
    2311045,
    2307480,
    2310237,
)


TILES = {
    "SM_Keep_C314_building_block_0": ("C314", -1000, -1000),
    "SM_Keep_C315_building_block_0": ("C315", 1000, -1000),
    "SM_Keep_C320_building_block_0": ("C320", -1000, 1000),
}


def pivot(name):
    _, x, y = TILES.get(name, ("C2", 0, 0))
    return [x * 100, -y * 100, -1000]


@cache
def publication():
    rows = json.loads(c.INDEX.read_bytes())["rows"]
    published, shapes = {}, {}
    previous = None
    for name in (*HIDE, *TILES):
        tile, dx, dy = TILES.get(name, ("C2", 0, 0))
        file = f"c3/blender/publish/{tile}" if tile != "C2" else "c2/blender/publish"
        if previous != tile:
            previous = tile
            raw = json.loads(
                (public.ROOT / "Saved/phase4c" / file / "current.json").read_bytes()
            )
        meshname = name.removeprefix("SM_Keep_").rsplit("_", 1)[0]
        mesh = next(m for m in raw["meshes"] if m["name"] == "SM_WP_" + meshname)
        objects = {r["id"]: r for r in mesh["objects"]}
        row = rows[name]
        if len(row["materials"]) != 1 or row["pivot"] != pivot(name):
            raise ValueError("Check C2 transfer")
        path = row["materials"][0].split(".")[0]
        buf = bytearray()
        for key in row["ids"]:
            faces = []
            divisions = []
            obj = objects[key]
            for part in obj["parts"]:
                a, n = part["start"], part["count"]
                tris = [
                    tuple(tuple(mesh["vertices"][p]) for p in t)
                    for t in mesh["faces"][a : a + n]
                ]
                buf.extend(
                    b"".join(
                        struct.pack("<9f", *(d for pt in t for d in c.ue(pt)))
                        for t in tris
                    )
                )
                faces.extend(("building", t, path) for t in tris)
                if int(key[5:]) in CUT:
                    caps = [
                        sh.Polygon([(p[0] + dx, p[1] + dy) for p in t])
                        for t in tris
                        if c.normal(t)[2] > 1e-4
                    ]
                    divisions.append(sh.orient_polygons(sh.union_all(caps)))
            published[key] = name, faces
            if divisions:
                shapes[int(key[5:])] = tuple(divisions)
        n = len(buf) // 36
        digest = hashlib.sha256(
            buf + struct.pack("<6f", 0, 0, 1, 0, 0, 1) * n + bytes(4 * n)
        ).hexdigest()
        if n != row["triangles"] or digest != row["digest"]:
            raise ValueError(("Changed C2", name))
    return published, shapes


@cache
def parts(owner):
    shapes = publication()[1][owner]
    if owner == 2317126:
        # The tall Charlotte frontage must leave the sidewalk continuous.
        shape = shapes[0]
        pts = [c.street((*p, 0))[:2] for p in shape.exterior.coords]
        adjusted = sh.Polygon([c.xyz(u, max(371.53, v), 0)[:2] for u, v in pts])
        if not adjusted.is_valid or shape.interiors:
            raise ValueError("Check Charlotte setback")
        return (adjusted, *shapes[1:])
    return shapes


class Charlotte(Block):
    def __init__(self, label, ground, plans, wings, porches=None):
        super().__init__(label, ground, plans, porches)
        self.wings = wings
        self.targets.update({regional.owner(k): label for k in wings})
        self.coowners = {
            regional.owner(i): publication()[0][regional.owner(i)] for i in wings
        }

    def sources(self):
        return self.coowners | super().sources()

    def geometry(self):
        return {"BlockBuilding_" + k[5:]: self.build(k)[0] for k in self.sources()}

    def site(self, i):
        return h.footprint(regional.owner(i))

    def obstacles(self):
        return sh.STRtree(
            [self.site(i) for i in self.plans]
            + [s for i in self.wings for s in parts(i)]
            + list(self.retained)
        )

    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if i != recipe.front or not recipe.sections:
            return super().facade(mesh, panels, wall, i, recipe, base, level, cap)
        w = wall.w / len(recipe.sections)
        for k, (wall_mat, paint, name) in enumerate(recipe.sections):
            front = replace(wall, origin=wall.pt(k * w, 0, 0), w=w)
            design = replace(recipe, wall=wall_mat, paint=paint, shop=name, sections=())
            super().facade(mesh, panels, front, i, design, base, level, cap)
            if k % 2 == 0:
                canopy(mesh, front, level + 2.64, paint, 1.03, 0.073, w - 0.073)

    def build(self, key):
        if key not in self.coowners:
            return super().build(key)
        mesh, panels = defaultdict(list), []
        owner = int(key[5:])
        for shape, design in zip(parts(owner), self.wings[owner], strict=True):
            group, lights = self.piece(shape, design)
            for path, faces in group.items():
                mesh[path].extend(faces)
            panels.extend(lights)
        return mesh, panels
