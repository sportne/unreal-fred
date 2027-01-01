"""Rebuild the landmark batches and prove the original CityBlocks owner cuts."""

import importlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R17Landmarks"
sys.path[:0] = [str(HERE.parents[1] / "baseline"), str(HERE.parents[1] / "blocks"), str(HERE.parent)]
from blocks_pack import digest, np, read, write

CITY = "SM_Regional02_0199"
CHURCH = "SM_Keep_C2_building_block_0"
MANOR = "SM_Regional02_0202"
SITES = {
    "CityHall": (CITY, 2317207),
    "Courthouse": (CITY, 2317173),
    "Church": (CHURCH, 2317139),
}
# Original group.build() at 0b950505, after blocks_pack.sections rebasing.
# One half-open LOD0 source range per slot. Pin both the whole donor and
# each owner's sorted material paths + triangle bytes to detect shifted cuts.
CUTS = {
    CITY: (
        "SM_Neighbors_0199_Building00_0662ca8a4638",
        "0662ca8a46381730ccfe75c9b4af3feba4272126cc2a9c534bbe330ea13596f2",
        {
            2317207: (
                "abbab8c15c3ee49b5e70b10ebadeaa2f132ae6b541db488666c0a7a18f2ec088",
                [
                    (414, 1726),
                    (6688, 6736),
                    (8832, 8976),
                    (26766, 35768),
                    (88578, 89026),
                    (89958, 90166),
                    (93924, 94022),
                    (95988, 95998),
                    (97472, 97712),
                    (100436, 101512),
                ],
            ),
            2317173: (
                "bb08a6f962622201c5ffa46310e9f619828bd29d6c2748218bc5376a9ec81d15",
                [
                    (24, 272),
                    (1726, 4006),
                    (6784, 6832),
                    (9120, 9264),
                    (42406, 66598),
                    (90314, 90706),
                    (92524, 93052),
                    (94062, 94102),
                    (96622, 96654),
                    (98072, 98472),
                    (102252, 104230),
                ],
            ),
        },
    ),
    CHURCH: (
        "SM_Keep_C2_building_block_0_Building00_38a7165a82ca",
        "38a7165a82ca95f6b7827ec4a57464e20884a92bdd14f33eb1ee9f9facca8018",
        {
            2317139: (
                "8e5f6d5086bba5308b55774e7f4b871f356eeb150b6805ad3f87c668c4f253c1",
                [
                    (20, 62),
                    (150, 2058),
                    (3124, 3184),
                    (5080, 5192),
                    (9104, 9284),
                    (10028, 10244),
                    (23376, 37229),
                    (76945, 77393),
                    (77883, 78270),
                    (79808, 79888),
                    (82528, 82578),
                    (82802, 82854),
                    (83561, 83657),
                    (84613, 85273),
                    (89267, 90451),
                    (94959, 94975),
                    (96675, 97121),
                ],
            )
        },
    ),
}


def retained(label, probe):
    name, signature, cuts = CUTS[label]
    row = probe[name]["row"]
    assert probe[name]["label"] == label
    assert signature == digest(json.dumps(["CityBlocks", row], sort_keys=True).encode())
    raw = (OUT / (name + ".bin")).read_bytes()
    assert digest(raw) == row["sha"] and len(raw) == row["triangles"] * 96
    full = np.frombuffer(raw, dtype="<f4").reshape(-1, 3, 8)
    result, start = {}, 0
    removed = defaultdict(dict)
    for mat, n in row["slots"]:
        keep = np.ones(n, dtype=bool)
        for owner, (_, spans) in cuts.items():
            for a, b in spans:
                if start <= a < start + n:
                    assert a < b <= start + n and mat not in removed[owner]
                    assert keep[a - start : b - start].all()
                    keep[a - start : b - start] = False
                    removed[owner][mat] = full[a:b]
        if keep.any():
            result[mat] = full[start : start + n][keep]
        start += n
    assert start == len(full) and removed.keys() == cuts.keys()
    for owner, parts in removed.items():
        pin, spans = cuts[owner]
        assert len(parts) == len(spans)
        assert digest(b"".join(m.encode() + parts[m].tobytes() for m in sorted(parts))) == pin, owner
        print(name, owner, sum(map(len, parts.values())), "matched source triangles")
    return result


def buffers(mesh, pivot):
    for mat, faces in mesh.items():
        buf = np.concatenate(tuple(map(np.asarray, zip(*faces))), axis=2).astype("<f4")
        buf[:, :, :3] += np.subtract([0, 0, -1000], pivot)
        yield mat, buf


def check_grade():
    """Compare the two installed terrain meshes to the sampling surface."""
    from expansion import hvpublic

    def keys(triangles):
        return Counter(tuple(sorted(map(tuple, t))) for t in np.round(triangles, 4))

    grade = read(OUT / "grade.json")
    source = dict(hvpublic.patch([341.24, 539.1], 150))["ground"]
    terrain = [
        t
        for name, rows in grade.items()
        if name.startswith(("SM_Curb_C2", "SM_WP_C321_terrain_block"))
        for t in rows
    ]
    assert len(terrain) == sum(map(len, grade.values())) == 803, "Check changed roads or terrain"
    assert not keys(terrain) - keys(source), "Installed terrain differs from HV within the manor survey"


def build(with_grounds):
    import compare  # Load the same block module paths as the expansion preview.
    import skyline
    from expansion import civic, hvchatham, ofronts, qfronts

    assert compare.preview.ROLL == ROOT / "Saved/regional-rollout"
    check_grade()
    actors = read(OUT / "actors.json")
    plan = {"meshes": {}, "actors": actors, "stock": {}}
    pivots = {label: row["pivot"] for label, row in actors.items()}
    pivots[MANOR] = [34000, -54000, 2000]
    solids = defaultdict(list)
    probe = read(OUT / "probe.json")

    def add(key, label, parts, *, hidden=False, donor=None):
        slots, raw = [], bytearray()
        for mat, data in sorted(parts.items()):
            assert mat.startswith("/Game/") and ".." not in mat
            file = ROOT / "Content" / (mat[6:] + ".uasset")
            assert file.resolve() == file
            plan["stock"][mat] = digest(file.read_bytes())
            assert data.shape == (len(data), 3, 8) and data.dtype == "<f4" and np.isfinite(data).all()
            xyz = data[:, :, :3]
            assert not (xyz == np.roll(xyz, 1, axis=1)).all(2).any(), (key, mat, "collapsed edge")
            if label == MANOR:
                assert np.abs(xyz[:, :, :2]).max() < 9000, (key, "extend the grade survey")
            slots.append([mat, len(data)])
            raw.extend(data.tobytes())
        count = sum(n for _, n in slots)
        assert count and all(n > 0 for _, n in slots)
        plan["meshes"][key] = {
            "slots": slots,
            "triangles": count,
            "sha": digest(raw),
            "hidden": hidden,
            "label": label,
            "pivot": pivots[label],
            "donor": donor,
            "levels": not hidden and key != "Grounds",
        }
        (OUT / (key + ".bin")).write_bytes(raw)
        print(key, count, len(slots), digest(raw)[:12])

    def geometry(key, label, visual, collision):
        pivot = pivots[label]
        add(key, label, dict(buffers(visual, pivot)))
        solids[label].extend(data for _, data in buffers(collision, pivot))

    for label, (name, _, _) in CUTS.items():
        add("Retained_" + label.removeprefix("SM_"), label, retained(label, probe), donor=name)
    for key, (label, owner) in SITES.items():
        group = (ofronts if label == CITY else qfronts).group
        identity = f"VGIN:{owner}"
        geometry(key, label, group.build(identity)[0], civic.collision(identity))
    geometry("Chatham", MANOR, hvchatham.manor()[0], hvchatham.collision())
    if with_grounds:
        geometry("Grounds", MANOR, *importlib.import_module("chatham.grounds").build())
    for label, pieces in solids.items():
        add(
            "Solid_" + label.removeprefix("SM_"),
            label,
            {"/Game/World/Regional/Source/Materials/M_R02_Stone": np.concatenate(pieces)},
            hidden=True,
        )
    plan["distant"] = skyline.prepare(OUT)
    write(OUT / "inputs.json", plan)


if __name__ == "__main__":
    if not __debug__ or OUT.resolve() != OUT:
        raise ValueError("Use assertions and a local scratch directory")
    if sys.argv[1:] == ["--check-cuts"]:
        for label in CUTS:
            print(label, sum(map(len, retained(label, read(OUT / "probe.json")).values())), "retained")
    elif sys.argv[1:] in ([], ["--architecture"]):
        build(not sys.argv[1:])
    else:
        raise ValueError("Expected no arguments, --architecture or --check-cuts")
