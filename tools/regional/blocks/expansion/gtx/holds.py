"""Supplement Hanover's GTX runs with two reversed tours of outward views."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hanover/gtx"))
import routes
import score

# Frozen BugItGo positions from CityBlocks/source/*/inputs.json views, 2026-12-29.
VIEWS = {
    "JQGrove": "-72403.88 -143689.73 -416.52 4 -62.447 0",
    "FNWillis": "-70391.42 141185.33 457.48 11 44.256 0",
    "IGBend": "-26519.77 115336.39 279.29 7 -96.911 0",
    "HVChatham": "55186.16 -27816.69 1885.69 6 -172.875 0",
    "HVCarter": "-75310.77 -213007.84 860.16 5 102.095 0",
    "HSTerrace": "-148564.36 -24104.81 1979.98 6 175.741 0",
    "DPVisitor": "-65785.12 114173.63 1535.43 7 -117.867 0",
    "EWShop": "-120568.79 -109880.38 937.21 4 -71.565 0",
    "IPorch": "-17575.49 -13461.13 1035.58 5 -25.133 0",
}


def tour(names):
    moves, spans = [], []
    for i, name in enumerate(names):
        tick = 44 + 320 * i
        moves.append(f"{tick}:BugItGo {VIEWS[name]}")
        spans.append([tick + 180, tick + 300])
    return dict(commands=routes.PREFIX + ",".join(moves), score=spans,
                frames=spans[-1][1] + 16, diag=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "score"])
    parser.add_argument("folder", type=Path, nargs="?", default=routes.OUT)
    args = parser.parse_args()
    root = score.OUT = args.folder
    manifest = (root / "package_files.json").read_bytes()
    expected = hashlib.sha256(manifest).hexdigest().upper()
    digest = json.dumps(json.loads(manifest), sort_keys=True, separators=(",", ":"))
    if hashlib.sha256(digest.encode()).hexdigest() != json.loads(
        (root / "inputs.json").read_bytes()
    )["package"]:
        raise ValueError("Wrong package")
    seen, versions = set(), set()
    samples = {k: [] for k in VIEWS}
    for batch, names in [("outa", list(VIEWS)), ("outb", list(reversed(VIEWS)))]:
        plan = tour(names)
        schedule = root / f"{batch}.json"
        if args.mode == "prepare":
            schedule.write_text(json.dumps({"Outside": plan}), encoding="ascii")
            continue
        receipt = (root / batch / "verified.txt").read_text(encoding="utf-16")
        if receipt.strip() != "Verified " + expected:
            raise ValueError("Wrong package receipt")
        data, changes, version = score.read(batch, "Outside", plan, seen)
        versions.add(version)
        print(batch, version, "streaming state changes", changes)
        for name, (start, stop) in zip(names, plan["score"], strict=True):
            rows = data[start:stop]
            samples[name].extend(rows)
            result = score.pool(rows)
            print(batch, name, round(result["fps"], 2), result["late"], result["adds"])
    if args.mode == "score":
        if len(versions) != 1:
            raise ValueError("Different engine or driver")
        samples["Outside"] = [r for group in samples.values() for r in group]
        report = {k: score.pool(v) for k, v in samples.items()}
        (root / "holds.json").write_text(json.dumps(report, indent=2, allow_nan=False))
        print(report["Outside"])


if __name__ == "__main__":
    main()
