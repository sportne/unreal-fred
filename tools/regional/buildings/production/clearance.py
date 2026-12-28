"""Check ground openings in a published production transfer, e.g. R12B/live.

All dimensions are metres in the house frame. Projecting trim, player collision
and the full approach to a door need separate checks.
"""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import revisit, survey
from combinations import engine
from manhattan.sites import batch, np, require
from production import run
from rehearsal import contacts
from wolfe import geometry as wolfe

# Report light contact separately. More than 2 cm above the cut is a review flag.
TOLERANCE = 0.02


def probes(cut):
    """Both jambs and center, from 5 cm outside the wall to the recessed frame."""
    half = cut["width"] / 2
    across = np.linspace(-half, half, 25)
    depths = [-0.05, *np.linspace(0, cut["depth"], 4)]
    grid = np.stack(np.meshgrid(across, depths), axis=-1).reshape(-1, 2)
    return cut["loc"][:2] + grid @ wolfe.axes(cut)[:2, :2]


def measure(design, layers, stairs):
    # Ordinary Light windows lack a level tag. Their cut starts at 0.68 or
    # 0.82 m, well below the next storey's sill. for_street filters upper doors.
    cuts = [("door", d) for d in design["doors"]]
    cuts.extend(("window", w) for w in design["windows"] if w["loc"][2] < 2)
    require(bool(design["doors"]), "No ordinary ground door")
    xy = np.concatenate([probes(cut) for _, cut in cuts])
    heights = survey._heights(layers["ground"], xy).reshape(len(cuts), -1)
    for i, (_, cut) in enumerate(cuts):
        require(np.isfinite(heights[i]).all(), "Missing terrain at " + cut["id"])
    peaks = {"ground": heights.max(axis=1)}
    other = [v for key, v in layers.items() if key != "ground"]
    for name, pieces in (("paving", other), ("stairs_or_deck", stairs)):
        if pieces:
            z = survey._heights(np.concatenate(pieces), xy)
            peaks[name] = z.reshape(len(cuts), -1).max(axis=1)
    for i, (kind, cut) in enumerate(cuts):
        source = max(peaks, key=lambda k: peaks[k][i])
        grade = max(values[i] for k, values in peaks.items() if k != "stairs_or_deck")
        bottom = cut["loc"][2]
        yield dict(id=cut["id"], kind=kind, source=source,
                   grade_m=round(float(bottom - grade), 6),
                   clearance_m=round(float(bottom - peaks[source][i]), 6))


def summary(rows, houses):
    result = dict(houses=houses, tolerance_m=TOLERANCE)
    for kind in ("door", "window"):
        group = [r for r in rows if r["kind"] == kind]
        result[kind] = dict(count=len(group),
                            lowest_grade_clearance=min(group, key=lambda r: r["grade_m"], default=None),
                            lowest_clearance=min(group, key=lambda r: r["clearance_m"], default=None))
    result["contact"] = [r for r in rows if -TOLERANCE <= r["clearance_m"] <= 0]
    result["buried"] = [r for r in rows if r["clearance_m"] < -TOLERANCE]
    return result


def check(folder):
    folder = folder.resolve()
    receipt = run.previous(folder)
    manifest = batch.load(folder / "geometry/manifest.json")
    expected = {s["ref"] for s in receipt["sites"].values() if s["outcome"]["stage"] == "export"}
    require(manifest and set(manifest) == expected, "Expected the published set of houses")
    sites = batch.load(folder / "sites.json")
    records = batch.load(folder / "descriptions.json")
    kit = wolfe.stock()
    rows = []
    for ref, mesh in manifest.items():
        key = mesh["id"]
        model = engine.for_street(sites[key], records[key])
        require(revisit.signature(model)[0] == mesh["model_sha256"], "Changed model " + ref)
        # The steps group also contains handrails above the walking surface.
        stairs = [xyz for part in model["economy"]
                  if any(tag in part["id"] for tag in ("/steps/landing", "/steps/step/",
                                                       "/steps/nosing/", "/course/deck/"))
                  for _, xyz, _ in wolfe.place(part, kit[part["mesh"]])]
        rows.extend(measure(model["design"], contacts.surfaces(model["site"]), stairs))
    return summary(rows, len(manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transfer", type=Path)
    result = check(parser.parse_args().transfer)
    print(json.dumps(result, indent=2, allow_nan=False))
    sys.exit(bool(result["buried"]))
