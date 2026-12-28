"""Build an offline Blocks01 gallery from a paired compare.py run.

python -B tools/regional/blocks/review.py TRIALNAME [--dest DIRECTORY]
"""

import argparse
import json
import os
import re
import shutil
import struct
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
AREA = Path("regional-rollout/Blocks01")

# Walking order, followed by aerial context and the original control route.
GROUPS = {
    "A": ("Block A", "Princess Anne to Caroline · Amelia to William"),
    "B": ("Block B", "Caroline to Sophia · Amelia to William"),
    "C": ("Block C", "Caroline to Sophia · William to George"),
    "all": ("Overview", "Three blocks around William and Caroline"),
    "MS": (
        "Market Square",
        "Control views · Princess Anne to Caroline · William to George",
    ),
}

VIEWS = [
    (
        "A",
        "William",
        "William Street",
        "From the bank, the shopfronts step downhill toward Caroline Street.",
    ),
    (
        "A",
        "Bank",
        "William at Princess Anne",
        "The bank’s tall arched windows face William. The church tower rises behind the corner.",
    ),
    (
        "A",
        "WilliamShops",
        "The William Street shops",
        "Pink, gray and brick storefronts line the north side of William.",
    ),
    (
        "A",
        "Shop",
        "At the shop window",
        "A recessed doorway sits beside two display windows on William Street.",
    ),
    (
        "A",
        "WilliamCorner",
        "William at Caroline",
        "Looking uphill past the pale corner building toward the bank.",
    ),
    (
        "A",
        "Princess",
        "Princess Anne Street",
        "The bank’s arched windows give way to a row of lower shops on the way to the church.",
    ),
    (
        "A",
        "Spire",
        "The Baptist steeple",
        "The steeple marks the approach to Amelia along Princess Anne Street.",
    ),
    (
        "A",
        "Baptist",
        "The church entrance",
        "Red doors and clipped shrubs sit below the tall windows on Princess Anne Street.",
    ),
    (
        "A",
        "Amelia",
        "Amelia at Princess Anne",
        "The crossing and signal arms frame the long side of the church.",
    ),
    (
        "A",
        "Garden",
        "The Amelia Street garden",
        "A low hedge and dark fence separate the garden from the sidewalk.",
    ),
    (
        "A",
        "GardenGate",
        "Inside the garden gate",
        "Brick paths divide around the central planting bed.",
    ),
    (
        "A",
        "GardenHigh",
        "Above the garden",
        "The exterior stair zigzags down the wall beside the garden paths.",
    ),
    (
        "A",
        "Annex",
        "The theater on Caroline",
        "A dark marquee runs across the pale theater wall between two street lamps.",
    ),
    (
        "A",
        "CarolineWest",
        "West side of Caroline",
        "Looking toward Amelia along the shop windows on the west side of the street.",
    ),
    (
        "B",
        "Caroline",
        "Caroline toward Amelia",
        "The low storefront on the right leads into the two-story row farther up Caroline.",
    ),
    (
        "B",
        "Cupola",
        "Below the cupola",
        "A small cupola rises above a long band of display glass on Caroline.",
    ),
    (
        "B",
        "Gables",
        "The Caroline roofline",
        "Dormers and shutters break up the pale upper floors above the shop windows.",
    ),
    (
        "B",
        "Turret",
        "The corner turret",
        "A red conical roof marks the turn from Caroline onto Amelia.",
    ),
    (
        "B",
        "CornerNorth",
        "Amelia at Caroline",
        "Looking back across the intersection toward the cottage and church.",
    ),
    (
        "B",
        "SophiaNorth",
        "Sophia toward William",
        "Trees and poles line the parking edge on the right.",
    ),
    (
        "B",
        "LotHigh",
        "Parking off Sophia",
        "Straight and angled rows meet behind the Caroline shops. The stall layout is an estimate.",
    ),
    (
        "B",
        "Lawn",
        "Behind the shops",
        "Looking across the planted lawn toward the two-story house on Sophia.",
    ),
    (
        "B",
        "Bridge",
        "William from Sophia",
        "Looking uphill from the bridge end of William past brick buildings and street trees.",
    ),
    (
        "C",
        "WilliamEast",
        "William toward Sophia",
        "Lamps and narrow trees stand against the long brick wall on William.",
    ),
    (
        "C",
        "Exchange",
        "Across William Street",
        "The shop windows wrap around the corner from William onto Caroline.",
    ),
    (
        "C",
        "RiverRow",
        "Caroline toward William",
        "From the terrace building, the east side of Caroline stretches back to William.",
    ),
    (
        "C",
        "Terrace",
        "The Caroline terrace",
        "A roof railing traces the setback above broad windows and three arched bays.",
    ),
    (
        "C",
        "Pharmacy",
        "Caroline at George",
        "Green awnings turn the corner from the shops on Caroline onto George.",
    ),
    (
        "C",
        "George",
        "George toward Sophia",
        "The row of green awnings follows the brick wall down George Street.",
    ),
    (
        "C",
        "Blossom",
        "George from Sophia",
        "Looking uphill past the trees toward the church spire beyond Caroline.",
    ),
    (
        "C",
        "Sophia",
        "Sophia from George",
        "An arched opening faces Sophia on the walk toward the service yards.",
    ),
    (
        "C",
        "Wharf",
        "The Sophia garages",
        "The paved lane runs between the two garages. The driveway slopes are visual estimates.",
    ),
    (
        "all",
        "Across",
        "Above Caroline Street",
        "Looking toward Amelia, with the river to the right and Market Square at lower left.",
    ),
    (
        "all",
        "RiverHigh",
        "Above Sophia Street",
        "William divides the blocks on the climb from Sophia toward Princess Anne.",
    ),
    (
        "MS",
        "MS01",
        "MS01 · Caroline Street",
        "From William, look along Caroline toward the Market Square alley.",
    ),
    (
        "MS",
        "MS02",
        "MS02 · The alley",
        "Brick walls frame the approach to Old Town Hall.",
    ),
    (
        "MS",
        "MS03",
        "MS03 · Old Town Hall",
        "The main elevation faces the patterned paving of Market Square.",
    ),
    (
        "MS",
        "MS04",
        "MS04 · The upper steps",
        "The steps lead up from the square between brick planters.",
    ),
    (
        "MS",
        "MS05",
        "MS05 · Upper landing",
        "Looking back past the brick gable and planters toward the square.",
    ),
    (
        "MS",
        "MS06",
        "MS06 · Down William",
        "The William Street shops stand across the road from the edge of Market Square.",
    ),
]


def dimensions(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    if not header.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"):
        raise ValueError(f"Invalid PNG header in {path}")
    return struct.unpack(">II", header[16:])


def publish(name, dest):
    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", name):
        raise ValueError(f"Invalid trial name {name}")
    trial = ROOT / "Saved" / AREA / name
    manifest = json.loads((trial / "inputs.json").read_bytes())
    eyes = [
        json.loads((trial / side / "eyes.json").read_bytes())
        for side in ("before", "after")
    ]
    if eyes[0] != eyes[1] or set(eyes[0]) != set(manifest["views"]):
        raise ValueError("The camera readings differ or a view is missing")
    views = [row for row in VIEWS if row[1] in manifest["views"]]
    unknown = manifest["views"].keys() - {row[1] for row in views}
    if not views or unknown:
        raise ValueError(f"Empty or uncaptioned capture set {unknown}")
    if not {"buildings", "street", "plants"}.issubset(manifest["groups"]):
        raise ValueError(
            "This review covers the combined building, street and planting trial"
        )

    files = [
        Path(side, f"{row[1]}.png") for row in views for side in ("before", "after")
    ]
    sizes = {dimensions(trial / file) for file in files}
    if len(sizes) != 1:
        raise ValueError(f"Mixed capture sizes {sizes}")
    counts = Counter(item["role"] for item in manifest["placements"].values())
    data = {
        "name": name,
        "size": sizes.pop(),
        "groups": GROUPS,
        "views": views,
        "trees": counts["street tree"],
        "plants": counts["low planting"],
        "fixtures": sum(
            counts[key] for key in ("lamp", "pole", "signal", "bin", "rack", "sign")
        ),
        "exteriors": sum(
            k != "Building_2317383" and row["role"] == "exterior"
            for k, row in manifest["placements"].items()
        ),
    }
    page = (
        (HERE / "review.html")
        .read_text(encoding="utf8")
        .replace("/*GALLERY*/", json.dumps(data, ensure_ascii=False))
    )

    # Use a fresh directory so old trials cannot leak into the comparison.
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise FileExistsError(f"Gallery directory is not empty: {dest}")
    for side in ("before", "after"):
        (dest / side).mkdir()
    for file in files:
        if dest.drive == trial.drive:
            os.link(trial / file, dest / file)
        else:
            shutil.copyfile(trial / file, dest / file)
    (dest / "index.html").write_text(page, encoding="utf8")
    print(f"{len(views)} paired views in {dest / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--dest", type=Path, default=ROOT / "docs" / AREA)
    args = parser.parse_args()
    publish(args.name, args.dest)
