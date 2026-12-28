"""Synthetic selection checks and a local replay against the R11D source lock."""

import itertools
import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import block_inventory as lock
from block_inventory import inv, sh


def square(offset, addressed=15):
    ring = [(offset, 0), (offset + 10, 0), (offset + 10, 10), (offset, 10), (offset, 0)]
    roads = {
        f"{offset}-{i}": {"name": f"Street {i}", "xy": [a, b]}
        for i, (a, b) in enumerate(itertools.pairwise(ring))
    }
    units = []
    for i in range(30):
        x, y = offset + i % 6 + 1, i // 6 + 1
        k = f"VGIN:{offset * 100 + i:07d}"
        units.append(
            {
                "id": "B:" + k,
                "source_feature": k,
                "kind": "building",
                "zone": "play",
                "source": "vgin_city",
                "centroid": [x, y],
                "lonlat": [0, 0],
                "area_m2": 70,
                "addresses": ["123 Main"] if i < addressed else [],
                "footprint_local": list(
                    sh.box(x - 0.3, y - 0.3, x + 0.3, y + 0.3).exterior.coords
                ),
            }
        )
    return roads, units


class Selection(unittest.TestCase):
    def test_nearest_qualifying_block_before_eligibility(self):
        near, a = square(0, addressed=14)
        far, b = square(20)
        roads = {**far, **near}
        boundary, selected, rank = lock.select_block(roads, a + b)
        self.assertEqual(rank, 2)
        self.assertSetEqual(set(selected), {u["source_feature"] for u in b})
        a[14]["addresses"] = ["New clue"]
        self.assertEqual(lock.select_block(roads, a + b)[2], 1)
        a[17]["zone"] = "far"
        self.assertEqual(lock.select_block(roads, a + b)[0], boundary)

    def test_preserve_parts_and_no_mass_but_never_double_count_storefronts(self):
        roads, units = square(0)
        units.extend(
            [
                dict(units[0], kind="storefront", id="S:0"),
                dict(
                    units[1],
                    kind="part",
                    source_feature="VGIN:8888888",
                    id="B:VGIN:8888888",
                    parent=units[1]["id"],
                ),
                dict(
                    units[2],
                    kind="source_no_mass",
                    source_feature="VGIN:9999999",
                    id="B:VGIN:9999999",
                ),
            ]
        )
        _, selected, _ = lock.select_block(roads, units)
        self.assertEqual(len(selected), 32)
        self.assertEqual(selected["VGIN:8888888"]["kind"], "part")
        self.assertEqual(selected["VGIN:9999999"]["kind"], "source_no_mass")
        with self.assertRaisesRegex(ValueError, "Unaccounted"):
            lock.audit_block(sh.box(0, 0, 10, 10), units, selected)
        with self.assertRaisesRegex(ValueError, "Repeated VGIN"):
            lock.select_block(roads, units + [units[0]])

    def test_crossing_source_without_interior_center_stops_lock(self):
        roads, units = square(0)
        crossing = dict(
            units[0],
            source_feature="VGIN:9000000",
            id="B:VGIN:9000000",
            centroid=[-1, 3],
            footprint_local=list(sh.box(-3, 2, 1, 4).exterior.coords),
        )
        units.append(crossing)
        _, selected, _ = lock.select_block(roads, units)
        with self.assertRaisesRegex(ValueError, "street crossing"):
            lock.audit_block(sh.box(0, 0, 10, 10), units, selected)

    def test_eligibility_is_independent_of_old_fit_reason_or_prior_trial(self):
        u = square(0)[1][0]
        old = {
            "status": "fallback",
            "reason": "neighbor or shared wall",
            "candidate": True,
            "zone": "playable",
        }
        plan = {"context": {"tile": "T_C2"}}
        row = lock.describe(
            u, old, plan, {"id": u["id"]}, {}, {u["source_feature"]: "test"}
        )
        self.assertTrue(row["eligible"])
        self.assertIsNone(row["hold_reason"])
        self.assertEqual(row["r3a"]["reason"], old["reason"])
        for r, reason in (
            (old, "missing R11 ticket"),
            ({}, "unknown inventory ID"),
            (dict(old, status="selected"), "protected"),
            (dict(old, candidate=False), "outside candidate inventory"),
        ):
            held = lock.describe(u, r, plan, None, {}, {})
            self.assertFalse(held["eligible"])
            self.assertIn(reason, held["hold_reason"])

    def test_replay_does_not_replace_or_mix_changed_files(self):
        lock.OUT.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=lock.OUT) as tmp:
            out = Path(tmp)
            lock.write({"ids": ["first"]}, out)
            saved = (out / "ids.json").stat().st_mtime_ns
            lock.write({"ids": ["first"]}, out)
            self.assertEqual((out / "ids.json").stat().st_mtime_ns, saved)
            with self.assertRaisesRegex(ValueError, "Refusing"):
                lock.write({"new": [], "ids": ["changed"]}, out)
            self.assertFalse((out / "new.json").exists())
            self.assertEqual(json.loads((out / "ids.json").read_bytes()), ["first"])


@unittest.skipUnless(
    (lock.ROOT / lock.SOURCES).exists(), "local geographic inputs required"
)
class LocalReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = lock.build()

    def test_sources_and_owners(self):
        d = self.data
        self.assertEqual(sha256(lock.encode(d["ids"])).hexdigest(), lock.IDS_SHA)
        self.assertEqual(d["summary"]["kinds"], {"building": 32, "part": 15})
        self.assertEqual(d["summary"]["block_rank"], 45)
        self.assertEqual(d["summary"]["prior_r9"], 8)
        self.assertFalse(any(r["prior_r11"] for r in d["records"].values()))
        absent = {k for k, r in d["records"].items() if not r["r3a"]["status"]}
        self.assertEqual(
            absent,
            {"VGIN:" + str(n) for n in (2321437, 2321510, 2321511, 2321527, 2321528)},
        )
        self.assertTrue(all(d["records"][k]["kind"] == "part" for k in absent))
        registry = json.loads(
            (lock.ROOT / "Art/World/WilliamRing/registry/C2.json").read_bytes()
        )
        self.assertEqual(set(d["ids"]) - registry["ids"].keys(), absent)
        self.assertEqual(sum(d["summary"]["holds"].values()), 36)

    def test_blind_and_private_queues_stay_separate(self):
        d = self.data
        self.assertEqual(len(d["eligible_ids"]), 11)
        self.assertEqual(len(d["supplementary_tickets"]), 10)
        self.assertEqual(set(d["eligible_ids"]), d["eligible_tickets"].keys())
        self.assertEqual(d["addresses"].keys(), d["tickets"].keys())
        self.assertEqual(sum(map(len, d["addresses"].values())), 24)
        self.assertFalse(
            d["supplementary_tickets"].keys() & d["eligible_tickets"].keys()
        )
        for k, ticket in d["tickets"].items():
            self.assertFalse(
                {"address_hints", "front", "hold_reason", "eligible", "prior_r9"}
                & ticket.keys()
            )
            self.assertEqual(k, ticket["id"])
            pin = inv.WGS.transform(
                *reversed(ticket["pin_latlon"]), direction="INVERSE"
            )
            self.assertTrue(
                sh.Polygon(d["records"][k]["footprint_en_m"]).contains(sh.Point(pin))
            )
            self.assertEqual(d["records"][k]["eligible"], k in d["eligible_ids"])


if __name__ == "__main__":
    unittest.main()
