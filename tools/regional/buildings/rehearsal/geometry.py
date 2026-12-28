"""Export M9 Light houses and join their entrances to the actual R2/R3 surfaces.

Run with desktop Python after describe.py. The default review decisions are
in holds.json. Rebuild residual.py after changing the decision set.
"""

import argparse
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from automatic import generator, revisit
from manhattan.sites import batch, np, require, sh
from rehearsal import contacts
from rehearsal.residual import GEO, INPUTS, digest, evidence, inputs, ownership, write
from shapely.affinity import affine_transform
from wolfe import geometry as wolfe


def footprint(model, walks):
    """Bring walls, decks, approach slabs and stair runs into one shared frame."""
    shape = [sh.box(*v["box"]) for v in model["design"]["volumes"]]
    for a, b, _, r, t, _ in model["record"]["courses"].get("deck", {}).get("boxes", []):
        shape.append(sh.box(a, b, r, t))
    for pad in model["design"]["landings"]:
        across = wolfe.axes(pad)[0, :2] * pad["extent"] / 2
        point = np.array(pad["loc"][:2])
        shape.append(sh.Polygon([point - across, point + across,
                                 pad["toe"] + across, pad["toe"] - across]))
    for _, vertices, _ in walks[::2]:
        shape += list(sh.polygons(vertices[:, :, :2]))
    frame = model["site"]["frame"]
    a, b = frame["right"]
    return affine_transform(sh.union_all(shape), [a, -b, b, a, *frame["origin"][:2]])


def intersections(shapes):
    """Hold both proposals when independent estimates cross in the assembled block."""
    conflicts = {}
    for (left, a), (right, b) in combinations(shapes.items(), 2):
        if a.intersects(b):
            area = a.intersection(b).area
            if area > 0.005:
                reason = f"Overlapping walls or approaches {left}/{right}, {area:.4f} m2"
                for ref in (left, right):
                    conflicts.setdefault(ref, []).append(reason)
    return conflicts


def bake(site, record, owners, kit, *, assemble=generator.assemble):
    model = assemble(site, record)
    walks, report = contacts.check(model, kit, contacts.surfaces(site))
    raw, row = wolfe.bake(model, "economy", kit, walks)
    row.update(batch=owners[row["id"]], owners=list(owners), model_sha256=revisit.signature(model)[0])
    entry = {
        "site": {k: site[k] for k in ("id", "ref", "address", "frame", "walk", "curb_y",
                                      "walk_material", "front_span", "envelope", "street")},
        "design": {k: model["design"][k] for k in ("landings", "doors")},
    }
    return (raw, row, entry, report), footprint(model, walks)


def exports(rows, sites, records, holds, *, assemble=generator.assemble, owners_for=ownership):
    require(isinstance(holds, dict) and holds.keys() <= {r["ref"] for r in rows}
            and all(isinstance(reason, str) and reason.strip() for reason in holds.values()),
            "Provide a reason for every requested hold, using locked refs")
    kit, sources = wolfe.stock(), evidence()
    results, shapes, outcomes = {}, {}, {}
    for row in rows:
        ref, key = row["ref"], row["id"]
        site, record = sites[key], records[key]
        outcome = outcomes[ref] = {"id": key, "address": row["address"]}
        reason = site.get("hold") or record.get("hold")
        if reason:
            outcome.update(hold=reason, stage="survey" if site.get("hold") else "description")
        elif ref in holds:
            outcome.update(hold=holds[ref], stage="review")
        else:
            require(all(record["evidence"][k] == row[k] for k in ("id", "ref", "address")),
                    "Wrong description " + ref)
            owners = owners_for(site, record, sites, sources)
            require(set(owners) - {key} <= set(row["auxiliary_ids"]), "Out-of-family strip " + ref)
            try:
                results[ref], shapes[ref] = bake(site, record, owners, kit, assemble=assemble)
            except (ValueError, sh.errors.GEOSException) as exc:
                outcome.update(hold=str(exc), stage="geometry")
    for ref, reasons in intersections(shapes).items():
        outcomes[ref].update(hold=" | ".join(reasons), stage="assembly")
        del results[ref]
    for ref, (_, row, entry, report) in results.items():
        outcomes[ref].update(stage="export", owners=row["owners"], triangles=row["triangles"],
                             doors=len(entry["design"]["doors"]), paths=len(report["paths"]))
    return results, outcomes


def export(holds):
    pins = {p.name: digest(p) for p in INPUTS}
    results, outcomes = exports(*inputs(), holds)
    prior = batch.load(INPUTS[3])
    for _, row, _, _ in results.values():
        require(prior[row["id"]]["model_sha256"] == row["model_sha256"],
                "Export differs from the frozen Light assembly " + row["id"])
    require(pins == {p.name: digest(p) for p in INPUTS}, "Descriptions changed during export")
    store_exports(pins, results, outcomes, GEO)


def store_exports(pins, results, outcomes, folder):
    manifest, entries, reports = {}, {}, {}
    for ref, (raw, row, entry, report) in results.items():
        manifest[ref], entries[ref], reports[ref] = row, entry, report
        write(folder / (ref + ".bin"), raw)
    files = {}
    for name, data in (("entries.json", entries), ("contacts.json", reports),
                       ("manifest.json", manifest)):
        write(folder / name, data)
        files[name] = digest(folder / name)
    write(folder / "audit.json", dict(inputs=pins, files=files, outcomes=outcomes))
    for ref, row in outcomes.items():
        if "hold" in row:
            print(ref, row["stage"], row["address"], row["hold"])
    print(len(manifest), "of", len(outcomes), "houses transferred,",
          sum(m["triangles"] for m in manifest.values()), "triangles,",
          sum(len(c["stairs"]) for c in reports.values()), "doors,",
          sum(len(c["paths"]) for c in reports.values()), "walks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holds", type=Path, default=HERE / "holds.json")
    args = parser.parse_args()
    export(batch.load(args.holds))
