"""Explicit R16 texture and material allowlist shared by the offline and UE scripts."""

from hashlib import sha256
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/R16/surface"
DEST = "/Game/World/Regional/StreetFinish"
STREETS = "/Game/MarketSquare/Streets"
EXTERIORS = "/Game/MarketSquare/Exteriors_3L1"
CAROLINE = "/Game/Fredericksburg/Library/Masonry/CarolineBrick"
DETAIL = "/Game/MarketSquare/Detail"
PLAZA = "/Game/MarketSquare/StreetLife"
HALL = "/Game/Fredericksburg/Buildings/OldTownHall"
SIZE = 1024


class Tile(NamedTuple):
    # Millimetres per repeat. Gain multiplies the PNG's linear alpha in UE.
    source: str
    width: int
    height: int
    seed: int
    gain: float = 1.
    normal_key: str = ""


TILES = {
    "Asphalt": Tile("MarketSquare/3M/Surfaces/T_Asphalt", 4000, 4000, 1601, 1.72),
    "Slab": Tile("MarketSquare/3M4/Surfaces/T_Slab", 4500, 3500, 1602, 1.74),
    "Formed": Tile("MarketSquare/3M4/Surfaces/T_Formed", 1500, 1500, 1603, 1.72),
    "Limestone": Tile("MarketSquare/3L/Surfaces/T_Stone", 1600, 1600, 1604, 1.72),
    "BrickField": Tile("Phase3B/T_BrickField", 2532, 2448, 1605),
    "Paver": Tile("MarketSquare/Surfaces/T_MS_Brick", 2400, 1920, 1606),
    # The plaza and sidewalk versions of running bond share relief but differ in pigment.
    "Seat": Tile("MarketSquare/3I/Surfaces/T_MS_Brick", 2400, 1920, 1606, 1., "Paver"),
    "Panel": Tile("MarketSquare/3I/Surfaces/T_MS_Panel", 2610, 2610, 1607),
    "Cobble": Tile("MarketSquare/3I/Surfaces/T_MS_Cobble", 2790, 2790, 1608),
    "Step": Tile("MarketSquare/3I/Surfaces/T_MS_Stone", 3600, 2480, 1609),
    "Walk": Tile("MarketSquare/3I/Surfaces/T_MS_Walk", 4000, 4000, 1610),
    "Slate": Tile("OldTownHall/T_OTH_SlateField", 2880, 2880, 1611),
    "HallBrick": Tile("OldTownHall/T_OTH_Brick", 2640, 2520, 1612),
    "Flemish": Tile("OldTownHall/T_OTH_Flemish", 2640, 2520, 1613),
}


def inputs(key):
    return tuple(ROOT / "Art" / (TILES[key].source + "_" + ch + ".png") for ch in "CN")


def textures(key):
    return DEST + "/T_R16_" + key + "_C", DEST + "/T_R16_" + (TILES[key].normal_key or key) + "_N"


def filename(asset):
    return OUT / (asset.split("/")[-1] + ".png")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


# Material / instance -> tile key and the pre-R16 texture prefix.
BINDINGS = {
    STREETS + "/MI_3M_Asphalt": ("Asphalt", STREETS + "/T_Asphalt"),
    STREETS + "/3M4/MI_3M_SiteSlab": ("Slab", STREETS + "/3M4/T_Slab"),
    STREETS + "/3M4/MI_3M_Concrete": ("Formed", STREETS + "/3M4/T_Formed"),
    **{EXTERIORS + "/MI_3L_" + k: ("Limestone", EXTERIORS + "/T_Stone")
       for k in ("Stone", "Limestone", "pale")},
    CAROLINE + "/M_BrickField": ("BrickField", CAROLINE + "/T_BrickField"),
    EXTERIORS + "/M_3L_PaintedBrick": ("BrickField", CAROLINE + "/T_BrickField"),
    DETAIL + "/M_MS_Brick": ("Paver", DETAIL + "/T_MS_Brick"),
    **{PLAZA + "/M_MS_" + src: (key, PLAZA + "/T_MS_" + src)
       for src, key in (("Brick", "Seat"), ("Panel", "Panel"), ("Cobble", "Cobble"),
                        ("Stone", "Step"), ("Walk", "Walk"))},
    **{HALL + "/M_OTH_" + src: (key, HALL + "/T_OTH_" + src)
       for src, key in (("SlateField", "Slate"), ("Brick", "HallBrick"), ("Flemish", "Flemish"))},
}


def original(material):
    _, prefix = BINDINGS[material]
    return prefix + "_C", prefix.replace(PLAZA, DETAIL) + "_N"


def manifest():
    return dict(
        sources={path.relative_to(ROOT).as_posix(): digest(path) for k in TILES for path in inputs(k)},
        textures={asset: digest(filename(asset)) for k in TILES for asset in textures(k)},
        materials={path: list(textures(k)) for path, (k, _) in BINDINGS.items()},
    )
