"""Compare one-pass, detector, and detector-plus-correction front elevations.

From repository root, run 'python tools/regional/buildings/vision/pilot.py'.
Use --aerial for the second study, the historical street study is the default.
Use --live while the temporary study inputs still exist. Otherwise replay the
small, frozen observation set. Blender takes the same input in both cases.
"""

import argparse
import hashlib
import itertools
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3] / "Saved/regional-rollout/Vision"
ARMS = ("direct", "local", "assisted")
# Approximate principal frontage of each test rig, in metres. No plot depth or
# elevation constraints are passed to a reader. The studio supplies those.
RIGS = dict(zip((f"V{i:02}" for i in range(1, 9)), [12.4, 7.9, 10.6, 11.6, 5.3, 8.9, 7.8, 14.7]))
PAINT = ("color", "trim", "roof_color")
FIELDS = {"use", "floors", "rows", "roof", "dormers", "attic", "chimneys", "wall", *PAINT,
          "shutters", "porch", "cover", "posts", "rail", "steps", "awning"}
OPENINGS = {"window", "paired", "triple", "door", "double_door", "display", "passage"}
DOOR = {"door", "double_door"}


def read(p):
    return json.loads(p.read_bytes())


def write(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def live(work=WORK, prefix=""):
    sources = read(HERE / (prefix + "sources.json"))["views"]
    for row in sources:
        name = row["view"] + ".jpg"
        if hashlib.sha256((work / "input" / name).read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Input mismatch: {name}")
    answers = {"direct": read(work / "read.json"), "local": read(work / "detector/observations.json"),
               "corrections": read(work / "patches.json")}
    proposals = {k: {prop: val for prop, val in v.items() if val is not None}
                 for k, v in answers["local"].items()}
    if proposals != read(work / "proposals.json"):
        raise ValueError("Corrections must reference the frozen detector reading")
    return answers


def validate(v):
    if v.keys() - FIELDS:
        raise ValueError(f"Unknown property {v.keys() - FIELDS}")
    if v.get("floors") is not None and v["floors"] not in range(1, 5):
        raise ValueError("Invalid storey count")
    for row in v.get("rows") or []:
        prev = 0
        for kind, x in row:
            if kind not in OPENINGS or (x is not None and not prev <= x <= 1):
                raise ValueError(row)
            if x is not None:
                prev = x


def prepare(answers, prefix=""):
    if any(set(group) != RIGS.keys() for group in answers.values()):
        raise ValueError("Expected exactly the same eight input views")
    sources = {x["view"]: x for x in read(HERE / (prefix + "sources.json"))["views"]}
    # Each order occurs at least once. Two additional rotations keep each
    # method in each position either twice or three times across the set.
    orders = list(itertools.permutations(ARMS)) + [ARMS, ARMS[1:] + ARMS[:1]]
    random.Random(12792 if prefix else 12791).shuffle(orders)
    key, cases = {}, {}
    for site, order in zip(RIGS, orders, strict=True):
        key[site] = dict(zip("abc", order))
        all_reads = {a: answers[a][site] for a in ARMS[:2]}
        all_reads["assisted"] = all_reads["local"] | answers["corrections"][site]
        for v in all_reads.values():
            validate(v)
        cases[site] = {"width": RIGS[site], "arms": {
            letter: {p: val for p, val in all_reads[arm].items()
                     if val is not None and (sources[site]["color"] or p not in PAINT)}
            for letter, arm in key[site].items()}}
    return key, cases


def cue(name, obs):
    rows = obs.get("rows") or []
    lower = rows[0] if rows else []
    if name == "upper_bays":
        return len(rows[-1]) if len(rows) >= 2 and rows[-1] else None
    if name == "main_door":
        x = next((x for k, x in lower if k in DOOR), None)
        if x is None:
            return None
        return "left" if x < 1/3 else "right" if x > 2/3 else "center"
    if name == "paired_lower":
        kinds = [k for k, _ in lower]
        if not kinds:
            return None
        if kinds.count("paired") == 2:
            return True
        return (len(kinds) == 5 and kinds[2] in DOOR and kinds.count("window") == 4)
    if name == "chimney":
        if "chimneys" not in obs:
            return None
        xs = obs["chimneys"]
        if not xs:
            return "none"
        return "right" if max(xs) > .6 else "left" if min(xs) < .4 else "center"
    if name == "shopfront":
        if any(k == "display" for k, _ in lower):
            return True
        return None if "use" not in obs else obs["use"] == "shop"
    if name == "porch_present":
        return None if "porch" not in obs else obs["porch"] != "none"
    return obs.get(name)


def evaluate(key, cases, visibility=None):
    probes = read(HERE / "cues.json")
    if visibility is not None:
        probes = {site: [(k, v) for k, v in record["cues"].items() if v is not None]
                  for site, record in visibility.items()}
    result = {}
    for site, arms in key.items():
        result[site] = {}
        for letter, arm in arms.items():
            obs = cases[site]["arms"][letter]
            checks = {}
            for name, target in probes[site]:
                got = cue(name, obs)
                checks[name] = {"target": target, "answer": got, "status":
                                "open" if got is None else "hit" if got == target else "miss"}
            result[site][arm] = checks
    return result


def row_checks(key, cases, reference):
    """Compare visible front bays in order, counting groups once.

    A null reference row has too much occlusion or depth ambiguity. Extra
    predicted storeys are checked separately by the storey count, not here.
    """
    result = {}
    for site, arms in key.items():
        truth = reference[site]["rows"]
        result[site] = {}
        for letter, arm in arms.items():
            predicted = cases[site]["arms"][letter].get("rows") or []
            observed = []
            for level, annotations in enumerate(truth):
                if annotations is None:
                    continue
                row = predicted[level] if level < len(predicted) else []
                got = "".join("d" if k in DOOR else "p" if k == "passage" else "w" for k, _ in row)
                want = annotations if isinstance(annotations, str) else "".join(k for k, _ in annotations)
                observed.append({"floor": level + 1, "reference": want, "answer": got, "exact": got == want})
            result[site][arm] = observed
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--aerial", action="store_true")
    args = parser.parse_args()
    prefix = "aerial_" if args.aerial else ""
    work = WORK / "oblique" if args.aerial else WORK
    answers = live(work, prefix) if args.live else read(HERE / (prefix + "readings.json"))
    key, cases = prepare(answers, prefix)
    reference = read(HERE / ("aerial_visibility.json" if args.aerial else "bays.json"))
    scores = evaluate(key, cases, reference if args.aerial else None)
    work.mkdir(exist_ok=True, parents=True)
    write(work / "key.json", key)
    write(work / "render_input.json", cases)
    write(work / "scores.json", scores)
    rows = row_checks(key, cases, reference)
    write(work / "row_checks.json", rows)
    for arm in ARMS:
        tests = [r for site in rows.values() for r in site[arm]]
        total = sum(t["exact"] for t in tests)
        print(arm, dict(Counter(c["status"] for r in scores.values() for c in r[arm].values())),
              f"{total}/{len(tests)} bay sequences")


if __name__ == "__main__":
    main()
