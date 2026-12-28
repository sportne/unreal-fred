"""Controlled width and offset retest. The R11 address trials live in replay.py."""

from collections import Counter
from copy import deepcopy
from itertools import product

import pilot3
from pilot3 import OUT, compare

# isort: split
# pilot3 initializes the earlier study and kit import paths.
import house_study
from range_study import geometry
from sites import load, require, save


def treatment(rec, raw, obs, cues):
    """Keep the original study grid and approach. Only change the fitting logic."""
    obs.update(front_visible="yes", note="", uncertain="")
    raw["audit"] = {}
    current, info = pilot3.build(rec, raw, obs, {"bays": 3, **cues}, paint=False)
    return {
        "id": obs["id"],
        "plan": rec["plan"],
        "kind": "house",
        "new": current,
        "info": info,
    }


def run():
    baseline = {
        (r["name"], r["width"], r["requested"]): r
        for r in load(compare.OUT / "dimensions.json")
    }
    results = []
    for model, width, target in product(
        house_study.EXAMPLES, (6.5, 8.0, 11.5), (0.28, 0.5, 0.72)
    ):
        params = list(deepcopy(model))
        code = params[0]
        params[5] = width, params[5][1]
        params[7] = target
        prior = baseline[code, width, target]
        previous = house_study.house(*params)
        require(
            geometry(previous["new"]) == prior["geometry"], "Previous study changed"
        )
        data = house_study.house(*params, treatment=treatment)
        (door,) = (r for r in data["new"] if r["mesh"] == "fitted_door")
        issues = data["info"]["checks"]["issues"]
        missing = house_study.omissions(data)
        missing.update(data["info"]["detail"]["declined"])
        require(prior["door"] == round(door["loc"][0] / width, 3), "Entry moved")
        require(not data["info"]["axes"]["declined"], "Bay layout changed")
        out = {
            "name": code,
            "width": width,
            "requested": target,
            "before": prior["matched"],
            "matched": not issues and not missing,
            "issues": issues,
            "declined": missing,
            "geometry": geometry(data["new"]),
        }
        results.append(out)
        if width == 6.5 and target == 0.28:
            data["old"] = previous["new"]
            data["name"], data["figure"], data["source"] = house_study.TITLES[code]
            data["stats"] = {k: compare.summary(data[k], code) for k in ("old", "new")}
            save(OUT / "studies" / (code + ".json"), compare.first.loadable(data))
        if not out["matched"]:
            print(code, width, target, issues, missing)
    require(len(results) == len(baseline) == 45, "Study incomplete")
    save(OUT / "dimensions.json", results)
    print("Previous", Counter(r["width"] for r in results if r["before"]))
    print("New", Counter(r["width"] for r in results if r["matched"]))
    print("Unique outcomes", len({r["geometry"] for r in results}))


if __name__ == "__main__":
    run()
