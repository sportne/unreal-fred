"""Pure checks for M9 ownership, collision probes and packaged walks."""

import sys
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rehearsal import stage, ue_weld, walk
from rehearsal import ue_probe as probe

A, B = "SM_Regional02_0135", "SM_Regional02_0136"


def fixture():
    sites = [{"ref": "B01", "id": "house", "auxiliary_ids": ["porch"]}, {"ref": "B02", "id": "hold"}]
    manifest = {
        "B01": {
            "id": "house",
            "batch": A,
            "owners": ["house", "porch"],
            "tier": "economy",
            "pivot": [0, 0, 0],
            "triangles": 420,
        }
    }
    plans = {
        name: {
            "removed": [owner],
            "retained": [keep],
            "preserved_assemblies": [],
            "near_before": 26,
            "near_after": 13,
            "triangles_by_site": {owner: 13},
            "pivot": [0, 0, 0],
        }
        for name, owner, keep in ((A, "house", "hold"), (B, "porch", "other"))
    }
    return sites, manifest, plans


class Ownership(unittest.TestCase):
    def test_weld_requires_existing_corner_same_pigment_and_position(self):
        v = -2.317187786102295
        a = (0, 0, 0, -3, v)
        b, c = (1, 0, 0, 1, 0), (0, 1, 0, 0, 1)
        for delta, valid in [(2**-22, True), (2**-21, False)]:
            other = (*a[:4], v + delta)
            shared = ("paint", (other, c, b))
            expected = Counter([("paint", (a, b, c)), shared])
            actual = Counter([("paint", (other, b, c)), shared])
            if valid:
                self.assertEqual(ue_weld.compare(expected, actual), (1, 0, delta))
            else:
                with self.assertRaises(AssertionError):
                    ue_weld.compare(expected, actual)
            with self.assertRaises(AssertionError):
                ue_weld.compare(Counter([("paint", (a, b, c))]), Counter([("paint", (other, b, c))]))
            with self.assertRaises(AssertionError):
                ue_weld.compare(expected, Counter([("wrong", (other, b, c)), shared]))

    def test_production_render_weld_bounds(self):
        a, b, c = (0, 0, 0, 0, 0), (1, 0, 0, 1, 0), (0, 1, 0, 0, 1)
        for cm, uv, valid in (
            (2**-14, 0, True),  # R12B Z at 584.5079 cm
            (0, 2**-21, True),  # R12B V at -3.91927
            (0.001, 1e-5, True),
            (0.00101, 0, False),
            (0, 1.01e-5, False),
        ):
            with self.subTest(cm=cm, uv=uv):
                other = (0, 0, cm, 0, uv)
                shared = ("paint", (other, c, b))
                expected = Counter([("paint", (a, b, c)), shared])
                actual = Counter([("paint", (b, c, other)), shared])
                with self.assertRaises(AssertionError):
                    ue_weld.compare(expected, actual)
                if valid:
                    self.assertEqual(ue_weld.compare(expected, actual, production=True), (1, cm, uv))
                else:
                    with self.assertRaises(AssertionError):
                        ue_weld.compare(expected, actual, production=True)

    def test_production_requires_paired_corners_material_winding_and_counts(self):
        a, b, c = (0, 0, 0, 0, 0), (1, 0, 0, 1, 0), (0, 1, 0, 0, 1)
        other = (0, 0, 2**-14, 0, 2**-21)
        shared = ("paint", (other, c, b))
        expected = Counter([("paint", (a, b, c)), shared])
        mixed = (*other[:3], *a[3:])
        for faces in (
            [("paint", (mixed, b, c)), shared],
            [("paint", (other, c, b)), shared],
            [("wrong", (other, b, c)), shared],
            [shared],
            [("paint", (other, b, c)), shared, shared],
        ):
            with self.subTest(faces=faces), self.assertRaises(AssertionError):
                ue_weld.compare(expected, Counter(faces), production=True)
        foreign = ("wrong", (other, c, b))
        with self.assertRaises(AssertionError):
            ue_weld.compare(
                Counter([("paint", (a, b, c)), foreign]),
                Counter([("paint", (other, b, c)), foreign]),
                production=True,
            )

    def test_auxiliary_cut_in_second_batch_without_a_new_component(self):
        sites, manifest, plans = fixture()
        stage.check_owners(sites, manifest, plans)
        manifest["B01"]["owners"].pop()
        with self.assertRaises(AssertionError):
            stage.check_owners(sites, manifest, plans)

    def test_rejects_cross_batch_claim_on_retained_or_upgraded_owner(self):
        for field in ("retained", "preserved_assemblies"):
            sites, manifest, plans = fixture()
            plans[B][field].append("house")
            with self.assertRaises(AssertionError):
                stage.check_owners(sites, manifest, plans)

    def test_cannot_claim_a_held_building_as_an_auxiliary(self):
        sites, manifest, plans = fixture()
        sites[1]["id"] = "porch"
        with self.assertRaises(AssertionError):
            stage.check_owners(sites, manifest, plans)

    def test_protected_batch_and_wrong_face_count(self):
        sites, manifest, plans = fixture()
        plans[B]["near_after"] -= 1
        with self.assertRaises(AssertionError):
            stage.check_owners(sites, manifest, plans)
        plans[B]["near_after"] += 1
        plans["SM_Regional02_0149"] = plans.pop(B)
        with self.assertRaises(AssertionError):
            stage.check_owners(sites, manifest, plans)

    def test_config_only_allows_exact_appended_section(self):
        original = b"original\r\n"
        tail = (
            b"\r\n[/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings]\r\n"
            b"bEnablePlugin=True\r\nbAllowNetworkConnection=True\r\nSecurityToken="
            + b"A"
            * 32
            + b"\r\nbIncludeInShipping=False\r\nbAllowExternalStartInShipping=False\r\nbCompileAFSProject=False\r\n"
            b"bUseCompression=False\r\nbLogFiles=False\r\nbReportStats=False\r\nConnectionType=USBOnly\r\n"
            b"bUseManualIPAddress=False\r\nManualIPAddress=\r\n"
        )
        self.assertTrue(stage.allowed_config(original, original + tail))
        for saved in (b"edit" + tail, original + tail + tail, original + tail + b"unknown=1"):
            self.assertFalse(stage.allowed_config(original, saved))


def entrance():
    site = {
        "frame": {"origin": [0, 0, 10], "right": [1, 0]},
        "ref": "B01",
        "walk": [-3, -1.5],
        "curb_y": -3.2,
    }
    door = {"id": "door", "loc": [0, 0, 0], "yaw": 0, "side": "front", "depth": 0.145, "landing": {}}
    pad = {"door": "door", "yaw": 0, "toe": [0, -1]}
    model = {"design": {"doors": [door], "landings": [pad]}, "site": site}
    return model, {"paths": [], "stairs": {"door": {"surface": "yard", "length_m": 0.72}}}


class Probes(unittest.TestCase):
    def test_installed_brick_alias_requires_known_brick_tiles(self):
        model, checks = entrance()
        site = model["site"]
        site.update(id="test", walk_material="SiteBrick")
        checks["stairs"]["door"]["surface"] = "walk"
        joint = [[-0.4, -1.5, 0], [0.4, -1.5, 0]]
        checks["paths"] = [{"door": "door", "joint": joint}]
        for tiles in (["C1"], ["C2"], ["C314"], ["C315"], ["C2", "C315"], ["C2", "C320"]):
            survey = {"test": dict(site, tiles=tiles)}
            installed = probe.installed_walk(model, survey)
            ((_, entry, _),) = probe.entries("B01", installed, checks, "mesh")
            self.assertEqual(site["walk_material"], "SiteBrick")
            for material, dz, valid in (
                ("M_MS_Brick", 0, True), ("MI_3M_SiteSlab", 0, False), ("M_MS_Brick", 3, False)
            ):
                def trace(a, b, **kwargs):
                    if a[1] > 150:
                        return probe.wolfe.Hit("terrain", "old", (0, 0, dz), 1, 0, material)
                    return probe.wolfe.Hit("house", "mesh", (0, 0, 0), 1, 0, None)

                issues = []
                probe.wolfe.joint_check(trace, entry, joint, issues)
                self.assertEqual(not issues, valid)
        for tiles in ([], ["C3"], ["C1", "C3"], ["C313"], ["C315", "C313"]):
            self.assertIs(model, probe.installed_walk(model, {"test": dict(site, tiles=tiles)}))
        site["walk_material"] = "SiteSlab"
        self.assertIs(model, probe.installed_walk(model, {"test": dict(site, tiles=["C2"])}))

    def test_project_road_along_door_axis_and_keep_the_entire_route(self):
        model, checks = entrance()
        ((_, entry, _),) = probe.entries("B01", model, checks, "house")
        road = "/Game/World/C3/C314/Meshes/SM_WP_C314_road_block_e02dd4089897b554"
        yard = "/Game/World/C3/C314/Meshes/SM_WP_C314_terrain_block_fdda08827e3fb9cb"
        approach = {"surfaces": {"start": {"mesh": yard}}, "mesh": "house", "yaw": -90}

        def trace(a, b, capsule=False, **kwargs):
            x, out, _ = a
            if b[1] != out:
                if capsule and b[1] > 0:
                    if fault == "bevel_block" and 500 <= out <= 505:
                        return probe.wolfe.Hit("owner", "house", a, 0, 0, None)
                    return None
                stop = -entry.leaf + (probe.wolfe.RADIUS if capsule else 0)
                if out < 0:
                    stop -= 6.2
                return probe.wolfe.Hit("owner", "house", (x, stop, 0), 1, abs(out - stop), None)
            z = 0
            if fault == "offset":
                self.assertAlmostEqual(b[2], -500)
                if x == margin:
                    z = delta
            if fault in ("downhill", "crossfall", "beyond"):
                grade = 0.55 if fault == "downhill" else 0.4
                z = -grade * max(0, out - 104) - 0.1 * x
                if fault == "beyond" and x > 40:
                    z = -501
                if z < b[2]:
                    return None
            point = (x, out, z)
            if out < 104:
                return probe.wolfe.Hit("owner", "house", point, 1, 0, None)
            if out >= edge and not (fault == "margin" and x > 40):
                actor = "fake_road" if fault == "actor" else "SM_WP_C314_road_block"
                material = "MI_3M_Gutter" if fault == "material" else "MI_3M_Asphalt"
                return probe.wolfe.Hit(actor, yard if fault == "mesh" else road, point, 1, 0, material)
            if fault == "gap" and 510 <= out <= 511:
                return None
            if fault and fault.startswith("bevel") and abs(out - 515) <= 12:
                # Oblique Kenmore crossing vs Liberty/Fauquier steep, taller curbs.
                span, rise = (3.5, 9.6) if fault == "bevel_tall" else (4.8, 4.12)
                if fault == "bevel_wide":
                    span = 6
                t = (515.05 - out) / span + 0.5
                material = "MI_3M_Gutter" if t < 0 else "MI_3M_Curb"
                normal = 0.649 if 0 <= t < 1 else 1
                z = rise * max(0, min(t, 1))
                if 514.3 <= out <= 514.6:
                    if fault == "bevel_gap":
                        return None
                    if fault == "bevel_dip":
                        z -= 1
                    if fault == "bevel_wrong":
                        material = "MI_3M_SiteSlab"
                return probe.wolfe.Hit("SM_WP_C314_terrain_block", yard, (x, out, z), normal, 0, material)
            normal = 0.65 if fault == "slope" and 510 <= out <= 520 else 1
            if fault == "bevel_second" and 480 <= out <= 485:
                normal = 0.65
            return probe.wolfe.Hit("terrain", yard, point, normal, 0, "MI_3M_SiteSlab")

        fault = None
        for edge, start in ((340, 440), (624, 745)):
            result = probe.from_road(trace, entry, approach)
            self.assertFalse(result["issues"], result)
            self.assertEqual(entry.start, 172)
            self.assertEqual([t["mesh"] for t in result["transitions"]], [road, yard, "house"])
            for side in probe.wolfe.LANES:
                self.assertEqual(result["routes"][str(side)]["start"], (side, start, 0))
            walk.plan({"front-street": result}, 150)
        for fault in ("actor", "mesh", "material", "margin", "gap", "slope", "far"):
            edge = 745 if fault == "far" else 624
            result = probe.from_road(trace, entry, approach)
            reason = {"gap": "uncovered street", "slope": "step or slope"}.get(fault, "missing street")
            self.assertIn(reason, result["issues"][0], fault)
            with self.assertRaises(AssertionError):
                walk.plan({"front-street": result}, 150)
        edge = 624
        fault = "offset"
        raised, raised_checks = entrance()
        raised["design"]["doors"][0]["loc"][2] = 0.16
        ((_, raised_entry, _),) = probe.entries("B01", raised, raised_checks, "house")
        with patch.object(stage, "PRODUCTION", True):
            for margin in (-42, 42):
                for delta in (-46, -45, 45, 46):
                    result = probe.from_road(trace, raised_entry, approach)
                    if abs(delta) > probe.wolfe.MAX_RISE:
                        self.assertIn(f"exceeds walker rise at margin {margin}", result["issues"][0])
                    else:
                        self.assertFalse(result["issues"], result)
        for fault in ("downhill", "crossfall", "beyond"):
            with patch.object(stage, "PRODUCTION", False):
                self.assertIn("missing street", probe.from_road(trace, entry, approach)["issues"][0])
            with patch.object(stage, "PRODUCTION", True):
                result = probe.from_road(trace, entry, approach)
            self.assertEqual(entry.floor_depth, 260)
            if fault == "beyond":
                self.assertIn("missing street start at margin 42", result["issues"][0])
            else:
                self.assertFalse(result["issues"], result)
                for side in probe.wolfe.LANES:
                    self.assertEqual(result["routes"][str(side)]["start"][:2], (side, 745))
        for fault in ("bevel", "bevel_tall", "bevel_wide", "bevel_gap", "bevel_dip", "bevel_wrong",
                      "bevel_second", "bevel_block"):
            with patch.object(stage, "PRODUCTION", False):
                self.assertIn("step or slope", probe.from_road(trace, entry, approach)["issues"][0])
            with patch.object(stage, "PRODUCTION", True):
                result = probe.from_road(trace, entry, approach)
            if fault == "bevel":
                self.assertFalse(result["issues"])
                for route in result["routes"].values():
                    pending = route["curb_pending_packaged_walk"]
                    self.assertAlmostEqual(pending["rise_cm"], 4.12)
                    self.assertAlmostEqual(pending["span_cm"], 4.8)
                for speed in (150, 450):
                    walk.plan({"front-street": result}, speed)
            else:
                reason = "blocked" if fault == "bevel_block" else "step or slope"
                self.assertIn(reason, result["issues"][0], fault)

    def test_origin_includes_hidden_unlabelled_actors_and_duplicate_labels(self):
        u = Mock()
        wp = u.WorldPartitionBlueprintLibrary
        origin = SimpleNamespace(x=0, y=0)
        descs, actors = [], {}
        for guid, label in enumerate((A, "None", "None", "HLOD0_1200m_5999m", "HLOD_Proxy/x", A)):
            path = f"level.actor{guid}"
            descs.append(SimpleNamespace(
                label=label, guid=guid, bounds=SimpleNamespace(min=origin, max=origin),
                native_class="StaticMeshActor", actor_path=path, actor_package=f"pkg{guid}",
            ))
            actor = actors[path] = Mock()
            actor.get_package.return_value.get_name.return_value = f"pkg{guid}"
            actor.get_actor_label.return_value = f"hidden{guid}" if label == "None" else label
        descs.append(SimpleNamespace(bounds=None, native_class=u.WorldPartitionHLOD.static_class()))
        wp.get_actor_descs.return_value = descs
        u.find_object.side_effect = lambda outer, path: actors.get(path)

        def resolve():
            return list(probe.probe_actors(u, {A}, [(-1, 1, -1, 1)]))

        self.assertEqual(resolve(), [(a.get_actor_label(), a) for a in actors.values()])
        wp.load_actors.assert_called_once_with(list(range(len(actors))))
        for wrong in (None, actors["level.actor5"]):
            with patch.dict(actors, {"level.actor0": wrong}), self.assertRaises(AssertionError):
                resolve()
        actors["level.actor0"].get_actor_label.return_value = "renamed"
        with self.assertRaises(AssertionError):
            resolve()

    def test_landing_margin_requires_verified_post(self):
        model, checks = entrance()
        model["design"]["landings"][0].update(extent=1.48, depth=1.65)
        ((_, entry, _),) = probe.entries("B01", model, checks, "mesh")
        record = {"courses": {"collars": {"boxes": [[-0.843, -1.577, -0.012, -0.675, -1.409, 0.143]]}}}
        with self.assertRaises(AssertionError):
            probe.post_margins(lambda *_: None, entry, record)
        hit = probe.wolfe.Hit("owner", "mesh", (0, 0, 14.3), 1, 0, None)
        contacts = probe.post_margins(lambda *_: hit, entry, record)
        self.assertAlmostEqual(contacts[0]["clear_cm"], 67.5)
        self.assertAlmostEqual(entry.landing["extent"], 1.35)

    def test_front_yard_start_uses_measured_clearance(self):
        model, checks = entrance()
        ((_, entry, joint),) = probe.entries("B01", model, checks, "mesh")
        self.assertFalse(entry.front)
        self.assertIsNone(joint)
        self.assertAlmostEqual(entry.start, 172)
        self.assertEqual(entry.door["landing"]["tread"], 0.32)

    def test_walk_requires_joint_and_unobstructed_stair(self):
        model, checks = entrance()
        checks["stairs"]["door"]["surface"] = "walk"
        with self.assertRaises(AssertionError):
            list(probe.entries("B01", model, checks, "mesh"))
        checks["paths"] = [{"door": "door", "joint": [[-0.4, -1.6, 0], [0.4, -1.5, 0]]}]
        ((_, entry, _),) = probe.entries("B01", model, checks, "mesh")
        self.assertTrue(entry.front)
        self.assertAlmostEqual(entry.start, 225)

    def test_neighbor_roof_hit_does_not_excuse_new_overlapping_roof(self):
        plans = {A: {"roof_probes": {"id": [1, 2, 3]}, "retained": ["id"]}}
        install = {"batches": {A: {"mesh": "old.old"}}}

        def trace(a, b):
            mesh = "new" if overlap and a[2] > 100 else "old"
            return probe.wolfe.Hit(A, mesh, (1, 2, 3), 1, 10, None)

        for overlap in (False, True):
            result = probe.neighbours(trace, plans, install, {"new"})
            self.assertEqual(result["id"]["match"], not overlap)

    def test_trunk_clearance_uses_cylinder_radius_and_nearest_corner(self):
        bounds = {"new": ((100, 0, 125), (70, 30, 200))}
        trunks = [("trunk", 200, 70, 0, 20), ("other", -200, -200, 0, 50)]
        self.assertEqual(probe.trunk_clearances(bounds, trunks), {"new": 30})
        trunks.append(("near", 100, 35, 0, 20))
        self.assertEqual(probe.trunk_clearances(bounds, trunks), {"new": -15})


def door_probe():
    center = {"start": [0, 0, 0], "door": [334, 0, 123], "landing": [300, 0, 15]}
    return {
        "issues": [],
        "routes": {"0": center},
        "surfaces": {"start": {"mesh": "grade"}},
        "approach": "yard",
        "mesh": "house",
        "yaw": 0,
        "door": "door",
    }


class PackagedWalk(unittest.TestCase):
    def test_every_door_once_no_assumed_subset(self):
        names = [f"B{j:02}" for j in range(1, 35)]
        models = {ref: {"design": {"doors": [{"id": "door"}]}} for ref in names}
        data = {"doors": {ref + "-1": door_probe() for ref in names}}
        with patch.object(stage, "read", return_value=models):
            groups = list(walk.groups(data))
            self.assertEqual([len(g) for g in groups], [8, 8, 8, 8, 2])
            self.assertEqual(sum(len(g) for g in groups), len(data["doors"]))
            for speed in (150, 450):
                for group in groups:
                    trips, commands, _ = walk.plan(group, speed)
                    self.assertLess(len(",".join(commands)), 8000)
                    self.assertEqual(len(trips), sum(c.endswith(":walk") for c in commands))
                    self.assertEqual(commands[-1].split(":")[1], "quit")
            del data["doors"]["B34-1"]
            with self.assertRaises(AssertionError):
                list(walk.groups(data))

    def test_reject_probe_with_wrong_yaw_unresolved_issue_or_missing_path(self):
        for changed in ({"yaw": 45}, {"issues": ["blocked"]}, {"approach": "sidewalk"}):
            with self.assertRaises(AssertionError):
                walk.plan({"B01-1": door_probe() | changed}, 150)

    def test_each_tick_checks_ground_identity_and_walking_mode(self):
        trips, _, _ = walk.plan({"B01-1": door_probe()}, 150)
        p = trips["B01-1"]
        xyz, mode, floor = {}, {}, {}
        for frame in range(p["start"], p["end"] + 1):
            x = 2.5 * max(0, min(frame - p["start"], 120, p["release"] - frame))
            xyz[frame] = (x, 0, 90.15 + x * 0.05)
            mode[frame] = "MOVE_Walking"
            floor[frame] = "grade" if x < 100 else "house"
        hit = dict.fromkeys([p["start"] - 1, p["reverse"] - 1, p["end"]], True)
        trace = xyz, mode, floor, hit
        self.assertFalse(walk.wolfe.score(p, trace)["issues"])
        street = dict(p, ground="asphalt", yard="grade")
        self.assertTrue(walk.score(street, trace)["issues"])
        road = deepcopy(trace)
        for n, (x, _, _) in xyz.items():
            if x < 40:
                road[2][n] = "asphalt"
        self.assertFalse(walk.score(street, road)["issues"])
        bad = deepcopy(trace)
        bad[1][p["start"] + 20] = "MOVE_Falling"
        self.assertIn("lost walkable support", walk.wolfe.score(p, bad)["issues"])
        bad = deepcopy(trace)
        bad[2][p["stop"] + 1] = "grade"
        self.assertIn("wrong landing", walk.wolfe.score(p, bad)["issues"])


if __name__ == "__main__":
    unittest.main()
