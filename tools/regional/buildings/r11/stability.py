"""Repeat the offline fit on four fifths of the returns and score the omitted fifth."""

import json

from experiment import OUT, local_site, np, residuals, sh, shape, write

# isort: split
# The preceding import locates the project-local R9 dependencies.
from assembly import assemble
from massing import infer


def split_returns(xyz, key, spatial=False):
    if not spatial:
        return np.random.default_rng(int(key.split(":")[1])).permutation(len(xyz)) % 5
    # Withhold a contiguous fifth of the scan along its widest projected
    # map axis. Keep vertically stacked returns at a location together.
    axis = np.ptp(xyz[:, :2], axis=0).argmax()
    coord = xyz[:, axis]
    return np.searchsorted(np.quantile(coord, [0.2, 0.4, 0.6, 0.8]), coord, side="right")


def crosscheck(data, reports, *, predict=infer, build=None, spatial=False):
    results = {}
    for k, record in data.items():
        plan = record["plan"]
        grade, obstacles = local_site(record)
        source_overlap = sh.Polygon(plan["footprint"]).intersection(shape(record["neighbors"])).area
        out = results[k] = {"source_overlap_m2": round(source_overlap, 6)}
        if reports[k]["issues"]:
            continue
        xyz = np.asarray(record["xyz"])
        folds = split_returns(xyz, k, spatial)
        out.update(failed=[], main=[], samples=0, additions=[])
        scores = {"auto": [], "flat": []}
        for i in range(5):
            try:
                if not (folds == i).any():
                    raise ValueError("empty test fold")
                train = xyz[folds != i]
                mass = predict(plan, train, obstacles)
                if build:
                    rows, entry = build(dict(record, xyz=train), mass, grade, obstacles)
                else:
                    rows, entry = assemble(plan, mass, grade, obstacles)
            except ValueError as exc:
                out["failed"].append(str(exc))
                continue
            error, _ = residuals(dict(record, xyz=xyz[folds == i]), {"auto": rows})
            if not len(error["auto"]):
                out["failed"].append("no scored test points")
                continue
            r = entry.get("roof_specs", mass["roofs"])[0]
            out["main"].append([r["kind"], r["axis"], r["ridge_fraction"], entry["levels"]])
            out["additions"].append([entry["porch_basis"], (entry.get("wing") or {}).get("index")])
            out["samples"] += len(error["auto"])
            for name, values in error.items():
                scores[name].extend(values)
        out["median_m"] = {name: round(float(np.median(v)), 3) for name, v in scores.items() if v}
    return results


if __name__ == "__main__":
    data = json.loads((OUT / "inputs.json").read_bytes())
    reports = json.loads((OUT / "results.json").read_bytes())
    results = crosscheck(data, reports)
    write("stability.json", results)
    for k, r in results.items():
        if "main" in r:
            print(
                k,
                r["median_m"],
                len(r["failed"]),
                "failed,",
                len(set(map(tuple, r["main"]))),
                "main forms",
            )
