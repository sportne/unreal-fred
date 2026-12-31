"""R16B street and regulatory plate kit. See signs.md for the coordinate convention."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np

FOUR_A = ROOT / "tools/phase4a"
OUT = ROOT / "Saved/R16Traffic/sign"
PNG = OUT / "T_R16_Signs.png"
# Import 4A's lettering routine without shadowing this module or calling its CLI.
_spec = importlib.util.spec_from_file_location("fred4a_names", FOUR_A / "signs.py")
_old = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_old)
SUFFIXES = dict(STREET="ST", AVENUE="AVE", BOULEVARD="BLVD", ROAD="RD", COURT="CT",
                DRIVE="DR", HIGHWAY="HWY", LANE="LN", PARKWAY="PKWY", PLACE="PL",
                SQUARE="SQ", TERRACE="TER", CIRCLE="CIR", STATION="STA", ALLEY="ALY")
BLADE_HEIGHT = 20
FIRST_CENTER = 13
PITCH = 23
SHARED_EXTENSION = 3
RADIUS = 3.2
HALF_DEPTH = .3
SIZES = {"@stop": (76.2, 76.2), "@allway": (45.7, 15.2), "@ped": (107.8, 107.8),
         "@closed": (76.2, 76.2),
         "@yield": (91.4, 79.2), "@down_left": (61, 30.5), "@down_right": (61, 30.5),
         "@oneway_left": (91.5, 30.5), "@oneway_right": (91.5, 30.5),
         **{f"@speed_{n}": (61, 76.2) for n in (25, 35, 45)}}
METAL = "#a6a6a0"
FASTENER = "#6f777a"
RED = "#c21d2b"
INK = "#171b1f"
WHITE = "#f3f2e9"
WARNING = "#d4ee39"
PAD = 8
WIDTH = 4096
HEIGHT = 2048


def legend(key):
    """Preserve the full name. Only a recognized final type becomes smaller."""
    style = "brown" if key.startswith("brown:") else "green"
    text = key.removeprefix(style + ":").upper()
    if (not re.fullmatch(r"[A-Z0-9][A-Z0-9 .'-]*", text) or text != " ".join(text.split())
            or text == "UNNAMED" or " TO " in text):
        raise ValueError(f"Check the street or connector name {key!r}")
    name, _, suffix = text.rpartition(" ")
    suffix = SUFFIXES.get(suffix, suffix)
    if not name or suffix not in SUFFIXES.values():
        name, suffix = text, ""
    return dict(name=name, suffix=suffix, face=style)


def dimensions(key):
    """Plate width and height in cm, excluding hardware."""
    if key.startswith("@"):
        return SIZES[key]
    words = legend(key)
    # Half-height suffix. Round lengths up to the next six-inch stock increment.
    ems = sum(.4 if c in "I1. '" else 1 if c in "MW" else .76 for c in words["name"])
    wanted = ems * 12 + (6 + 4 * len(words["suffix"]) if words["suffix"] else 0)
    return max(91.5, min(183., math.ceil((wanted + 10) / 15.25) * 15.25)), BLADE_HEIGHT


def _shape(key):
    """Clockwise in artwork space, normalized to the bounding rectangle."""
    if key == "@stop":
        a = 1 - 1 / math.sqrt(2)
        return [(a, 0), (1-a, 0), (1, a), (1, 1-a), (1-a, 1), (a, 1), (0, 1-a), (0, a)]
    if key == "@ped":
        return [(.5, 0), (1, .5), (.5, 1), (0, .5)]
    if key == "@yield":
        return [(0, 0), (1, 0), (.5, 1)]
    w, h = dimensions(key)
    radius = 1.8 if key.startswith("@") else .65
    x, y = radius / w, radius / h
    return [(x, 0), (1-x, 0), (1, y), (1, 1-y), (1-x, 1), (x, 1), (0, 1-y), (0, y)]


def _regulatory(key, size, font):
    from PIL import Image, ImageDraw
    w, h = size
    base = WARNING if key.startswith(("@ped", "@down")) else WHITE
    tile = Image.new("RGB", size, base)
    pen = ImageDraw.Draw(tile)

    def xy(x, y):
        return round(x * (w-1)), round(y * (h-1))

    def poly(points, color):
        pen.polygon([xy(x, y) for x, y in points], fill=color)

    def inset(scale, color, center=.5):
        poly([(.5+(x-.5)*scale, center+(y-center)*scale) for x, y in _shape(key)], color)

    def label(text, width, height, y=.5, x=.5, color=INK, track=.065):
        mask = _old.lettering(font, text, round(height*h), track)
        mask = mask.resize((round(width*w), mask.height), Image.Resampling.LANCZOS)
        left, top = xy(x, y)
        left -= mask.width // 2
        top -= mask.height // 2
        tile.paste(color, (left, top, left+mask.width, top+mask.height), mask)

    def rim(color, gap=.035, line=0):
        d = round(gap * min(size))
        pen.rounded_rectangle((d, d, w-1-d, h-1-d), radius=d,
                              fill=None if line else color, outline=color,
                              width=max(1, round(line*min(size))))

    if key == "@stop":
        inset(.935, RED)
        label("STOP", .79, .335, color=WHITE, track=.085)
    elif key == "@closed":
        # Match the GP 4A DoNotEnter plate and its original Oswald weight.
        recipe = json.loads((FOUR_A / "reg_Restrictions.json").read_bytes())
        first, second = recipe["legends"]["DoNotEnter"]
        white = recipe["colors"]["sheet"]
        font = _font(535)
        tile.paste(white, (0, 0, w, h))
        pad = round(w*.026)
        pen.ellipse((pad, pad, w-pad-1, h-pad-1), recipe["colors"]["red"])
        pen.rectangle((.104*w, .420*h, .896*w, .580*h), white)
        label(first, .642, .142, .291, color=white, track=.086)
        label(second, .507, .142, .710, color=white, track=.086)
    elif key == "@allway":
        rim(RED, .05)
        label("ALL WAY", .84, .58, color=WHITE)
    elif key == "@yield":
        inset(.94, RED, 1/3)
        inset(.635, WHITE, 1/3)
        label("YIELD", .355, .105, .294, color=RED)
    elif key.startswith("@speed"):
        rim(INK, .036, .022)
        label("SPEED", .695, .158, .178)
        label("LIMIT", .643, .158, .396)
        label(key[-2:], .627, .368, .719)
    elif key.startswith("@oneway"):
        rim(INK, .044)
        right = key.endswith("right")
        arrow = [(.062,.5), (.305,.098), (.272,.264), (.918,.264),
                 (.918,.736), (.272,.736), (.305,.902)]
        poly([(1-x if right else x, y) for x, y in arrow], WHITE)
        label("ONE WAY", .572, .322, x=.405 if right else .595)
    elif key.startswith("@down"):
        rim(INK, .046, .032)
        arrow = [(.213,.814), (.33,.232), (.364,.421), (.747,.118),
                 (.787,.32), (.404,.623), (.444,.813)]
        poly([(1-x if key.endswith("right") else x, y) for x, y in arrow], INK)
    elif key == "@ped":
        inset(.946, INK)
        inset(.903, WARNING)

        def dot(x, y, radius):
            pen.ellipse((*xy(x-radius, y-radius), *xy(x+radius, y+radius)), fill=INK)

        def stroke(points, thickness):
            pen.line([xy(x,y) for x,y in points], INK, round(w*thickness), joint="curve")
            for x, y in points:
                dot(x, y, thickness/2)

        dot(.454, .259, .046)
        stroke([(.501,.37), (.596,.435), (.60,.515)], .041)
        stroke([(.481,.368), (.433,.449), (.368,.485)], .041)
        stroke([(.512,.515), (.55,.631), (.607,.744)], .057)
        stroke([(.508,.512), (.432,.617), (.393,.744)], .057)
        stroke([(.48,.369), (.515,.51)], .098)
    else:
        raise KeyError(key)
    return tile


def _font(weight):
    from PIL import ImageFont, __version__
    path = _old.FONT if _old.FONT.is_file() else OUT / "Oswald.ttf"
    if __version__ != "13.0.0" or hashlib.sha256(path.read_bytes()).hexdigest() != _old.FONT_SHA256:
        raise ValueError("Use Pillow 13.0.0 and the pinned Oswald revision in signs.md")
    font = ImageFont.truetype(str(path), 320, layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([weight])
    return font


def _layout(keys):
    for density in (4, 3.8, 3.6, 3.4, 3.2, 3, 2.8, 2.6):
        slots = _fit(keys, density)
        if slots is not None:
            return slots
    raise ValueError("Atlas capacity exceeded. Split into multiple sheets.")


def _fit(keys, density):
    # Sort shelves by height, then width. Align padded islands to BC block boundaries.
    sizes = {k: tuple(4*math.ceil(d*density/4) for d in dimensions(k)) for k in keys}
    slots = {}
    x, y, row = 0, 80, 0
    for k in sorted(keys, key=lambda k: (-sizes[k][1], -sizes[k][0], k)):
        w, h = sizes[k]
        if x + w + PAD*2 > WIDTH:
            x, y, row = 0, y + row + PAD*2, 0
        if y + h + PAD*2 > HEIGHT:
            return None
        slots[k] = x + PAD, y + PAD, w, h
        x += w + PAD*2
        row = max(row, h)
    return slots


def _atlas(slots):
    from PIL import Image
    colors = json.loads((FOUR_A / "signs.json").read_bytes())["colors"]
    colors["green"] = "#056344"
    name_font, reg_font = _font(510), _font(550)
    atlas = Image.new("RGB", (WIDTH, HEIGHT), METAL)
    atlas.paste(FASTENER, (80, 0, 160, 80))
    for key, (x, y, w, h) in slots.items():
        size = (w*2, h*2)
        if key.startswith("@"):
            tile = _regulatory(key, size, reg_font)
        else:
            tile = _old.paint(name_font, key, size, legend(key), colors)
        tile = tile.resize((w, h), Image.Resampling.LANCZOS)
        padded = np.pad(np.asarray(tile), ((PAD, PAD), (PAD, PAD), (0, 0)), mode="edge")
        atlas.paste(Image.fromarray(padded), (x-PAD, y-PAD))
    return atlas


def _uv(x, y, slot):
    left, top, width, height = slot
    return (left + x*width) / WIDTH, (top + y*height) / HEIGHT


ALUMINUM = (20, 20, 40, 40)
CLAMP = (100, 20, 40, 40)
RECT = [(0,0), (1,0), (1,1), (0,1)]


def _prism(shape, width, depth, height, front=ALUMINUM, back=ALUMINUM):
    """Front at UE -Y. Screen right is -X on the front, +X on the reverse."""
    top = [((.5-x)*width, -depth/2, (.5-y)*height) for x,y in shape]
    bot = [(x, -y, z) for x,y,z in top]
    faces = []
    for side, points, slot in ((-1, top, front), (1, bot, back)):
        verts = [p + _uv(x if side < 0 else 1-x, y, slot)
                 for p, (x,y) in zip(points, shape)]
        for i in range(1, len(verts)-1):
            faces.append([verts[0], verts[i], verts[i+1]][::side])
    for i in range(len(shape)):
        points = [top[i-1], top[i], bot[i], bot[i-1]]
        quad = [p + _uv(x,y,CLAMP if front == CLAMP else ALUMINUM)
                for p, (x,y) in zip(points, RECT)]
        faces.extend((quad[:3], [quad[0], quad[2], quad[3]]))
    return np.array(faces)


def _mount(width, depth, height, x, y, z):
    block = _prism(RECT, width, depth, height, CLAMP, CLAMP)
    block[:, :, :3] += (x,y,z)
    return block


def blade_post_height(height_cm, traffic):
    """Extend the cap under crossed names. Traffic entries are (key, center_cm)."""
    for key, center in traffic:
        # Looking up, the broad top corners of arrows, YIELD and DO NOT ENTER
        # project higher against a crossing blade than the clipped STOP corners.
        gap = 15 if key == "@stop" else 24
        bottom = center + SIZES[key][1]/2 + gap
        height_cm = max(height_cm, math.ceil(bottom + BLADE_HEIGHT/2 - FIRST_CENTER))
    return height_cm


def post(height_cm):
    """Base at local zero, top of the collar at height_cm, 8 cm buried tail."""
    if not math.isfinite(height_cm) or height_cm <= 5:
        raise ValueError(height_cm)
    parts = []
    ring = [(.5+.5*math.cos(i*math.pi/5), .5+.5*math.sin(i*math.pi/5)) for i in range(10)]
    for bottom, top, radius, metal in ((-8, height_cm-1, RADIUS, ALUMINUM),
                                       (height_cm-3, height_cm, RADIUS+.6, CLAMP)):
        band = _prism(ring, 2*radius, top-bottom, 2*radius, metal, metal)
        band[:, :, 1:3] = band[:, :, [2,1]] * (-1,1) + (0, (top+bottom)*.5)
        parts.append(band)
    return np.concatenate(parts)


def place(kit, key, pole_cm, normal_en, center_cm, *, radius_cm=RADIUS, side=0, extension_cm=0):
    """UE world cm. Center is a height above pole_cm. Normal in east/north.
    Names sit atop the cap (side=0), or project out to the viewer's right
    (side=+1) or left (-1) from an existing vertical host with radius_cm.
    For upper blades, extension_cm lengthens the lower bracket by the extra pitch.
    Regulatory signs always face outward, centered on a pair of rear blocks.
    """
    e, n = normal_en
    length = math.hypot(e,n)
    if (not math.isfinite(length) or length < 1e-8 or not math.isfinite(center_cm)
            or not math.isfinite(radius_cm) or radius_cm < 1 or side not in (-1, 0, 1)
            or np.shape(pole_cm) != (3,) or not np.isfinite(pole_cm).all()):
        raise ValueError((pole_cm, normal_en, center_cm, radius_cm, side))
    width, height = dimensions(key)
    if extension_cm and (extension_cm != SHARED_EXTENSION or side or key.startswith("@")):
        raise ValueError((key, side, extension_cm))
    plate = kit[key].copy()
    if key.startswith("@"):
        if side:
            raise ValueError("Regulatory plate requires a rear bracket")
        plate[:, :, 1] -= radius_cm + 2 + HALF_DEPTH
        stations = [-.31, .31] if height > 35 else [0]
        # Seat both blocks slightly into a round post and the back of the plate.
        mounts = [_mount(6.5, 3.6, 4.5, 0, -radius_cm-.35, t*height) for t in stations]
    elif side:
        # A short vertical channel grabs the blank margin at the end of the blade.
        plate[:, :, 0] -= side * (radius_cm + 4 + width/2)
        mounts = [_mount(7, 2.7, 15, -side*(radius_cm+2), 0, 0)]
    else:
        gap = PITCH + extension_cm - height
        mounts = [_mount(7.2, 3.4, gap+1.2, 0, 0, -height/2-gap/2)]
    result = np.concatenate([plate, *mounts])
    result[:, :, :2] = result[:, :, :2] @ (np.array([[n,e], [-e,n]]) / length)
    result[:, :, 2] += center_cm
    result[:, :, :3] += pole_cm
    return result


def build(names, out=OUT):
    """Stage the sRGB atlas. Repack all geometry whenever the name list changes."""
    keys = set(names)
    if any(key.startswith("@") for key in keys):
        raise ValueError("Pass just street names. Regulatory plates are included.")
    slots = _layout(keys.union(SIZES))
    kit = {}
    for key, slot in slots.items():
        w, h = dimensions(key)
        reverse = ALUMINUM if key.startswith("@") else slot
        kit[key] = _prism(_shape(key), w, 2*HALF_DEPTH, h, slot, reverse)
    atlas = _atlas(slots)
    out.mkdir(exist_ok=True, parents=True)
    path = out / PNG.name
    atlas.save(path)
    receipt = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   size=atlas.size, slots=slots, cm={k: dimensions(k) for k in slots})
    (out / "atlas.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return kit
