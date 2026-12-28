"""Render only modified descriptions at the exact cameras of the first pass."""

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from automatic.render_trial import ROOT, HouseView, studio


class Repeat(HouseView):
    def __init__(self, path, folder, stem):
        super().__init__(path)
        self.directory = folder
        self.stem = stem

    def camera(self, data, angle, points):
        note = self.directory / f"{self.stem}-{angle}.json"
        spec = json.loads(note.read_bytes())
        if spec["site"] != data["site"]["id"] or not spec["rendered"].get("economy"):
            raise ValueError("Cannot lock the first camera for " + str(note))
        return {k: spec[k] for k in ("location", "direction", "lens", "shift", "aspect", "ground")}

    def sources(self):
        return [__file__, *super().sources()]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--angles", choices=studio.ANGLES, nargs="+", default=["front", "right", "roof"])
    cli.add_argument("--refs", nargs="+")
    cli.add_argument("--final", action="store_true", help="Render the second correction cycle")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    first, output = ROOT / "first" / "frames", ROOT / ("final" if args.final else "second")
    cases = json.loads((output / "results.json").read_bytes())["rows"]
    for row in cases:
        ref, stem = row["ref"], row["address"].split()[0]
        if not row["revised"] or (args.refs and ref not in args.refs):
            continue
        directory = output / "models" / ref
        model = json.loads((directory / (stem + ".json")).read_bytes())
        walks = model["site"]["walks_by_model"]
        study = Repeat(walks["economy"], first / ref, stem)
        first_note = first / ref / f"{stem}-{args.angles[0]}.json"
        spec = json.loads(first_note.read_bytes())
        opts = argparse.Namespace(input=directory, folder=ref, sites=[stem], models=["economy"],
                                  angles=args.angles, width=spec["width"], samples=spec["samples"])
        studio.render(opts, output=output / "frames", study=study)


if __name__ == "__main__":
    main()
