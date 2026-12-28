"""Five local survey cues on a common, synthetic 9 m by 12 m footprint.

Historic District Survey cited in README. Reuse only the described features.
These study dimensions and the points sampled on the ideal roofs are synthetic.
Never send these fixtures to the regional placement or photographic evidence set.
"""

import argparse
from contextlib import ExitStack
from unittest.mock import patch

import compare

# isort: split
# compare adds the original fitting modules and pinned kit to the import path.
import assembly
import experiment
import houses
import roof_forms
import shape_dormer
import shape_porch
import shop_examples
import storeys
from inspect_fit import inspect_fit


def house(seed, levels, kind, axis, wall, dims, pitch, fraction, note, cues, nbays=3, *, treatment=None):
    """Model a historical feature on controlled, flat ground and a synthetic slope."""
    w, d = dims
    u = fraction * w
    ring = [[0.0, 0.0], [w, 0.0], [w, d], [0.0, d]]
    plan = {
        "id": seed,
        "footprint": ring,
        "front": 0,
        "suppress": [],
        "ground": 0.0,
        "model": kind,
        "siding": wall,
        "access": {"mode": "road", "door": [u, 0.0], "destination": [u, -6.0]},
    }
    eave = 3.65 if levels == 1 else 6.15
    top = eave + pitch
    xy = []
    for i in range(24):
        for j in range(30):
            vx, vy = (i + 0.5) / 24, (j + 0.5) / 30
            primary, secondary = min(vx, 1 - vx), min(vy, 1 - vy)
            if axis == "x":
                primary, secondary = secondary, primary
            height = (0.12 + 2.50 * primary * 2) / 2.62
            if kind == "hip":
                height = (0.09 + 2.45 * min(primary * 2, secondary * 12 / 3.8)) / 2.54
            xy.append([vx * w, vy * d, eave + height * pitch])
    rec = {
        "plan": plan,
        "xyz": xy,
        "neighbors": {"type": "GeometryCollection", "geometries": []},
    }
    spec = {
        "kind": kind,
        "axis": axis,
        "eave": eave,
        "peak": top,
        "ridge_fraction": 0.5,
        "fallback": False,
        "samples": len(xy),
    }
    mass = {
        "outline": ring,
        "boxes": [[0.0, 0.0, w, d]],
        "eave": eave,
        "peak": top,
        "levels": levels,
        "roofs": [spec],
    }
    obstacles = experiment.shape(rec["neighbors"])
    flat = shop_examples.flat
    with ExitStack() as stack:
        for m in (experiment, shape_porch, shape_dormer, roof_forms):
            if hasattr(m, "grade"):
                stack.enter_context(patch.object(m, "grade", flat))
            if hasattr(m, "local_site"):
                stack.enter_context(
                    patch.object(m, "local_site", lambda rec: (flat, obstacles))
                )
        rows, entry = assembly.assemble(plan, mass, flat, obstacles, front_bays=nbays)
        checks = inspect_fit(rows, obstacles, flat)
        raw = {
            "placements": rows,
            "entry": entry,
            "mass": mass,
            "checks": checks,
            "stage": "visual review",
            "issues": checks["issues"],
        }
        obs = {
            "identified": True,
            "id": seed,
            "roof": note,
            "confidence": "high",
            "stories": levels,
            "front_type": "house",
            "porch": bool(cues.get("span")),
        }
        if treatment is not None:
            return treatment(rec, raw, obs, cues)
        revised, floors = storeys.apply(rec, raw, obs)
        revised, roof = roof_forms.apply(rec, revised, obs)
        new, trim = houses.apply(rec, revised, cues)
        check = inspect_fit(new, obstacles, flat)
    return {
        "id": seed,
        "kind": "house",
        "plan": plan,
        "old": rows,
        "new": new,
        "info": {"floors": floors, "roof": roof, "frontage": trim, "checks": check},
    }


EXAMPLES = [
    (
        "foursquare",
        2,
        "hip",
        "y",
        "cream",
        (9.0, 12.0),
        3.1,
        0.5,
        "hip with a front dormer",
        {"porch": True, "span": "full", "shutters": True, "piers": True},
    ),
    (
        "gable",
        2,
        "gable",
        "y",
        "mist",
        (9.0, 12.0),
        3.1,
        0.5,
        "front gable",
        {"porch": True, "span": "full", "attic_pair": True, "piers": True},
    ),
    (
        "bungalow",
        1,
        "gable",
        "x",
        "cream",
        (9.0, 12.0),
        3.7,
        0.5,
        "side gable with grouped dormer",
        {"porch": True, "span": "full", "piers": True},
    ),
    (
        "brickhouse",
        1,
        "hip",
        "y",
        "brick",
        (9.0, 12.0),
        2.8,
        0.5,
        "hip with front dormer",
        {"porch": True, "span": "full", "piers": True},
    ),
    (
        "cape",
        1,
        "gable",
        "x",
        "mist",
        (9.0, 12.0),
        3.7,
        0.5,
        "side gable with two dormers",
        {"shutters": True, "awning": False},
    ),
]

TITLES = {
    "foursquare": ("American Foursquare", 155, "1305 Prince Edward Street"),
    "gable": ("Front gable with attic pair", 154, "1209 Winchester Street"),
    "bungalow": ("Side gable bungalow", 160, "407 Herndon Street"),
    "brickhouse": ("Brick bungalow", 161, "1307 Prince Edward Street"),
    "cape": ("Cape Cod Revival", 163, "1413 Winchester Street"),
}


def omissions(data):
    """Report which requested features dropped out, including silent fallbacks."""
    code, info = data["id"], data["info"]
    expected = 2 if code == "cape" else 0 if code == "gable" else 1
    missing = dict(info["frontage"]["declined"])
    if len(info["roof"]["dormers"]) != expected:
        missing["dormer"] = "Requested roof lights did not fit"
    if code == "gable" and "attic" not in info["frontage"]["applied"]:
        missing.setdefault("attic", "The gable did not receive the attic pair")
    if code != "cape" and "porch" not in info["frontage"]["applied"]:
        missing.setdefault("porch", "The full porch did not fit")
    return missing


def widths():
    """Test three approach targets on each of three non-default frontage widths."""
    from range_study import geometry

    results = []
    for code, levels, kind, axis, wall, (_, depth), pitch, _, note, cues in EXAMPLES:
        for width in (6.5, 8.0, 11.5):
            for station in (0.28, 0.50, 0.72):
                data = house(
                    code,
                    levels,
                    kind,
                    axis,
                    wall,
                    (width, depth),
                    pitch,
                    station,
                    note,
                    cues,
                )
                (door,) = (p for p in data["new"] if p["mesh"] == "fitted_door")
                missing = omissions(data)
                issues = data["info"]["checks"]["issues"]
                results.append(
                    {
                        "name": code,
                        "width": width,
                        "requested": station,
                        "door": round(door["loc"][0] / width, 3),
                        "declined": missing,
                        "issues": issues,
                        "matched": not issues and not missing,
                        "geometry": geometry(data["new"]),
                    }
                )
    return results


def trials():
    for args in EXAMPLES:
        data = house(*args)
        code = data["id"]
        title, figure, source = TITLES[code]
        info = data["info"]
        compare.require(not info["checks"]["issues"], "Check study geometry")
        compare.require(not omissions(data), "Incomplete design study")
        data.update(name=title, figure=figure, source=source)
        yield data


if __name__ == "__main__":
    import range_study

    parser = argparse.ArgumentParser()
    parser.add_argument("--widths", action="store_true")
    args = parser.parse_args()
    for item in trials():
        range_study.write("sources", item["id"], item)
        print(item["name"], item["info"]["frontage"]["applied"])
    if args.widths:
        summary = widths()
        compare.save(compare.OUT / "dimensions.json", summary)
        print(
            sum(r["matched"] for r in summary), "complete layouts out of", len(summary)
        )
