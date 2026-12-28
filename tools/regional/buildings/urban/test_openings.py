"""Inspect the actual cut surfaces, joinery and hinges without a Blender session."""

import math
import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storefronts import form
from urban import urban_openings

A, B = (5.0, 3.0), (-2.2, 12.6)  # 12 m wall, neither axis aligned nor front facing.
MIX = [
    {"id": "lower", "kind": "sash", "x": 1.6, "width": 1.2, "z": 0.57, "top": 2.3},
    {
        "id": "upper",
        "kind": "round",
        "x": 1.6,
        "width": 1.3,
        "z": 3,
        "top": 5.4,
        "rise": 0.73,
    },
    {
        "id": "case",
        "kind": "glass",
        "x": 4,
        "width": 2.5,
        "z": 0.4,
        "top": 2.8,
        "panes": 3,
        "transom": 0.48,
    },
    {
        "id": "lot",
        "kind": "door",
        "x": 7,
        "width": 2.64,
        "z": 0,
        "top": 2.77,
        "leaves": 2,
        "sidelites": 0.36,
        "transom": 0.56,
        "panes": 4,
        "depth": 0.52,
    },
    {
        "id": "main",
        "kind": "fanlight",
        "x": 10,
        "width": 2,
        "z": 0.17,
        "top": 3.56,
        "stained": ["ruby", "cobalt", "gold"],
        "leaf": "cherry",
    },
]


def wall(tier="economy", openings=MIX, finish="brick"):
    f = form.Assembly(
        {"id": "building", "width": 12}, {"finishes": {"sash": "iron"}}, tier
    )
    urban_openings.add(f, "side", A, B, -0.25, 6, finish, openings)
    return f


def surfaces(f):
    """Recover the physical wall frame from the assembled mesh placements."""
    for row in f.items.values():
        mesh = row["mesh"]
        if mesh == "wall_unit":
            geometry = [("cream", [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], None)]
        else:
            geometry = f.parts[mesh]
        for slot, points, _ in geometry:
            local = []
            for p in points:
                x, y, z = form.transform(p, row["loc"], row["yaw"], row["scale"])
                x, y = x - A[0], y - A[1]
                local.append((-0.6 * x + 0.8 * y, -0.8 * x - 0.6 * y, z))
            yield row["overrides"].get(slot, slot), local


def first_hit(faces, origin, direction):
    """Ray against the convex mesh faces. Ignore backfaces and hits behind us."""

    def dot(u, v):
        return sum(a * b for a, b in zip(u, v))

    def sub(p, q):
        return [a - b for a, b in zip(p, q)]

    def cross(u, v):
        return [u[i - 2] * v[i - 1] - u[i - 1] * v[i - 2] for i in range(3)]

    hit = (math.inf, "")
    for material, poly in faces:
        a, b, c = poly[:3]
        n = cross(sub(b, a), sub(c, a))
        den = dot(direction, n)
        if den >= -1e-12:
            continue
        t = dot(sub(a, origin), n) / den
        if not 0 < t < hit[0]:
            continue
        point = [x + t * d for x, d in zip(origin, direction)]
        if all(
            dot(cross(sub(p, poly[i - 1]), sub(point, p)), n) >= -1e-12
            for i, p in enumerate(poly)
        ):
            hit = (t, material)
    return hit


class Openings(unittest.TestCase):
    def test_light_kick_plate_matches_the_detailed_front_on_both_leaves(self):
        def plates(f, key):
            return [
                pts
                for slot, pts, _ in f.parts[f.items[key]["mesh"]]
                if slot == "brass" and max(z for _, _, z in pts) < 0.1
            ]

        light = wall(openings=[MIX[3]])
        rich = wall("detailed", [MIX[3]])
        for key in light.design["doors"][0]["leaf_ids"]:
            self.assertEqual(light.items[key]["loc"], rich.items[key]["loc"])
            (front,) = plates(light, key)
            self.assertEqual(len(front), 4)
            self.assertEqual({p[1] for p in front}, {-0.003})
            self.assertEqual(len(plates(rich, key)), 6)
            self.assertIn(front, plates(rich, key))
        for option in ({"paneled": True}, {"lights": [3, 4]}):
            f = wall(openings=[dict(MIX[3], **option)])
            for key in f.design["doors"][0]["leaf_ids"]:
                self.assertEqual(plates(f, key), [])

    def test_abutting_wings_merge_piers_and_leave_no_party_face(self):
        # A tall wing and a lower room meet at station 4. The left pier
        # should remain continuous past the room's roof.
        cuts = [(4, 8, 0, 3), (1, 4, 0, 6)]
        panes = urban_openings.remaining(-3, 9, 0, 6, cuts)
        self.assertEqual(panes, [[-3, 1, 0, 6], [8, 9, 0, 3], [4, 9, 3, 6]])
        self.assertEqual(urban_openings.remaining(1, 8, 0, 3, [(1, 8, 0, 3)]), [])

    def test_direct_gable_insert_reuses_wall_mesh(self):
        fitted = wall(openings=[MIX[0]])
        rec = fitted.design["windows"][0]
        bare = form.Assembly(fitted.site, {"finishes": {"sash": "iron"}}, "economy")
        gable = urban_openings.place(
            bare, "loft/1", MIX[0], "brick", rec["loc"], rec["yaw"], "left"
        )
        self.assertEqual(len(bare.items), 1)
        self.assertEqual(
            bare.items[gable["id"]]["mesh"], fitted.items[rec["id"]]["mesh"]
        )

    def test_tiers_share_plan_and_hinges(self):
        original = deepcopy(MIX)
        light, rich = wall(), wall("detailed")
        self.assertEqual(MIX, original)
        self.assertEqual(light.design, rich.design)
        self.assertEqual(light.items.keys(), rich.items.keys())
        self.assertEqual(len(light.design["windows"]), 3)
        self.assertEqual(len(light.design["doors"]), 2)
        self.assertLess(
            sum(len(poly) - 2 for _, poly in surfaces(light)),
            sum(len(poly) - 2 for _, poly in surfaces(rich)),
        )
        for door in rich.design["doors"]:
            self.assertEqual(len(door["leaf_ids"]), 2)
            for i, name in enumerate(door["leaf_ids"]):
                leaf = rich.items[name]
                self.assertEqual(leaf["loc"], light.items[name]["loc"])
                self.assertAlmostEqual(leaf["loc"][2], door["z"] + 0.003)
                x, y, _ = [u - v for u, v in zip(leaf["loc"], door["loc"])]
                self.assertAlmostEqual(
                    -0.6 * x + 0.8 * y, (2 * i - 1) * door["leaf_width"], places=5
                )
                self.assertAlmostEqual(
                    -0.8 * x - 0.6 * y, door["depth"] + 0.035, places=5
                )
                self.assertIn("brass", {s for s, _, _ in rich.parts[leaf["mesh"]]})
        reordered = wall(openings=MIX[::-1])
        self.assertEqual(light.items, reordered.items)

    def test_exact_wall_area_including_arched_spandrels(self):
        f = wall()
        area = 0
        for p in f.items.values():
            if p["mesh"] == "wall_unit":
                area += p["scale"][0] * p["scale"][2]
            elif p["mesh"] == "urban_spandrels":
                for _, tri, _ in f.parts[p["mesh"]]:
                    drawn = (
                        sum(
                            tri[i - 1][0] * v[2] - tri[i - 1][2] * v[0]
                            for i, v in enumerate(tri)
                        )
                        / 2
                    )
                    self.assertGreater(drawn, 0)
                    area += drawn * p["scale"][0] * p["scale"][2]
        expected = 12 * 6.25
        for op in MIX:
            expected -= op["width"] * (op["top"] - op["z"])
            if op["kind"] in ("round", "fanlight"):
                rise = op.get("rise", op["width"] / 2)
                expected += op["width"] * rise * (1 - 6 * math.sin(math.pi / 24))
        self.assertAlmostEqual(area, expected)

    def test_recess_returns_seen_from_both_directions(self):
        for tier in ("economy", "detailed"):
            faces = list(surfaces(wall(tier)))
            # At Y=0 each ray is still inside the aperture. Midway to the
            # frame it should strike the appropriate inward-facing return.
            for op in MIX:
                x, z, d = op["x"], op["z"], op.get("depth", 0.095)
                for sign in (-1, 1):
                    u = x + sign * (op["width"] / 2 - d / 2)
                    distance, _ = first_hit(
                        faces, (u - sign, -1, z + 0.54), (sign, 1, 0)
                    )
                    self.assertAlmostEqual(distance, 1 + d / 2, places=5, msg=op["id"])
                v = op["top"] - d / 2
                distance, _ = first_hit(faces, (x, -1, v - 1), (0, 1, 1))
                self.assertAlmostEqual(distance, 1 + d / 2, places=5, msg=op["id"])

    def test_curved_returns_meet_the_spandrels_on_both_shoulders(self):
        op = MIX[1]
        for tier in ("economy", "detailed"):
            faces = list(surfaces(wall(tier, openings=[op])))
            for chord in (0, 4, 8, 15, 19, 23):
                angle = (chord + 0.5) * math.pi / 24
                dx, dz = math.cos(angle), math.sin(angle)
                fraction = math.cos(math.pi / 48)
                x = op["x"] + op["width"] / 2 * dx * fraction
                z = op["top"] - op["rise"] * (1 - dz * fraction)
                t = 1 + 0.095 / 2
                start = (x - 0.4 * t * dx, -1, z - 0.4 * t * dz)
                distance, material = first_hit(faces, start, (dx * 0.4, 1, dz * 0.4))
                self.assertAlmostEqual(distance, t, places=5)
                self.assertEqual(material, "trim")

    def test_stone_hood_outside_glass_and_below_upper_sill(self):
        for op in (MIX[1], MIX[4]):
            counts = []
            for tier in ("economy", "detailed"):
                f = wall(tier, openings=[dict(op, hood=True)])
                (rec,) = f.design["windows"] + f.design["doors"]
                mesh = f.parts[f.items[rec["id"]]["mesh"]]
                hood = [p for slot, pts, _ in mesh if slot == "slate" for p in pts]
                counts.append(len(hood))
                radius = rec["width"] / 2
                spring = rec["height"] - rec["rise"]
                for x, y, z in hood:
                    outside = (x / radius) ** 2 + (
                        max(0, z - spring) / rec["rise"]
                    ) ** 2
                    self.assertGreaterEqual(outside, 1 - 1e-8)
                peak = max(z for _, _, z in hood) - rec["height"]
                self.assertGreater(peak, 0.1)
                if rec["kind"] == "fanlight":
                    self.assertLessEqual(peak, 0.135)
                    self.assertGreater(0.23 - 0.067 - peak, 0.025)
                faces = list(surfaces(f))
                # Two projecting shoulder blocks and a keystone over the fan.
                for sign in (-1, 1):
                    p = (op["x"] + sign * (radius + 0.1), -1, rec["z"] + spring - 0.07)
                    d, mat = first_hit(faces, p, (0, 1, 0))
                    self.assertEqual(mat, "stone")
                    self.assertLess(d, 0.9)
                p = (op["x"], -1, op["top"] + 0.06)
                self.assertAlmostEqual(
                    first_hit(faces, p, (0, 1, 0))[0], 0.816, places=5
                )
            self.assertLess(*counts)

    def test_painted_leaves_form_a_recessed_meeting_joint(self):
        door = MIX[4]
        for tier in ("economy", "detailed"):
            faces = list(surfaces(wall(tier, openings=[door])))
            for sign in (-1, 1):

                def sample(offset, faces=faces, sign=sign):
                    return first_hit(
                        faces, (door["x"] + sign * offset, -1, 0.84), (0, 1, 0)
                    )

                seam, color = sample(0.003)
                stile, paint = sample(0.023)
                self.assertEqual((color, paint), ("dark", "cherry"))
                self.assertAlmostEqual(seam - stile, 0.008, places=5)

    def test_cottage_entry_has_aligned_lights_and_recessed_kick_panels(self):
        shop = dict(
            MIX[3],
            leaves=1,
            width=2.7,
            top=2.235,
            sidelites=0.76,
            transom=0,
            lights=[3, 4],
            leaf="cedar",
        )
        for tier in ("economy", "detailed"):
            f = wall(tier, [shop])
            (door,) = f.design["doors"]
            self.assertAlmostEqual(door["leaf_width"], 1.054)
            self.assertEqual(len(door["leaf_ids"]), 1)
            faces = list(surfaces(f))

            def hit(x, z, faces=faces):
                return first_hit(faces, (shop["x"] + x, -1, z), (0, 1, 0))

            for a, b, cols, color in (
                (-1.242, -0.635, 2, "iron"),
                (-0.416, 0.416, 3, "cedar"),
                (0.635, 1.242, 2, "iron"),
            ):
                # Check all 28 exposed lights along with every rail and
                # mullion. The paired sidelites stay on the stationary frame.
                low, high = 0.003 + 0.26 * 2.169, 2.06
                for i in range(cols):
                    x = a + (b - a) * (i + 0.5) / cols
                    for j in range(4):
                        z = low + (high - low) * (j + 0.5) / 4
                        self.assertEqual(hit(x, z)[1], "street_glass")
                        if i:
                            self.assertEqual(hit(a + i * (b - a) / cols, z)[1], color)
                        if j:
                            self.assertEqual(
                                hit(x, low + j * (high - low) / 4)[1], color
                            )
                field, paint = hit((a + b) / 2, 0.285)
                self.assertEqual(paint, color)
                self.assertGreater(field, hit((a + b) / 2, 0.51)[0] + 0.01)

    def test_single_paneled_leaf_has_no_glass_or_meeting_bevel(self):
        door = dict(MIX[3], leaves=1, width=1.15, sidelites=0, transom=0, paneled=True)
        for tier in ("economy", "detailed"):
            f = wall(tier, [door])
            (entry,) = f.design["doors"]
            (leaf,) = entry["leaf_ids"]
            slots = {
                slot
                for name in (entry["id"], leaf)
                for slot, _, _ in f.parts[f.items[name]["mesh"]]
            }
            self.assertNotIn("glass", slots)
            self.assertIn("door", slots)
            self.assertFalse(
                any(slot == "dark" for slot, _, _ in f.parts[f.items[leaf]["mesh"]])
            )
        with self.assertRaises(ValueError):
            wall(openings=[dict(door, lights=[3, 4])])

    def test_peaked_hood_wraps_an_open_fan(self):
        for op in (MIX[1], MIX[4]):
            for tier in ("economy", "detailed"):
                f = wall(tier, [dict(op, hood="pediment")])
                (rec,) = f.design["doors"] + f.design["windows"]
                part = f.parts[f.items[rec["id"]]["mesh"]]
                pediment = [p for slot, pts, _ in part if slot == "slate" for p in pts]
                h, r = rec["height"], rec["width"] / 2
                self.assertAlmostEqual(max(z for x, y, z in pediment), h + 0.375)
                self.assertAlmostEqual(max(abs(x) for x, y, z in pediment), r + 0.235)
                faces = list(surfaces(f))
                for sign in (-1, 1):
                    # The raking cap descends toward each outside bracket.
                    cap = max(z for x, _, z in pediment if sign * x > r + 0.23)
                    self.assertLess(cap, h + 0.05)
                    x = rec["x"] + sign * (r + 0.125)
                    pos = x, -1, rec["z"] + cap - 0.255
                    distance, paint = first_hit(faces, pos, (0, 1, 0))
                    self.assertEqual(paint, "stone")
                    self.assertLess(distance, 0.94)
                for x, _, z in pediment:
                    if abs(x) < r:
                        self.assertGreaterEqual(
                            z,
                            h - rec["rise"] + rec["rise"] * math.sqrt(1 - (x / r) ** 2),
                        )
                ray = (op["x"] + 0.15, -1, op["top"] - 0.28)
                self.assertGreater(first_hit(faces, ray, (0, 1, 0))[0], 1.08)

    def test_glass_leaf_and_fan_are_behind_the_wall(self):
        for tier in ("economy", "detailed"):
            faces = list(surfaces(wall(tier)))

            def front(x, z, faces=faces):
                d, mat = first_hit(faces, (x, -1, z), (0, 1, 0))
                self.assertGreater(d, 1.08)
                self.assertLess(d, 1.65)
                return mat

            self.assertEqual(front(1.36, 1.23), "street_glass")
            self.assertEqual(front(1.6, 1.23), "iron")
            self.assertEqual(front(4.15, 2.6), "street_glass")
            self.assertEqual(front(6.53, 1.51), "street_glass")
            self.assertEqual(front(8.10, 1.51), "street_glass")
            self.assertEqual(front(9.67, 1.17), "cherry")
            colors = {
                front(10 + 0.51 * math.cos(t), 2.56 + 0.51 * math.sin(t))
                for t in ((i + 0.5) * math.pi / 8 for i in range(8))
            }
            self.assertEqual(colors, {"ruby", "cobalt", "gold"})
            for sign in (-1, 1):
                hit = first_hit(faces, (10 + sign * 0.92, -1, 3.40), (0, 1, 0))
                self.assertAlmostEqual(hit[0], 1, places=5)
                self.assertEqual(hit[1], "d_brick")

    def test_no_inferred_entrances_or_transoms(self):
        f = wall(openings=[])
        self.assertEqual(len(f.items), 1)
        self.assertEqual(f.design["doors"], [])
        glass = dict(MIX[2], transom=0)
        only = wall(openings=[glass], finish="taupe")
        self.assertEqual(only.design["doors"], [])
        self.assertEqual(
            first_hit(list(surfaces(only)), (4.15, -1, 2.35), (0, 1, 0))[1],
            "street_glass",
        )
        entry = dict(MIX[3], leaves=1, width=1.12, sidelites=0, transom=0)
        alone = wall(openings=[entry])
        self.assertEqual(len(alone.design["doors"][0]["leaf_ids"]), 1)
        self.assertAlmostEqual(alone.design["doors"][0]["leaf_height"], 2.704)

    def test_share_geometry_and_keep_courses_aligned(self):
        a = MIX[2]
        b = dict(a, id="copy", x=7.5, z=3.1, top=5.5, sash="pine")
        f = wall(openings=[a, b])
        ids = [op["id"] for op in f.design["windows"]]
        self.assertEqual(f.items[ids[0]]["mesh"], f.items[ids[1]]["mesh"])
        for key in ids:
            row = f.items[key]
            du, dv, u, v = row["wall_uv"]
            for slot, pts, uv in f.parts[row["mesh"]]:
                if slot != "dark":
                    continue
                for (x, y, z), (s, t) in zip(pts, uv):
                    if y:
                        continue
                    a, b, c = row["loc"]
                    self.assertAlmostEqual(u + s * du, (-0.6 * a + 0.8 * b + x) / 2.16)
                    self.assertAlmostEqual(v + t * dv, (c + z) / 1.92)

    def test_reject_invalid_cuts(self):
        for bad in (
            [MIX[0], dict(MIX[0], id="copy", x=2.65)],
            [dict(MIX[0], x=0.01)],
            [dict(MIX[3], sidelites=1.2)],
            [dict(MIX[1], rise=2.3)],
            [dict(MIX[2], panes=0)],
            [dict(MIX[2], top=6.5)],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                wall(openings=bad)


if __name__ == "__main__":
    unittest.main()
