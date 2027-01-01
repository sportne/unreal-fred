"""Distant roof and wall envelopes for two existing World Partition HLOD instances."""

import struct
from collections import defaultdict
from hashlib import sha256

FAR = {
    "0199": {
        "actor": "HLOD_Proxy/L_RegionalStream_Buildings_L0_X0_Y0",
        "package": "2/I5/QYOSDV7N4XJ5RE8W1D92VP",
        "pin": "ced253f22fc68eba21219130b889dd5d536474a0782b3f850085849c8dd652e2",
        "donor": "/Game/R3a/SM_Far_0199",
        "count": 2339,
        "pivot": [21100, 38500, 100],
        "positions": "1fad747d8d13155ec274ac17c6f804109af938340165fa25421d7727cc9b3765",
        "source": "6b6e158c13813efd33db6469478802b8fe092fcc4aeeb499e3731b6154d91507",
        "asset": "f0a507e3e2528751bac81669e81da3a96df5cb26712cd73d28fc334c36300d80",
    },
    "0202": {
        "actor": "HLOD_Proxy/L_RegionalStream_Buildings_L0_X0_Y-2",
        "package": "C/P5/FOJXV9YC44AS1V3JILYB1C",
        "pin": "e9bb9cc8f8a0d68055b7ed712840fcb2494f0cb8a50405e0665c8bdbc72c019a",
        "donor": "/Game/World/Regional/Far/SM_Far_0202",
        "count": 35,
        "pivot": [30800, -68600, 1800],
        "positions": "0bb9f189bb2ce9b909cfce165bd535e4930867d5e57bedf0f62a2920dc08737e",
        "source": "cb5a09b9b0d1cff62f7e57eedc37c838c97d5ad95f94e4df185f8a8290366df3",
        "asset": "eaa4b7149581bca5bbb2874e266029e284dd9160504f320c5313ed466e990efa",
    },
}
# R3a surviving far spans after subtracting earlier house replacements.
REMOVED = {2317207: range(374, 432), 2317173: range(464, 522)}
BRICK = (0.274, 0.089, 0.068)
SLATE = (0.151, 0.175, 0.213)
IVORY = (0.745, 0.715, 0.641)


def civic_masses():
    """Use the detailed roof profiles above simplified closed walls."""
    from expansion import ofronts
    from expansion.fronts import FoldedRoof, c, h
    from expansion.westfronts import walls
    from r17.civic import court, hall

    for owner in REMOVED:
        identity = f"VGIN:{owner}"
        edges = walls(h.footprint(identity))
        group = ofronts.group
        level = group.grade(edges[4], edges[4].w / 2)
        base = min(group.grade(p, p.w / 2) for p in edges) - 1.0
        mesh = defaultdict(list)
        if owner == 2317207:
            recipe = ofronts.PLANS[owner]
            nx, ny, _ = c.street((*edges[recipe.front].n, 0))
            axis = int(abs(nx) < abs(ny))
            eave = level + 3.35 * recipe.floors + recipe.raise_eave + 0.12
            hip = FoldedRoof(h.footprint(identity), axis, recipe.fold, eave)
            hip.mesh(mesh, recipe.roof)
            for p in edges:
                hip.verge(mesh, p, c.BRICK, base)
            # Match the six shafts and stepped parapet on the Princess Anne front.
            # Use a separate mesh to omit all hip flashing at this distance.
            entrance = defaultdict(list)
            wall = edges[recipe.front]
            deck = hall.datum(group, wall)
            x = wall.w / 2
            j = h.Timber(entrance, wall)
            j.box("Ivory", 0, wall.w, deck - 1.77, deck, hall.DECK)
            j.box(
                "Ivory",
                x - hall.HALF,
                x + hall.HALF,
                deck - 1.77,
                deck - 0.44,
                hall.DECK + (hall.COUNT - 1) * hall.TREAD,
                hall.DECK,
            )
            for i in range(6):
                u = x + (i - 2.5) * 3.02
                j.box("Ivory", u - 0.395, u + 0.395, deck, deck + 8.025, 1.585, 0.795)
            j.box("Ivory", -0.162, wall.w + 0.162, deck + 8.025, deck + 10.31, 2.059)
            j.box("Ivory", x - 5.01, x + 5.01, deck + 10.31, deck + 10.692, 2.195)
            yield IVORY, entrance[c.LIB + "Ivory"]
            yield SLATE, mesh[c.LIB + recipe.roof]
            yield BRICK, mesh[c.BRICK]
            continue
        else:
            eave = level + 10.225
            roof = defaultdict(list)
            court.roof(roof, edges, level)
            yield SLATE, roof[c.SLATE] + roof[c.LIB + "pale"]
            # Same stepped drum, clipped octagon and slate crown as court.tower.
            wall = edges[10]
            j = h.Timber(mesh, wall)
            x = wall.w / 2
            z = level + 14.245
            j.box(c.BRICK, x - 2.625, x + 2.625, z - 3.754, z + 2.24, 0.30, -7.56)
            j.box("Ivory", x - 2.958, x + 2.958, z + 2.24, z + 2.647, 0.643, -7.893)
            previous = None
            for dz, r in (
                (2.647, 2.296),
                (7.722, 2.296),
                (8.286, 2.548),
                (9.211, 1.996),
                (9.912, 1.263),
                (10.218, 0.595),
            ):
                a = r * 0.528
                ring = [
                    wall.pt(x + u, z + dz, -3.515 + d)
                    for u, d in ((-a, r), (a, r), (r, a), (r, -a), (a, -r), (-a, -r), (-r, -a), (-r, a))
                ]
                if previous:
                    for i in range(8):
                        c.add(
                            mesh,
                            "Ivory" if dz <= 8.286 else c.SLATE,
                            previous[i - 1],
                            previous[i],
                            ring[i],
                            ring[i - 1],
                        )
                previous = ring
            for i in range(1, 7):
                c.add(mesh, c.SLATE, ring[0], ring[i], ring[i + 1])
            yield IVORY, mesh[c.LIB + "Ivory"]
            yield SLATE, mesh[c.SLATE]
        for p in edges:
            c.add(mesh, c.BRICK, p.pt(0, base, 0), p.pt(p.w, base, 0), p.pt(p.w, eave, 0), p.pt(0, eave, 0))
        yield BRICK, mesh[c.BRICK]


def prepare(out):
    from expansion import hvchatham
    from expansion.fronts import c

    result = {}
    solid = hvchatham.collision()
    for key, spec in FAR.items():
        # The Blender collision shell includes both wings and all four stacks.
        parts = civic_masses() if key == "0199" else [(BRICK, solid[c.BRICK]), (SLATE, solid[c.SLATE])]
        dx, dy, dz = spec["pivot"]
        raw = bytearray()
        for color, faces in parts:
            assert faces
            for tri, _, _ in faces:
                for x, y, z in tri:
                    raw.extend(struct.pack("<3f", x - dx, y - dy, z - 1000 - dz))
                raw.extend(struct.pack("<3f", *color))
        (out / ("Far_" + key + ".bin")).write_bytes(raw)
        result[key] = {"sha": sha256(raw).hexdigest(), "count": len(raw) // 48}
        print("Far", key, len(raw) // 48, "new envelope triangles")
    return result
