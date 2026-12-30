"""Export collision for original batches containing retired survey outlines.

Run with desktop Python after blocks_source.py and blocks_pack.py. Keep the
existing collision everywhere except the batches in collision/manifest.json.
Preserve the original local pivot, triangle winding and positions. The hidden
collision uses a single material, as in the street furniture proxies.
Pass --check for offline file, pavilion and unchanged owner checks.
"""

from collections import defaultdict
import sys

from blocks_pack import MAX_FACES, OUT, digest, np, read, write
import blocks_source
from expansion import regional
from expansion.jcfronts import PATIOS
from wolfe.residual import residual

SOURCE = OUT / "source"
TARGET = OUT / "collision"
STONE = "/Game/World/Regional/Source/Materials/M_R02_Stone"
# Some surviving IDs have deliberately open ground floors. Replace their
# old survey solids with the signed geometry at its exact packed location.
OPEN = {
    2317397, 2312781, 2312784, 2311975, 2317005,  # K, AE, AH and AT
    2322049, 2322054, 2322066, 2322208,  # GQ, JQ and JR shelters
    2317233, 2317225, 2317232, 2319277, 2319278,  # P and HI drives
    2310702, 2310846, 2319979,  # campus arcades
    *PATIOS,  # JC ground-level terraces
}


def open_parts(index, groups, packed):
    """Match the render packer's local transform for these building parts."""
    result = defaultdict(dict)
    wanted = {f"Building_{i}" for i in OPEN}
    for group in index["groups"]:
        selected = sorted(wanted.intersection(group["keep"]))
        if not selected:
            continue
        path = group["path"]
        data = groups[path]
        raw = np.memmap(SOURCE / path / "shapes.bin", mode="r", dtype="<f4").reshape(-1, 3, 8)
        for key in selected:
            row = data["placements"][key]
            owner = "VGIN:" + key.removeprefix("Building_")
            batch = regional.catalog()[0][owner]["batch"]
            live = group["keep"][key]
            if (live != regional.installed(batch)[0] or owner not in regional._targets[batch]
                    or row["role"] != "exterior" or row["scale"] != [1]*3
                    or row["rotation"] != [0]*3):
                raise ValueError("Unexpected open structure transform " + key)
            parts = [raw[start//96:start//96+n] for _, start, n in data["bodies"][row["mesh"]]]
            body = np.concatenate(parts)
            body[:, :, :3] += np.subtract(row["xyz_cm"], packed["pivots"][live])
            result[batch][owner] = body
            wanted.remove(key)
    if wanted:
        raise ValueError("Missing open sites", wanted)
    return result


def retirements(index, groups):
    """Map each Regional02 cut to a live exterior or an intentionally empty site."""
    cuts, exteriors = {}, {}
    for group in index["groups"]:
        key = group["path"]
        if key.isdigit():
            for batch, owners in read(SOURCE / key / "owners.json").items():
                for owner in owners:
                    if owner in cuts:
                        raise ValueError("Duplicate source cut " + owner)
                    cuts[owner] = batch
        for placement, live in group["keep"].items():
            row = groups[key]["placements"][placement]
            if row["role"] == "exterior" and live:
                owner = "VGIN:" + placement.removeprefix("Building_")
                if owner in exteriors:
                    raise ValueError("Duplicate exterior " + owner)
                exteriors[owner] = live
    regional.configure(cuts)
    changes = defaultdict(set)
    for owner, batch in cuts.items():
        live, previous = regional.installed(batch)
        if (owner in previous or live not in index["hide"]
                or regional.catalog()[0][owner]["batch"] != batch):
            raise ValueError("Inconsistent source ownership " + owner)
        if owner not in exteriors:
            changes[batch].add(owner)
        elif live != exteriors[owner]:
            raise ValueError("Replacement has wrong parent " + owner)
    return changes


def surviving_faces(batch, retired, opened):
    """Use the same adopted owner and span checks as the approved render transfer."""
    live, previous = regional.installed(batch)
    source, _, raw = regional.packed(batch)
    removed = retired | opened.keys()
    spans = regional.spans(removed)
    before, after = residual(raw, regional.catalog()[0], source, previous, spans)
    prior, homes = regional.baseline()
    number = batch[-4:]
    # installed() checks the Elm and R12 survivor hashes and R3a input to R12.
    if number in prior and number not in homes:
        if digest(before) != prior[number]["near_check"]["sha"]:
            raise ValueError("Changed R3a collision source " + batch)
    n = len(after) // 64
    if not 0 < n <= MAX_FACES or len(before) != 64 * (n + sum(spans.values())):
        raise ValueError("Unexpected collision triangle count " + batch)

    # Independently check that each vertex belongs to a surviving span, in order.
    mask = np.ones(source["count"], dtype=bool)
    for owner in previous | removed:
        for start, end in regional.catalog()[0][owner]["near"]:
            mask[start:end] = False
    original = np.frombuffer(raw, "<f4", 9 * len(mask)).reshape(-1, 3, 3)
    body = np.zeros((n, 3, 8), dtype="<f4")
    body[:, :, :3] = np.frombuffer(after, "<f4", 9 * n).reshape(n, 3, 3)
    body[:, :, 3:5] = np.frombuffer(after, "<f4", 6 * n, 36 * n).reshape(n, 3, 2)
    if not np.isfinite(body).all() or not np.array_equal(body[:, :, :3], original[mask]):
        raise ValueError("Incorrect survivor geometry " + batch)
    audit = dict(batch=batch, prior=len(previous), removed=regional.spans(retired),
                 before=len(before) // 64, before_sha=digest(before),
                 kept=n, kept_sha=digest(after), replaced=regional.spans(opened),
                 inserted={key: len(part) for key, part in opened.items()})
    if opened:
        body = np.concatenate([body, *opened.values()])
    if len(body) > MAX_FACES or not np.isfinite(body).all():
        raise ValueError("Invalid combined geometry " + batch)
    audit["after"] = len(body)
    return live, source["pivot"], body, audit


def main():
    index = read(SOURCE / "index.json")
    groups = {k: read(SOURCE / k / "inputs.json") for k in (*blocks_source.jobs(), "retained")}
    blocks_source.verify(groups, index)
    packed = read(OUT / "inputs.json")
    probe = read(OUT / "probe/results.json")
    if (packed["source_sha"] != digest((SOURCE / "index.json").read_bytes())
            or STONE not in packed["stock"]):
        raise ValueError("Collision and render inputs differ")
    cuts = retirements(index, groups)
    opened = open_parts(index, groups, packed)
    TARGET.mkdir(exist_ok=True)
    manifest, details = {}, {}
    for batch in sorted(cuts.keys() | opened.keys()):
        live, pivot, body, audit = surviving_faces(batch, cuts[batch], opened[batch])
        (actor,) = probe[live]
        if (live in manifest or actor[2] != "BlockAll" or actor[1] != pivot
                or packed["pivots"][live] != pivot or packed["labels"][live] != actor[0]):
            raise ValueError("Unexpected collision parent " + live)
        path = TARGET / (live + ".bin")
        path.write_bytes(body.tobytes())
        if digest(path.read_bytes()) != digest(body):
            raise ValueError("Incomplete collision export " + live)
        manifest[live] = dict(slots=[[STONE, len(body)]], sha=digest(body),
                              triangles=len(body), hidden=True)
        details[live] = audit
    write(TARGET / "audit.json", details)
    write(TARGET / "manifest.json", manifest)
    print(len(manifest), "collision batches,", sum(map(len, cuts.values())), "retired outlines,",
          len(OPEN), "open structure owners,",
          sum(d["after"] for d in details.values()), "final triangles")


def check():
    """Check the exported files and a cross-section through the JQ picnic shelter."""
    import shapely as sh

    manifest = read(TARGET / "manifest.json")
    for key, spec in manifest.items():
        raw = (TARGET / (key + ".bin")).read_bytes()
        if digest(raw) != spec["sha"] or len(raw) != 96 * spec["triangles"]:
            raise ValueError("Changed collision file " + key)
    key = "SM_Regional02_0150"
    detail = read(TARGET / "audit.json")[key]
    source, _, raw = regional.packed(key)
    if detail["prior"] or detail["inserted"] != {"VGIN:2322066": 310}:
        raise ValueError("Recheck JQ ownership")
    data = np.fromfile(TARGET / (key + ".bin"), dtype="<f4").reshape(-1, 3, 8)
    old = np.frombuffer(raw, "<f4", 9 * source["count"]).reshape(-1, 3, 3)
    new = data[:, :, :3]
    sites = regional.catalog()[0]
    mask = np.ones(len(old), dtype=bool)
    for owner in detail["removed"].keys() | detail["replaced"].keys():
        for a, b in sites[owner]["near"]:
            mask[a:b] = False
    # Long spans either side of a cut test both vertex values and remapping.
    control = np.concatenate([np.arange(a, b) for a, b in sites["VGIN:2321993"]["near"]])
    mapped = mask.cumsum()[control] - 1
    if not mask[control].all() or old[control].tobytes() != new[mapped].tobytes():
        raise ValueError("Neighbor 2321993 changed")

    # Extend the centreline 6% past each short end of the signed roof.
    # Compare both entire batches in the same height band above the lowest
    # footing. This isolates vertical barriers, not grade or character motion.
    roof = new[detail["kept"]:]
    xy = sh.MultiPoint(roof[:, :, :2].reshape(-1, 2))
    corners = np.asarray(sh.oriented_envelope(xy).exterior.coords)
    center = corners[:4].mean(axis=0)
    offset = max(np.diff(corners, axis=0), key=np.linalg.norm) * .56
    line = sh.LineString([center - offset, center + offset])
    z = roof[:, :, 2].min()

    def clearance(xyz):
        band = (xyz[:, :, 2].min(axis=1) < z + 215) & (xyz[:, :, 2].max(axis=1) > z + 40)
        projected = sh.convex_hull(sh.polygons(xyz[band, :, :2]))
        return sh.distance(line, projected).min()

    before, after = clearance(old), clearance(new)
    if before > 0.01 or after < 45:
        raise ValueError("Unexpected shelter clearance", before, after)
    print(f"{len(manifest)} files verified. JQ {line.length/100:.2f} m centreline clearance "
          f"{before/100:.2f} -> {after/100:.2f} m. 2321993 unchanged ({len(control)} faces).")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
    elif len(sys.argv) == 1:
        main()
    else:
        raise SystemExit("Usage: blocks_collision.py [--check]")
