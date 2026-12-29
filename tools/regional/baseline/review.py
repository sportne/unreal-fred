"""Build the local Fredericksburg comparison from matched game captures.

Run python -B tools/regional/baseline/review.py after all four passes.
The gallery is portable as a folder. Requires Pillow and FFmpeg with libwebp.
Use --png for exact capture files without FFmpeg.
"""

import argparse
import io
import json
import math
import shutil
import subprocess
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
AREA = Path("regional-rollout/Baseline")
SOURCE = ROOT / "Saved" / AREA
DEST = ROOT / "docs" / AREA

# Camera batches divide downtown by capture order, not block boundaries.
GROUPS = {
    "Region": ("Region", None),
    "Homes": ("Homes", "Region"),
    "Block1": ("Downtown", "Houses"),
    "Block2": ("Downtown", "Houses"),
    "Block3": ("Downtown", "Houses"),
    "Square": ("Market Square", None),
}

TITLES = {
    "Skyline": "The Fredericksburg skyline",
    "Passage": "Looking south over downtown",
    "Rapids": "Across the Rappahannock",
    "Span": "Downtown from the river",
    "Wood": "Woods northwest of downtown",
    "WoodHigh": "Above the tree line",
    "West": "West of downtown",
    "Boundary": "Looking northwest at street level",
    "CutNorth": "The north side streets",
    "CutWestHigh": "Above the western streets",
    "CutSouthHigh": "Above the southern streets",
    "C314CornerWalk": "At the curb",
    "C320GradeWalk": "Along the sloped sidewalk",
    "LeeWalk": "Walking Lee Avenue",
    "LeeLength": "Along the Lee Avenue row",
    "Across": "Above Caroline Street",
    "William": "Down William Street",
    "Bank": "The bank at Princess Anne",
    "WilliamShops": "William Street storefronts",
    "Shop": "At the shop window",
    "WilliamCorner": "William at Caroline",
    "Princess": "Along Princess Anne Street",
    "Spire": "The Baptist steeple",
    "Baptist": "The church entrance",
    "Amelia": "Amelia at Princess Anne",
    "Garden": "The Amelia Street garden",
    "GardenGate": "Inside the garden gate",
    "GardenHigh": "Above the garden",
    "Annex": "The theater on Caroline",
    "CarolineWest": "West side of Caroline",
    "Caroline": "Caroline toward Amelia",
    "Cupola": "Below the cupola",
    "Gables": "The Caroline roofline",
    "Turret": "The corner turret",
    "CornerNorth": "Amelia at Caroline",
    "SophiaNorth": "Sophia toward William",
    "LotHigh": "Parking off Sophia",
    "Lawn": "Behind the Caroline shops",
    "Bridge": "William from Sophia",
    "WilliamEast": "William toward Sophia",
    "Exchange": "Across William Street",
    "RiverRow": "Caroline toward William",
    "Terrace": "The Caroline terrace",
    "Pharmacy": "Caroline at George",
    "George": "George toward Sophia",
    "Blossom": "George from Sophia",
    "Sophia": "Sophia from George",
    "Wharf": "The Sophia garages",
    "RiverHigh": "Above Sophia Street",
    "MS01": "MS01 · Caroline Street",
    "MS02": "MS02 · The alley",
    "MS03": "MS03 · Old Town Hall",
    "MS04": "MS04 · The upper steps",
    "MS05": "MS05 · The upper landing",
    "MS06": "MS06 · Down William Street",
}

# A short route from the river to the neighborhoods and back to the square.
HIGHLIGHTS = {
    "Skyline": "Follow the rooftops from the church steeple to Chatham Bridge, then look across the river.",
    "Rapids": "Look along the banks of the Rappahannock toward downtown.",
    "West": "Compare the tree cover and the streets between the blocks.",
    "LeeWalk": "Start at sidewalk height on Lee Avenue and follow the houses down the street.",
    "Wolfe_2316788": "Look at the roofline and the depth of the openings from the street.",
    "Arc_2312715": "Compare the front of the house with its neighbors on Washington Avenue.",
    "WilliamShops": "On William Street, the storefronts step downhill toward Caroline.",
    "Baptist": "Look up from the church doors to the tall windows on Princess Anne Street.",
    "Turret": "A corner tower marks the turn from Caroline onto Amelia.",
    "Pharmacy": "Follow the awnings around the corner onto George Street.",
    "RiverHigh": "Trace William Street uphill from Sophia through the three downtown blocks.",
    "MS03": "Old Town Hall anchors the original square, preserved through all three updates.",
}


def read(path):
    return json.loads(path.read_bytes())


def check_pose(key, pose, eye):
    # The camera sits 64 cm above the capsule center in L_RegionalStream.
    x, y, z, pitch, yaw, roll = map(float, pose.split())
    if (len(eye) != 7 or not all(map(math.isfinite, eye))
            or math.dist([x, y, z + 64], eye[:3]) > 0.1
            or any(abs(math.remainder(a - b, 360)) > 0.01
                   for a, b in zip((pitch, yaw, roll), eye[3:6]))
            or abs(eye[6] - 78) > 0.01):
        raise ValueError(f"Unexpected camera pose at {key}: {eye}")


def collect(source):
    groups = read(source / "groups.json")
    titles = TITLES | read(source / "names.json")
    if groups.keys() != GROUPS.keys():
        raise ValueError(f"Unexpected camera groups {groups.keys()}")
    views, files = {}, []
    for group, (section, extra) in GROUPS.items():
        poses = groups[group]
        for key in poses:
            if key in views or key not in titles or not key.isidentifier():
                raise ValueError(f"Duplicate or unrecognized view {key}")
        runs = ["Before", "Final"] + ([extra] if extra else [])
        before = None
        for run in runs:
            folder = Path(run, group)
            eyes = read(source / "shots" / folder / "eyes.json")
            if run == "Before":
                before = eyes
            if eyes.keys() != poses.keys() or eyes != before:
                raise ValueError(f"Missing or mismatched camera readings in {folder}")
            for key in poses:
                path = folder / f"{key}.png"
                with Image.open(source / "shots" / path) as shot:
                    if shot.format != "PNG" or shot.size != (1280, 720):
                        raise ValueError(f"Expected a 1280 × 720 PNG at {path}")
                    shot.verify()
                files.append(path)
        for key, pose in poses.items():
            check_pose(key, pose, before[key])
            views[key] = dict(key=key, section=section, group=group, title=titles[key], extra=extra)
    if len(views) != 67 or views.keys() != titles.keys() or not HIGHLIGHTS.keys() <= views.keys():
        raise ValueError("Expected all 67 named views, including the highlights")
    return list(views.values()), files


def webp(ffmpeg, path):
    result = subprocess.run(
        [ffmpeg, "-nostdin", "-v", "error", "-i", str(path), "-frames:v", "1",
         "-c:v", "libwebp", "-pix_fmt", "bgra", "-quality", "95",
         "-compression_level", "4", "-f", "webp", "pipe:1"],
        stdout=subprocess.PIPE, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    with Image.open(io.BytesIO(result.stdout)) as shot:
        if shot.format != "WEBP" or shot.size != (1280, 720):
            raise ValueError(f"Unexpected WebP output for {path}")
        shot.load()
    return result.stdout


def publish(source, dest, png):
    ffmpeg = shutil.which("ffmpeg")
    if not png and not ffmpeg:
        raise FileNotFoundError("Install FFmpeg with libwebp or use --png")
    views, files = collect(source)
    data = dict(views=views, highlights=HIGHLIGHTS, ext="png" if png else "webp")
    payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    page = (HERE / "review.html").read_text(encoding="utf8").replace("/*GALLERY*/", payload)
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise FileExistsError(f"Use an empty gallery directory: {dest}")
    for path in files:
        original = source / "shots" / path
        target = (dest / path).with_suffix("." + data["ext"])
        target.parent.mkdir(parents=True, exist_ok=True)
        if png:
            shutil.copyfile(original, target)
        else:
            target.write_bytes(webp(ffmpeg, original))
    (dest / "index.html").write_text(page, encoding="utf8")
    print(f"{len(views)} matched views from {len(files)} captures in {dest / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=DEST, help="Empty output folder")
    parser.add_argument("--png", action="store_true", help="Copy original PNGs instead of exporting WebP")
    args = parser.parse_args()
    publish(SOURCE, args.dest, args.png)
