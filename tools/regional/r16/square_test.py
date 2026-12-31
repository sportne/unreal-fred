"""Desktop tests for the signed release, placement contract and banner fit."""
import ast
from collections import Counter
import hashlib
import json
import math
from math import hypot
from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __package__:
    from . import light_pins, square
else:
    import light_pins, square

cloth = square.cloth


def definitions(script, names, **environment):
    """Exercise the actual guard bodies without loading the UE editor bindings."""
    tree = ast.parse(script.read_bytes())
    tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in names]
    assert {f.name for f in tree.body} == set(names)
    space = dict(Path=Path, hashlib=hashlib, json=json, math=math, re=re, **environment)
    exec(compile(tree, str(script), "exec"), space)
    return space


def rod_distance(a, b, z):
    """Closest point of an edge to a rail axis, in local centimetres."""
    dx, dz = b[0]-a[0], b[2]-a[2]
    t = max(0, min(1, -(a[0]*dx + (a[2]-z)*dz) / (dx*dx + dz*dz or 1)))
    return hypot(a[0]+t*dx, a[2]-z+t*dz)


class MarketSquare(unittest.TestCase):
    def test_release(self):
        ledger = square.read("installed")
        level = square.ROOT / "Content/World/MarketStreets/L_MarketStreets.umap"
        self.assertEqual(square.sha(level), square.CROWN)
        self.assertEqual(ledger["map_sha256"], square.CROWN)
        self.assertEqual(len(ledger["actors"]), 291)
        self.assertTrue(square.signed(cloth.PALETTE, square.PINS[cloth.PALETTE], square.sha(square.file(cloth.PALETTE))))
        packages = {p.name: square.sha(p) for p in (square.ROOT / "Content/Streetscape").glob("*.uasset")}
        square.published(packages)

    def test_prop_levels(self):
        published = square.read("published")["packages"]
        base = square.read("junction_base")
        names = ("StreetTree", "BroadTree", "CurbLantern")
        self.assertEqual(set(square.PROP_LEVELS), {"/Game/Streetscape/SM_Fred_" + name for name in names})
        for package, (before, after) in square.PROP_LEVELS.items():
            path = square.file(package)
            self.assertEqual(before, published[path.name])
            self.assertEqual(before, base[path.relative_to(square.ROOT).as_posix()])
            self.assertTrue(square.signed(package, before, before))
            self.assertTrue(square.signed(package, before, after))
            self.assertFalse(square.signed(package, after, after))
            changed = hashlib.sha256(path.read_bytes() + b"x").hexdigest()
            self.assertFalse(square.signed(package, before, changed))
            for other, (_, wrong) in square.PROP_LEVELS.items():
                if other != package:
                    self.assertFalse(square.signed(package, before, wrong))

    def test_successor_guards(self):
        # Simulate verified successors without changing the real POST or any packages.
        lamps = sorted(set(light_pins.PRE) - {cloth.PALETTE})
        changed = {square.file(k): k.encode() for k in lamps}
        post = {k: hashlib.sha256(changed[square.file(k)]).hexdigest() for k in lamps}

        class Release(type(square.ROOT)):
            def read_bytes(self):
                return changed[self] if self in changed else super().read_bytes()

        def match(package, original, actual):
            with patch.object(light_pins, "POST", post):
                return square.signed(package, original, actual)

        src, root = square.SOURCE, Release(square.ROOT)
        pub = definitions(src / "publish.py",
            ["sha", "read", "digest", "check_base", "check_utility_base", "check_character_base"],
            ROOT=root, HERE=src, UTILITY_PIN=src/"utility_base.json", CHARACTER_PIN=src/"character_base.json",
            INDEX=src/"published.json", DISK=root/"Content/Streetscape", DEST="/Game/Streetscape")
        place = definitions(src / "place.py", ["proxies", "rows", "specs"],
            pub=pub, SOURCE=src/"placements.json", GUARDS={"character": pub["check_character_base"]},
            LAYERS={"character": src/"character.json", "utilities": src/"utilities.json"},
            env={"elevations": lambda _: []}, u=SimpleNamespace(load_asset=lambda _: None))

        # Empty specs still execute the entire nested file and actor checks.
        def accept(matcher):
            self.assertEqual(len(place["rows"]("character", match_package=matcher)), 220)
            self.assertEqual(place["specs"]([], "character", signed_visuals=True, match_package=matcher), ({}, {}))

        def reject(**options):
            with self.assertRaisesRegex(AssertionError, "4A.1 changed"):
                place["rows"]("character", **options)
            with self.assertRaisesRegex(AssertionError, "4A.1 changed"):
                place["specs"]([], "character", signed_visuals=True, **options)

        accept(match)
        reject()
        reject(match_package=square.signed)
        for target in (square.file(lamps[0]), root/"Content/Streetscape/M_Fred_LanternCast.uasset",
                       *(square.file(k) for k in square.PROP_LEVELS), root/"tools/phase4a/placements.json",
                       root/"Art/Library/Streetscape/Lantern.blend"):
            original = changed.copy()
            changed[target] = changed[square.file(lamps[-1])]
            reject(match_package=match)
            changed = original
        changed[root/"Content/Streetscape/SM_Fred_Hydrant.uasset"] = b"other prop"
        reject(match_package=lambda *_: True)
        changed.clear()
        accept(square.signed)

    def test_ownership(self):
        for parent in (square.MAIN, square.OWNER):
            pin = square.PINS[parent]
            self.assertTrue(square.needs_install(parent, 1, pin, True))
            for apply in (True, False):
                self.assertFalse(square.needs_install(parent, 298, "lighting revision", apply))
                for count in (0, 2, 297, 299):
                    with self.assertRaises(ValueError):
                        square.needs_install(parent, count, pin, apply)
            for digest, apply in (("edited", True), (pin, False)):
                with self.assertRaises(ValueError):
                    square.needs_install(parent, 1, digest, apply)

    def test_hosts(self):
        rows = square.read("character")["placements"]
        distances = square.ranges(rows)
        self.assertEqual(Counter(distances.values()), {0: 71, 20000: 58, 40000: 153, 55000: 15})
        for row in rows:
            if "host" in row:
                self.assertEqual(distances[row["id"]], distances[row["host"]])
        panels = list(square.banners(rows))
        self.assertEqual(set(distances) - square.read("installed")["actors"].keys(), {p[0] for p in panels})
        self.assertEqual(sorted(Counter(p[2] for p in panels).values()), [2, 2, 2])
        with self.assertRaises(AssertionError):
            square.ranges(rows[:-1] + [rows[0]])
        rows[-1]["yaw"] = 90
        with self.assertRaises(AssertionError):
            square.ranges(rows)

    def test_fabric(self):
        signatures = set()
        for style in cloth.FABRICS:
            (verts, ids), digest = cloth.fabric(style)
            signatures.add(digest)
            self.assertEqual(len(verts), 3*len(ids))
            self.assertEqual(set(ids), {0})
            self.assertEqual(len(set(pt[5:] for pt in verts)), 7)
            self.assertEqual((min(pt[1] for pt in verts), max(pt[1] for pt in verts)), (12, 70))
            self.assertGreater(min(pt[2] for pt in verts), 287)
            edges = Counter()
            for a, b, c in zip(verts[::3], verts[1::3], verts[2::3]):
                self.assertTrue(a[5:] == b[5:] == c[5:])
                uv = (b[3]-a[3])*(c[4]-a[4]) - (c[3]-a[3])*(b[4]-a[4])
                self.assertGreater(abs(uv), 1e-7)
                for pt, nxt in ((a,b), (b,c), (c,a)):
                    edges[pt[:3], nxt[:3]] += 1
            self.assertEqual(max(edges.values()), 1)
            # Four open sleeve ends. No seams through the cloth or across ink colors.
            openings = Counter()
            for a, b in edges:
                for height in (290, 508):
                    self.assertGreater(rod_distance(a, b, height), 1.8)
                if (b, a) not in edges:
                    self.assertEqual(a[1], b[1])
                    z = 290 if a[2] < 400 else 508
                    self.assertLessEqual(max(abs(a[2]-z), abs(b[2]-z)), 5.001)
                    openings[a[1], z] += 1
            self.assertEqual(openings, {(y,z):11 for y in (12,70) for z in (290,508)})
        self.assertEqual(len(signatures), 3)


if __name__ == "__main__":
    unittest.main()
