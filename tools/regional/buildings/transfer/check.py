"""Check the transfer study against its original, local site data.

The archived fits all used the multi-wing family. These checks describe the
case study. A good roof residual is not a test for architectural merit.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from manhattan.sites import np, require
from storefronts import studio
from transfer import build, context, seal
from urban import site_evidence as evidence


def roof_surface(model):
    """Count the canopy skin where a surveyed plan includes the porch."""
    from inspect_fit import axes

    parts = [evidence._current_roof(model)]
    for row in model["economy"]:
        if not row["id"].endswith("/cover"):
            continue
        faces = model["definitions"][row["mesh"]]
        tri = np.array(
            [[v[0], v[i - 1], v[i]] for _, v, _ in faces for i in range(2, len(v))]
        )
        parts.append((tri * row["scale"]) @ axes(row) + row["loc"])
    return np.concatenate(parts)


def align(model, site, points):
    # The regional02 bodies in this sample are all flat-roof stock masses.
    prior = np.array(
        [
            v
            for row in model["previous"]
            for slot, v, _ in model["definitions"][row["mesh"]]
            if slot == "phase2_Membrane"
        ]
    )
    require(len(prior) > 0, "Unexpected Phase 2 roof")
    fit = evidence.survey._errors(
        points, {"earlier": prior, "new": roof_surface(model)}
    )
    layers = evidence.survey.surfaces(site)
    stairs = evidence._landings(site, layers, model)
    # The renderer only draws a straight sidewalk proxy. Test where each
    # drawn approach ends on the real triangle surface before using it.
    paving = model["site"]["surround"]
    coverage = []
    for key in ("brick", "paving"):
        for left, y, right, back in paving.get(key, []):
            xy = [(x, y) for x in np.linspace(left, right, 101)]
            z = evidence.survey._heights(layers[site["walk_material"]], xy)
            coverage.append(int(np.isfinite(z).sum()))
    return {
        "matched": fit["all"],
        "uncovered": fit["uncovered"],
        "samples": len(points),
        "stairs": stairs,
        "walk_hits_of_101": coverage,
    }


def verify_frames(model, frames):
    """Match the actual studio camera record and input and image hashes."""
    site = model["site"]
    stem = site["address"].split()[0]
    hashes = studio.model_hashes(model, studio.MODELS)
    sizes = json.loads((frames / f"{stem}-counts.json").read_bytes())
    for name in studio.MODELS:
        require(sizes[name]["objects"] == len(model[name]), "Stale geometry counts")
    for angle in studio.ANGLES:
        prefix = stem + "-" + angle
        note = json.loads((frames / f"{prefix}.json").read_bytes())
        require(note["site"] == site["id"] and note["angle"] == angle, "Wrong camera")
        require(note["context"] == studio.digest(site), "Stale context for " + prefix)
        if angle != "roof":
            require(
                abs(note["location"][2] - note["ground"] - studio.EYE) < 0.002,
                "Eye height",
            )
        require(set(note["rendered"]) == set(hashes), "Missing version for " + prefix)
        require(
            studio.current_frames(
                frames / f"{prefix}.json",
                {k: v for k, v in note.items() if k != "rendered"},
                hashes,
            )
            == note["rendered"],
            "Stale or invalid render for " + prefix,
        )
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frames", type=Path, help="Also verify generated Blender images"
    )
    args = parser.parse_args()
    seal.verify()
    sites, points = context.load_sites(), context.roof_points()
    result = {}
    for record in json.loads((HERE / "sample.json").read_bytes())["sites"]:
        ref, key = record["ref"], record["id"]
        site = sites[key]
        stem = site["address"].split()[0]
        params = json.loads((HERE / "fits" / (ref + ".json")).read_bytes())
        model = json.loads((build.OUT / (stem + ".json")).read_bytes())
        require(
            model == json.loads(json.dumps(build.assemble(site, params))),
            "Stale input " + ref,
        )
        row = result[ref] = align(model, site, points[key])
        if args.frames:
            row["counts"] = verify_frames(model, args.frames)
        print(ref, row["matched"], row["uncovered"], row["walk_hits_of_101"])
    out = build.OUT.parent / "check.json"
    out.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
