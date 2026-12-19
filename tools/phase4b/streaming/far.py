"""Recreate the accepted far geometry from the frozen survey fit and export."""

import hashlib
import json
import sys

from regional import HERE, ROOT, sha, write
from regional import OUT as out
from source.scope import checked_transfer, guard

out.mkdir(exist_ok=True, parents=True)
src = out.parents[1] / "phase4b/procedural"
ex = src / "ue02/export"
sys.path.insert(0, str(out.parents[1] / "research/lidar/packages"))
import itertools

import numpy as np
from PIL import Image

p = src / "regional02/plan.json"
s = p.parent / "preview/stats.json"
m = ex / "manifest.json"
# Refuse changed survey or batching inputs to this one-time build.
expected = [
    "455e16c1b65b5860969f81782208fc94726e6538c63c63059b0523fc4661ef69",
    "1d89d6136934eee3518066409e64a2f0d1d054cebbec685b9b1d5f41db53a743",
    "bd32ec16d4ae627165f767649ade7fd58dc4a2f75271e5e035f8bbd484ee7ef7",
]
assert [sha(f) for f in (p, s, m)] == expected
cases = {c["id"]: c for c in json.loads(p.read_bytes())["buildings"]}
stats = json.loads(s.read_bytes())["buildings"]
manifest = json.loads(m.read_bytes())
palette = {}
textures = {}
for k, r in manifest["materials"].items():
    if r["texture"]:
        textures[r["texture"]] = sha(ex / r["texture"])
        assert textures[r["texture"]] == sha(
            ROOT / "Art/World/Regional/Textures" / r["texture"]
        )
        im = np.asarray(Image.open(ex / r["texture"]).convert("RGB"))
        palette[k] = (im.mean(axis=(0, 1)) / 255).tolist()
    else:
        palette[k] = r["color"][:3]
result = {
    "source": {str(path.relative_to(src)): sha(path) for path in [p, s, m]},
    "textures": textures,
    "palette": palette,
    "rows": [],
}
# The hand-edited transfer changes finishes and openings only. Use the approved
# roof and wall envelope, and reject moved pivots or reassigned buildings.
edit = ROOT / sys.argv[1]
active = sha(ROOT / "Art/World/Regional/SophiaNorth.blend")
changes, payload, receipt = checked_transfer(edit, active)
index = json.loads((HERE / "source/batches.json").read_bytes())
installed = json.loads((out.parent / "source/adopted.json").read_bytes())
guard(index, installed, changes, active)
assert index["revision"]["digest"] == receipt["binary_sha256"]
(replacement,) = changes["batches"]
overrides = changes["overrides"]
assert set(overrides) == {"VGIN:2317466"}
assert replacement["name"] == "SM_Regional02_0201"
assert set(overrides).issubset(replacement["ids"])
result.update(
    override=overrides,
    patch_sha=receipt["manifest_sha256"],
    batch_sha=receipt["binary_sha256"],
)
seen = set()
for b in manifest["batches"]:
    key = b["name"]
    data = (ex / b["file"]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == (
        index["revision"]["original"]
        if key == replacement["name"]
        else index["rows"][key]["digest"]
    )
    if key == replacement["name"]:
        assert all(b[field] == replacement[field] for field in ("pivot", "ids"))
        b = replacement
        data = payload
    pivot = np.asarray(b["pivot"])
    mesh = []
    colors = []
    for k in b["ids"]:
        assert k not in seen
        seen.add(k)
        c = cases[k]
        finish = overrides.get(k, c)
        wall = finish["finish"]
        roof = finish["roof_finish"]

        def tri(a, b, d, mat, mesh=mesh, colors=colors):
            mesh.append((a, b, d))
            colors.append(palette[mat])

        if stats[k]["tier"] == "minimum":
            for a, b1, d in c["seed_triangles"]:
                nz = (b1[0] - a[0]) * (d[1] - a[1]) - (b1[1] - a[1]) * (d[0] - a[0])
                tri(a, b1, d, roof if abs(nz) > 1e-6 else wall)
        else:
            for e in c["eaves"]:
                for a, b1 in itertools.pairwise(e):
                    lo1 = [*a[:2], c["ground"] - 0.1]
                    lo2 = [*b1[:2], c["ground"] - 0.1]
                    tri(lo1, lo2, b1, wall)
                    tri(lo1, b1, a, wall)
            for a, b1, d in c["roof"]:
                nz = (b1[0] - a[0]) * (d[1] - a[1]) - (b1[1] - a[1]) * (d[0] - a[0])
                if nz < 0:
                    b1, d = d, b1
                tri(a, b1, d, roof)
    xyz = (np.array(mesh) * [100, -100, 100] - [0, 0, 1000] - pivot).astype("<f")
    assert np.isfinite(xyz).all()
    original = np.frombuffer(data, dtype="<f", count=9 * b["count"]).reshape((-1, 3))
    drift = np.abs(
        np.stack(
            [
                original.min(0) - xyz.reshape(-1, 3).min(0),
                original.max(0) - xyz.reshape(-1, 3).max(0),
            ]
        )
    )
    f = out / (key + ".far")
    f.write_bytes(xyz.tobytes() + np.asarray(colors, dtype="<f").tobytes())
    result["rows"].append(
        {
            "name": key,
            "tri": len(mesh),
            "geometry_sha": hashlib.sha256(xyz.tobytes()).hexdigest(),
            "source": b["count"],
            "n": len(b["ids"]),
            "pivot": b["pivot"],
            "drift_cm": drift.max(0).tolist(),
            "sha": sha(f),
        }
    )
assert seen == set(stats)
assert len(seen) == 23066 and len(result["rows"]) == 323
assert sum(row["tri"] for row in result["rows"]) == 376828
assert max(max(row["drift_cm"]) for row in result["rows"]) < 14
write("offline", result)
print(
    len(seen),
    len(result["rows"]),
    sum(r["tri"] for r in result["rows"]),
    np.max([r["drift_cm"] for r in result["rows"]], axis=0),
)
