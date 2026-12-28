"""Matched earlier, unassisted and guided views in one background Blender process."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from storefronts import studio
from transfer import render
from urban import render_urban

ROOT = HERE.parents[3] / "Saved/regional-rollout/M8"
MODES = ("previous", "unassisted", "economy")


class HouseView(render.Study):
    def __init__(self, path):
        super().__init__(render_urban)
        self.path = path

    def street(self, scene, site):
        surround = dict(site["surround"], paving=self.path)
        return render_urban.street(scene, dict(site, surround=surround))

    def sources(self):
        return [__file__, *super().sources()]


def render_study(args):
    cases = json.loads((ROOT / args.run / "results.json").read_bytes())["rows"]
    # Use each site's own directory. Two different streets can share a house number.
    groups = defaultdict(list)
    for item in cases:
        if args.refs and item["ref"] not in args.refs:
            continue
        ref = item["ref"]
        stem = item["address"].split()[0]
        expected = ["previous"]
        if not item["unassisted"]["hold"]:
            expected.append("unassisted")
        if not item["guided"]["hold"]:
            expected.append("economy")
        if item["street"] is None:
            print(ref, "no site for a matched frame")
            continue
        directory = ROOT / args.run / "models" / ref
        path = directory / (stem + ".json")
        data = json.loads(path.read_bytes())
        if data["site"]["id"] != item["id"] or [k for k in MODES if k in data] != expected:
            raise ValueError("Invalid comparison for " + ref)
        for mesh in data["previous"]:
            if mesh["mesh"] not in data["definitions"]:
                raise ValueError("Missing original body")
        wanted = [k for k in expected if k in args.models]
        paths = defaultdict(list)
        for name in wanted:
            paths[json.dumps(data["site"]["walks_by_model"][name])].append(name)
        for path, modes in paths.items():
            groups[ref, path].append((modes, stem, directory))
    original = studio.MODELS
    try:
        studio.MODELS = MODES
        for (ref, path), entries in groups.items():
            for modes, stem, directory in entries:
                options = argparse.Namespace(input=directory, folder=ref, sites=[stem],
                                             models=modes, angles=args.angles,
                                             width=args.width, samples=args.samples)
                studio.render(options, output=ROOT / args.run / "frames", study=HouseView(json.loads(path)))
    finally:
        studio.MODELS = original


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--run", choices=["first", "second", "final", "smoke"], default="first")
    cli.add_argument("--angles", choices=studio.ANGLES, nargs="+", default=["front", "right", "roof"])
    cli.add_argument("--models", choices=MODES, nargs="+", default=MODES)
    cli.add_argument("--refs", nargs="+")
    cli.add_argument("--width", type=int, default=1080)
    cli.add_argument("--samples", type=int, default=5)
    render_study(cli.parse_args(sys.argv[sys.argv.index("--") + 1:]))
