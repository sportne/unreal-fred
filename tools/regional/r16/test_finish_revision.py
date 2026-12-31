"""Offline tests for the streamed finish revision. No Unreal process or installed data."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


def importer(folder):
    d = SimpleNamespace(ROOT=folder, digest=lambda raw: sha256(raw).hexdigest(),
                        read=lambda path: json.loads(path.read_bytes()))
    b = SimpleNamespace(d=d, dt=Mock(), A=Mock(), W=Mock(), E=Mock())
    spec = importlib.util.spec_from_file_location("ue_finish", Path(__file__).with_name("ue_finish.py"))
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, unreal=Mock(), ue_blocks=b), patch.object(sys, "path", sys.path.copy()), \
            patch.object(sys, "dont_write_bytecode"), patch.dict(os.environ, FRED_R16_MODE="install"):
        spec.loader.exec_module(mod)
    mod.OUT = folder
    return mod


CELL, ADDED = "X95Y101", "X94Y101"
KEY, EXTRA = "Finish_" + CELL, "Finish_" + ADDED
LABEL, SPAWN = "StreetFinish_" + CELL, "StreetFinish_" + ADDED
SLAB = "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab"


def cell(key, x):
    group = dict(mesh=key, ids=[], shadow=False, distance=55_000)
    return dict(pivot=[x, 45_000, 0], groups={key: group})


def asset(path):
    return SimpleNamespace(get_path_name=lambda: path + "." + path.split("/")[-1])


@patch.dict(os.environ, FRED_R16_ADD_PAINT="1")
class FinishRevision(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.f = f = importer(self.root)
        (self.root / "previous_faces").mkdir()
        old = self.mesh(KEY, [(SLAB, b"s")], previous=True)
        self.old = dict(stock={SLAB: "pinned"}, placements={}, cells={CELL: cell(KEY, -135_000)},
                        meshes={KEY: old})
        raw = json.dumps(self.old).encode()
        (self.root / "previous_inputs.json").write_bytes(raw)
        binding = dict(mesh=asset("/old").get_path_name(), materials=[asset(SLAB).get_path_name()],
                       placements=[], collision="NoCollision", distance=55_000)
        actor = dict(package="/actors/pinned", groups={KEY: binding})
        receipt = dict(input_sha=f.d.digest(raw), assets={"/old": "old"}, actors={LABEL: actor})
        for name in ("install", "verify"):
            (self.root / (name + ".json")).write_text(json.dumps(receipt))
        self.plan = deepcopy(self.old)
        self.plan["cells"][ADDED] = cell(EXTRA, -165_000)
        self.plan["meshes"][KEY] = self.mesh(KEY, [(f.WHITE, b"w"), (SLAB, b"s")])
        self.plan["meshes"][EXTRA] = self.mesh(EXTRA, [(f.YELLOW, b"y")])

    def mesh(self, key, parts, previous=False):
        folder = self.root / "previous_faces" if previous else self.root
        raw = b"".join(bytes([value]) * 96 for _, faces in parts for value in faces)
        (folder / (key + ".bin")).write_bytes(raw)
        return dict(slots=[[m, len(data)] for m, data in parts],
                    triangles=len(raw) // 96, sha=self.f.d.digest(raw))

    def test_slot_insertion_and_new_paint_only_actor(self):
        f = self.f
        expected, previous = f.revision_inputs(self.plan, "new")
        report = dict(input_sha="new", assets={"/swap": "swap", "/add": "add"})
        meshes = {path: asset(path) for path in (SLAB, f.WHITE, f.YELLOW)}
        meshes.update({KEY: asset("/swap"), EXTRA: asset("/add")})

        def old_mesh(key, row, stock, assets):
            self.assertEqual((key, row), (KEY, self.old["meshes"][KEY]))
            assets["/old"] = "old"
            return asset("/old")

        f.b.mesh = old_mesh
        changes = f.revisions(self.plan, meshes, report, expected, previous)
        self.assertEqual(set(changes), {LABEL})
        self.assertEqual(expected["assets"], report["assets"])
        self.assertEqual(f.dt.readback.call_count, 2)
        actor, added = expected["actors"][LABEL], expected["actors"][SPAWN]
        self.assertEqual(actor["package"], "/actors/pinned")
        self.assertEqual(actor["groups"][KEY]["materials"], [meshes[m].get_path_name() for m in (f.WHITE, SLAB)])
        self.assertIsNone(added["package"])
        self.assertEqual(added["groups"], {EXTRA: dict(mesh="/add.add", collision="NoCollision", distance=55_000,
            placements=[], materials=[meshes[f.YELLOW].get_path_name()])})

    def test_no_replacement_reassignment_or_nonpaint(self):
        f = self.f
        for parts in ([(SLAB, b"t")], [(f.WHITE, b"s")], [(SLAB, b"st")], [(f.WHITE, b"ww"), (SLAB, b"s")]):
            self.plan["meshes"][KEY] = self.mesh(KEY, parts)
            with self.subTest(parts=parts), self.assertRaises(AssertionError):
                f.revision_inputs(self.plan, "new")

    def test_layout_is_pinned(self):
        for change in (lambda p: p["cells"][CELL]["pivot"].reverse(),
                       lambda p: p["cells"][ADDED]["pivot"].reverse(),
                       lambda p: p["cells"][ADDED]["groups"][EXTRA].update(shadow=True),
                       lambda p: p["placements"].update(tree={}), lambda p: p["stock"].clear(),
                       lambda p: p["meshes"].pop(KEY), lambda p: p["meshes"].pop(EXTRA)):
            plan = deepcopy(self.plan)
            change(plan)
            with self.assertRaises((AssertionError, KeyError)):
                self.f.revision_inputs(plan, "new")

    def test_stale_snapshots_rejected_before_assets(self):
        self.f.MODE = "assets"
        for name in ("verify.json", "previous_inputs.json", "previous_faces/" + KEY + ".bin", EXTRA + ".bin"):
            path = self.root / name
            with patch.object(Path, "read_bytes", lambda p, read=Path.read_bytes: b"{}" if p == path else read(p)):
                with self.subTest(name=name), self.assertRaises(AssertionError):
                    self.f.revision_inputs(self.plan, "new")

    def test_default_revision_disallows_expansion_and_verify_needs_no_snapshot(self):
        with patch.dict(os.environ, FRED_R16_ADD_PAINT="0"), self.assertRaises(AssertionError):
            self.f.revision_inputs(self.plan, "new")
        self.f.MODE = "verify"
        with patch.object(Path, "read_bytes", side_effect=AssertionError):
            self.assertEqual(self.f.revision_inputs(self.plan, "new"), (None, None))


if __name__ == "__main__":
    unittest.main()
