"""Build the local two-block comparison from a paired run, or reuse a matching city pass."""

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import district
import review
from hanover import pair

STREETS = {
    "D": (-353047, -353192, 353521, 353636),
    "E": (353192, -353432, -353465, 353028),
}
GROUPS = {
    "all": ("Both blocks", "George to Hanover · Caroline Street"),
    "E": ("Block E", "Caroline to Sophia"),
    "D": ("Block D", "Princess Anne to Caroline"),
    "AB": ("Neighbor check", "Amelia to William"),
    "MS": ("Market Square", "Six views along the existing route"),
}
# Start on the west side, then widen to the district.
NOTES = {
    "Crown": ("D", "Three stepped parapet sections sit above the tall arched windows."),
    "Dormers": (
        "E",
        "The six dormers were already there. Look at the shutters, roof finishes and depth of the shop windows.",
    ),
    "South": (
        "all",
        "From George Street, the two blocks flank Caroline all the way to Hanover.",
    ),
    "Both": (
        "all",
        "The church is on the right. The river side, with two service yards behind the shops, is on the left.",
    ),
    "Corner": (
        "E",
        "A broad red brick building turns the corner at George. Follow the white bands above the awnings.",
    ),
    "Red": (
        "E",
        "The two-story corner has fewer upper windows than the narrow shops farther south.",
    ),
    "Shops": ("E", "A narrow break between the shops opens into a service passage."),
    "Teal": (
        "E",
        "A tall, pale storefront has two tiers of divided windows above a deep green fascia.",
    ),
    "Roof": (
        "E",
        "The eaves step down to three pitched roofs at the Hanover end of the street.",
    ),
    "Hanover": (
        "D",
        "The red brick corner has a stone base and a cornice that turns onto Hanover.",
    ),
    "West": (
        "D",
        "Several addresses share the long west frontage. Look for changes of color and bay width.",
    ),
    "North": ("D", "The far side of George leads back to the Market Square block."),
    "Walk": (
        "D",
        "At walking height, look along the glass and the edge of the brick sidewalk.",
    ),
    "Church": (
        "D",
        "The octagonal tower and pointed windows face Princess Anne Street.",
    ),
    "Anne": (
        "D",
        "Looking along the church toward George, with the spire of St. George’s farther north.",
    ),
    "Garden": (
        "D",
        "Paths cross the lawn between the church and its neighbor on Princess Anne.",
    ),
    "Steps": ("D", "The adjoining sidewalk meets the approach to the pointed doorway."),
    "George": (
        "D",
        "George slopes toward the river. The surface changes from concrete to brick near Caroline.",
    ),
    "Lane": (
        "D",
        "This service lane starts at the edge of the existing Market Square street work.",
    ),
    "WestHigh": (
        "D",
        "Looking across the church roof and the lane between Princess Anne and the Caroline shops.",
    ),
    "HanoverWest": (
        "D",
        "On the left, the frontages run downhill toward Caroline. Work stops on this side of Hanover.",
    ),
    "Sophia": (
        "E",
        "The corner house stands between the George access and the river side of the block.",
    ),
    "Lot": (
        "E",
        "The asphalt lot connects to Sophia Street and George Street. Stall widths and paint are estimates.",
    ),
    "River": (
        "E",
        "Looking toward George along the curb and the entrances to the yards.",
    ),
    "Gravel": ("E", "The unstriped part of the yard has a lighter aggregate finish."),
    "EastHigh": (
        "E",
        "The two parking surfaces meet at the low divider behind the shops.",
    ),
    "Cottage": (
        "E",
        "The smaller buildings near Hanover stand beside the southern exit from the yard.",
    ),
    "HanoverEast": (
        "E",
        "The near side of Hanover turns past the end of the shop row. Buildings across the street retain the city treatment.",
    ),
    "Crossing": (
        "all",
        "Looking diagonally across Caroline from the far side of Hanover.",
    ),
    "Baptist": (
        "AB",
        "Shared render geometry includes the Baptist church at Amelia. Its tower and trim should stay in place.",
    ),
    "Exchange": (
        "AB",
        "Looking back across William at the entrance to the earlier blocks.",
    ),
}
STOPS = [
    ["Both", "Overview"],
    ["Dormers", "East shops"],
    ["Crown", "West shops"],
    ["Hanover", "Hanover"],
    ["Church", "Church"],
    ["Garden", "Garden"],
    ["EastHigh", "Sophia yards"],
    ["Baptist", "Neighbors"],
    ["MS01", "Market Square"],
]


def trial(name, root=pair.ROOT):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name):
        raise ValueError(name)
    return root / name


def verified(previous, revised, module, views, streets, owners, faces):
    """Only publish comparable city views with all three layers and every street face."""
    before, after = (district.read(p / "inputs.json") for p in (previous, revised))
    for key in ("input_sha", "hide", "views"):
        if before[key] != after[key]:
            raise ValueError("Mismatched " + key)
    if set(after["groups"]) != {module + "." + name for name in pair.GROUPS}:
        raise ValueError("Expected the combined building, street and garden preview")
    left, right = previous / "before", revised / "after"
    a, b = (district.read(p / "eyes.json") for p in (left, right))
    if a != b or list(a) != list(b) or list(a) != list(after["views"]):
        raise ValueError("Camera readbacks differ")
    if sorted(v[1] for v in views) != sorted(a):
        raise ValueError("Incomplete route")
    if {review.dimensions(p / (k + ".png")) for k in a for p in [left, right]} != {
        (1280, 720)
    }:
        raise ValueError("Expected a pair of 720p images per pose")
    blocks = district.coverage(after, streets, owners)
    source = HERE.parent / module / "street.json"
    if {x[0][:2] for x in district.read(source)["fixtures"]} != faces:
        raise ValueError("Missing street frontage")
    counts = Counter(v["role"] for v in after["placements"].values())
    totals = Counter()
    for item in blocks.values():
        totals.update({k: v for k, v in item.items() if isinstance(v, int)})
    if totals["exteriors"] != counts["exterior"]:
        raise ValueError("Exterior coverage differs from the published inventory")
    return blocks, counts, totals


def payload(previous, revised):
    from hanover.buildings import BLOCKS

    titles = {row[0]: row[1] for row in pair.SHOTS}
    views = [[area, k, titles[k], text] for k, (area, text) in NOTES.items()]
    views.extend(row for row in review.VIEWS if row[0] == "MS")
    blocks, counts, totals = verified(
        previous, revised, "hanover", views, STREETS, BLOCKS,
        {"DG", "DC", "DP", "DH", "EC", "EG", "EH", "ES"},
    )
    labels = {
        "edition": "George to Hanover",
        "leftLabel": "Consolidated city",
        "rightLabel": "Two-block preview",
        "district": "South of Market Square.",
        "summary": f"{totals['addresses']} address records span {totals['footprints']} modeled footprints.",
        "remaining": f"{sum(len(b['other']) for b in blocks.values())} smaller structures",
    }
    return {
        "size": [1280, 720],
        "groups": GROUPS,
        "views": views,
        "stops": STOPS,
        "cells": ["A", "B", "MS", "C", "D", "E"],
        "highlights": {"all": ["D", "E"], "AB": ["A", "B"]},
        "trees": counts["street tree"],
        "plants": counts["low planting"],
        "fixtures": sum(
            counts[k] for k in ("lamp", "bin", "pole", "sign", "signal", "rack")
        ),
        "exteriors": counts["exterior"],
        "labels": labels,
        "blocks": blocks,
        "reports": [
            ["report.html#art", "Independent art review ↗"],
            ["report.html#gtx", "GTX performance ↗"],
            ["report.html#usage", "Token usage ↗"],
        ],
    }


def publish(previous, revised, dest, report=None, build=payload):
    data = build(previous, revised)
    page = (review.HERE / "review.html").read_text(encoding="utf8")
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise FileExistsError(dest)
    if report:
        (dest / "report.html").write_bytes(report.read_bytes())
    else:
        data.pop("reports")
    for side, folder in (("before", previous), ("after", revised)):
        (dest / side).mkdir()
        for _, key, *_ in data["views"]:
            path = Path(side, key + ".png")
            os.link(folder / path, dest / path)
    page = page.replace("/*GALLERY*/", json.dumps(data, ensure_ascii=False))
    (dest / "index.html").write_text(page, encoding="utf8")
    print(data["blocks"], len(data["views"]), "verified pairs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name")
    ap.add_argument("--before")
    ap.add_argument(
        "--report", type=Path, help="Optional local art, benchmark and usage summary"
    )
    ap.add_argument(
        "--dest", type=Path, default=district.ROOT / "docs/regional-rollout/Blocks02"
    )
    args = ap.parse_args()
    publish(
        trial(args.before or args.name),
        trial(args.name),
        args.dest.resolve(),
        args.report,
    )
