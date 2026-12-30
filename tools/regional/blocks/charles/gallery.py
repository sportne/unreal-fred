"""Build the offline Charles two-block gallery from verified game captures."""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from charles import buildings, pair
from hanover import gallery

GROUPS = {
    "all": ("Two blocks", "Charles to Princess Anne · George to Amelia"),
    "F": ("Block F", "William to Amelia"),
    "G": ("Block G", "George to William"),
    "ABC": ("Neighbors", "The earlier William blocks"),
    "MS": ("Market Square", "Six views on the original route"),
}
# Three are parts in the inventory. The other two also represent canopies
# in the authored C1 geometry. None is an independent building.
ATTACHMENTS = {2317274, 2317278, 2317300, 2317319, 2317328}
STOPS = [
    ["Air", "Overview"],
    ["Cafe", "William"],
    ["Court", "Court"],
    ["Amelia", "Amelia"],
    ["NorthLot", "Parking"],
    ["Portico", "Princess Anne"],
    ["Row", "George"],
    ["Terrace", "Charles"],
    ["Exchange", "Neighbors"],
    ["MS01", "Market Square"],
]


def payload(previous, revised):
    views = [[area, key, name, note] for key, area, name, *_, note in pair.ROUTE]
    views.extend(row for row in gallery.review.VIEWS if row[0] == "MS")
    blocks, counts, totals = gallery.verified(
        previous, revised, "charles", views, pair.STREETS, buildings.BLOCKS,
        {"FW", "FA", "FP", "FC", "GW", "GG", "GP", "GC"},
    )
    if not ATTACHMENTS.issubset(set().union(*buildings.BLOCKS.values())):
        raise ValueError("Check attachment ownership")
    return {
        "size": [1280, 720],
        "groups": GROUPS,
        "views": views,
        "stops": STOPS,
        "cells": ["F", "A", "B", "G", "MS", "C"],
        "columns": 3,
        "highlights": {"all": ["F", "G"], "ABC": ["A", "B", "C"]},
        "trees": counts["street tree"],
        "plants": counts["low planting"],
        "fixtures": sum(counts[k] for k in ("lamp", "bin", "pole", "sign", "signal", "rack")),
        "exteriors": counts["exterior"] - len(ATTACHMENTS),
        "blocks": blocks,
        "labels": {
            "edition": "Charles to Princess Anne",
            "leftLabel": "Consolidated city",
            "rightLabel": "Two-block preview",
            "district": "West of Market Square.",
            "summary": f"{totals['addresses']} address records span {totals['footprints']} modeled footprints.",
            "remaining": f"{sum(len(b['other']) for b in blocks.values())} other structures unchanged. Four canopies and one portico also received updates",
            "references": "City EagleView observations from March 17, 20 and 26, 2026 informed the layout.",
        },
        "reports": [
            ["report.html#art", "Independent art review ↗"],
            ["report.html#usage", "Cost per exterior ↗"],
            ["comparison.jpg", "Quick comparison ↗"],
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--before")
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--dest", type=Path, default=gallery.district.ROOT / "docs/regional-rollout/Blocks03"
    )
    args = parser.parse_args()
    gallery.publish(
        gallery.trial(args.before or args.name, pair.ROOT),
        gallery.trial(args.name, pair.ROOT),
        args.dest.resolve(),
        args.report,
        payload,
    )
