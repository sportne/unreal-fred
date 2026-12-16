"""N01 name painting, independent of the Blender geometry. See signs.md."""
import argparse
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import re
from typing import NamedTuple


ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'Art/Library/Streetscape'
PNG = LIB / 'T_Fred_StreetNames.png'
TRIAL = ROOT / 'Saved/phase4a1/signs/trial'
FONT = ROOT / 'Saved/phase3l/type/oswald/Oswald[wght].ttf'
FONT_SHA256 = '5b38c246e255a12f5712d640d56bcced0472466fc68983d2d0410ec0457c2817'
SIDE = 2048
# Permanent UV slots. (left, top, width, height) in 2x artwork pixels, then physical
# width and height in metres. Keep these stable even if the wording changes.
PLATES = {
    'William': ((32, 16, 1152, 224), .915, .18),
    'Caroline': ((32, 272, 1264, 224), 1.015, .18),
    'George': ((32, 528, 1152, 224), .915, .18),
    'PrincessAnne': ((32, 784, 1152, 224), .915, .18),
    'District': ((32, 1040, 1152, 112), .915, .09),
    'WilliamOverhead': ((32, 1184, 1392, 416), 1.525, .457),
    'PrincessAnneOverhead': ((32, 1616, 1392, 416), 1.525, .457),
}


class Sheet(NamedTuple):
    config: Path
    receipt: Path
    png: Path
    scene: Path


def sheet_files(key='', trial=False):
    if key and (not re.fullmatch('[A-Z][a-zA-Z0-9]{0,23}', key)
                or key.lower().endswith('overhead')
                or key.lower() in {k.lower() for k in PLATES}):
        raise ValueError(f'Use a new short street ID such as Hanover, got {key!r}')
    suffix = '_' + key if key else ''
    recipes = TRIAL if trial else Path(__file__).resolve().parent
    art = TRIAL if trial else LIB
    return Sheet(recipes / f'signs{suffix}.json', recipes / f'signs{suffix}.hashes.json',
                 art / f'T_Fred_StreetNames{suffix}.png', art / f'StreetNames{suffix}.blend')


def slots(key):
    # A companion retains both William UV islands without repacking the base.
    if not key:
        return PLATES
    return {key + tail: PLATES['William' + tail] for tail in ('', 'Overhead')}


def validate(config, key):
    required = {k.removesuffix('Overhead') for k in slots(key)}
    if set(config) != {'colors', 'legends'} or set(config['legends']) != required:
        raise ValueError(f'Expected colors and exactly these legends: {sorted(required)}')
    colors = config['colors']
    if not {'letters', 'border'} <= colors.keys() or any(
            not re.fullmatch('#[0-9a-fA-F]{6}', color) for color in colors.values()):
        raise ValueError('Expected sRGB hex colors including letters and border')
    for name, value in config['legends'].items():
        if (set(value) != {'name', 'suffix', 'face'} or value['face'] not in colors
                or not all(isinstance(text, str) for text in value.values())):
            raise ValueError(f'Check name, suffix and face of {name}')


def receipt(config, data):
    # Hash JSON values, independent of Git line-ending conversions.
    canonical = json.dumps(config, sort_keys=True, separators=(',', ':')).encode()
    return dict(recipe_sha256=hashlib.sha256(canonical).hexdigest(),
                png_sha256=hashlib.sha256(data).hexdigest())


def check_atlas(path):
    """Fail closed on stale recipes or altered sheets. No Pillow in Blender or UE."""
    path = Path(path).resolve()
    match = re.fullmatch(r'T_Fred_StreetNames(?:_([A-Za-z0-9]+))?\.png', path.name)
    if not match:
        raise ValueError(f'Unknown street atlas {path}')
    key = match[1] or ''
    files = sheet_files(key, path.parent == TRIAL.resolve())
    if path != files.png.resolve():
        raise ValueError(f'Unexpected atlas path {path}')
    config = json.loads(files.config.read_bytes())
    validate(config, key)
    if json.loads(files.receipt.read_bytes()) != receipt(config, path.read_bytes()):
        raise ValueError(f'Stale {path.name}. Repaint from {files.config.name} with signs.py')


def components(blade, width=None, tab=False, trial=False):
    """Placement fields at the shared center pivot. Width in metres."""
    plates = PLATES
    if blade not in PLATES:
        key = blade.removesuffix('Overhead')
        if not key or not sheet_files(key, trial).scene.is_file():
            raise ValueError(f'Unknown street blade {blade}')
        plates = {**PLATES, **slots(key)}
    if blade == 'District':
        raise ValueError('Select a main blade for the optional sub-plate')
    if tab and blade.endswith('Overhead'):
        raise ValueError('The blue sub-plate fits local blades only')
    if width is None:
        width = plates[blade][1]
    if not (math.isfinite(width) and width > 0):
        raise ValueError('Expected a positive width in metres')
    return [dict(mesh='SM_Fred_Street' + key, scale=[width/plates[key][1], 1, 1])
            for key in ([blade, 'District'] if tab else [blade])]


def lettering(font, text, height, tracking):
    """Track by ink extents so Oswald's tight lowercase bearings don't matter."""
    from PIL import Image, ImageDraw
    if not text or text != text.strip() or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .'-" for c in text):
        raise ValueError(f'Use uppercase street lettering, got {text!r}')
    x = 0
    mask = Image.new('L', (font.size * len(text), font.size * 2))
    pen = ImageDraw.Draw(mask)
    for c in text:
        if c == ' ':
            x += font.size * .26
            continue
        glyph = font.getmask(c).getbbox()
        pen.text((round(x) - glyph[0], 0), c, font=font, fill=255)
        x += glyph[2] - glyph[0] + tracking * font.size
    mask = mask.crop(mask.getbbox())
    return mask.resize((round(height * mask.width / mask.height), height), Image.Resampling.LANCZOS)


def paint(font, key, size, legend, colors):
    from PIL import Image, ImageDraw
    overhead = key.endswith('Overhead')
    tab = key == 'District'
    w, h = size
    face = colors[legend['face']]
    # Thick white perimeter on the large overhead plates, fine horizontal
    # rules on the local extrusions. The blue rider has a lower rule only.
    tile = Image.new('RGB', size, colors['border'])
    pen = ImageDraw.Draw(tile)
    if overhead:
        pen.rounded_rectangle((18, 18, w-19, h-19), radius=12, fill=face)
    else:
        pen.rectangle((0, 0 if tab else 7, w-1, h-8), fill=face)
    cap = round(h * (.47 if overhead else .55 if tab else .68))
    name = lettering(font, legend['name'], cap, .135 if tab else .092)
    gap = round(cap * .58)
    pieces = [(name, (h-cap)//2)]
    if legend['suffix']:
        suffix = lettering(font, legend['suffix'], round(cap * .52), .05)
        pieces.append((suffix, (h-cap)//2 if overhead else (h+cap)//2-suffix.height))
    total = sum(a.width for a, y in pieces) + gap * (len(pieces)-1)
    scale = min(1, w * (.84 if overhead else .81) / total)
    if scale < .58:
        raise ValueError(f'{key} needs an abbreviation or wider artwork')
    x = (w-round(total*scale))//2
    for mask, top in pieces:
        mask = mask.resize((round(mask.width*scale), mask.height), Image.Resampling.LANCZOS)
        tile.paste(colors['letters'], (x, top, x+mask.width, top+mask.height), mask)
        x += mask.width + round(gap*scale)
    return tile


def atlas(config, sheet=''):
    validate(config, sheet)
    from PIL import Image, ImageFont, __version__
    if __version__ != '13.0.0':
        raise ValueError('Use Pillow 13.0.0 for reproducible type')
    if hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError('Check the Oswald revision against signs.md')
    font = ImageFont.truetype(str(FONT), 320, layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([490])
    # Unused area doubles as the dull aluminum return swatch.
    result = Image.new('RGB', (SIDE, SIDE), '#a6a6a0')
    for key, ((x, y, w, h), _, _) in slots(sheet).items():
        legend = config['legends'][key.removesuffix('Overhead')]
        tile = paint(font, key, (w, h), legend, config['colors'])
        # Pad each tile by copying its edge, including the corners for mips.
        for box, left, width in [((0, 0, 1, h), 0, 8), ((w-1, 0, w, h), w+8, 8)]:
            result.paste(tile.crop(box).resize((width, h)), (x-8+left, y))
        result.paste(tile, (x, y))
        for row, top in [(y, y-8), (y+h-1, y+h)]:
            result.paste(result.crop((x-8, row, x+w+8, row+1)).resize((w+16, 8)), (x-8, top))
    return result.resize((SIDE//2, SIDE//2), Image.Resampling.LANCZOS)


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists() or path.read_bytes() != data:
        tmp = path.with_suffix(path.suffix + '.new')
        tmp.write_bytes(data)
        tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--trial', action='store_true', help='Isolate companion output under Saved')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--sheet', help='Repaint a companion street atlas')
    mode.add_argument('--add', help='Start a new companion street with a unique ID')
    parser.add_argument('--name', help='Printed name for --add, e.g. HANOVER')
    parser.add_argument('--suffix', help='Printed suffix for --add, default ST')
    mode.add_argument('--parts',
                        help='Print placement components and leave the atlas untouched')
    parser.add_argument('--width', type=float, help='Blade width in metres for --parts')
    parser.add_argument('--tab', action='store_true', help='Add the local blue sub-plate with --parts')
    args = parser.parse_args()
    if args.config and not args.out:
        parser.error('--config requires an explicit --out for a private test')
    if args.out and (args.out.suffix.lower() != '.png' or args.out.resolve().is_relative_to(LIB.resolve())):
        parser.error('Choose a test PNG outside the asset library')
    if not args.add and (args.name is not None or args.suffix is not None):
        parser.error('--name and --suffix require --add')
    if args.parts:
        if args.out:
            parser.error('--parts does not write a PNG')
        print(json.dumps(components(args.parts, args.width, args.tab, args.trial), indent=2))
        return
    if args.width is not None or args.tab:
        parser.error('--width and --tab require --parts')
    key = args.add or args.sheet or ''
    files = sheet_files(key, args.trial)
    if args.add is not None:
        if not args.add or not args.name or args.out or any(p.exists() for p in files):
            parser.error('--add needs a new ID, a --name and no existing output files')
        colors = json.loads(sheet_files().config.read_bytes())['colors']
        legend = dict(name=args.name, suffix='ST' if args.suffix is None else args.suffix,
                      face='brown')
        config = dict(colors=colors, legends={key:legend})
    else:
        config = json.loads((args.config or files.config).read_bytes())
    stream = BytesIO()
    atlas(config, key).save(stream, format='PNG')
    data = stream.getvalue()
    if args.add:
        save(files.config, (json.dumps(config, indent=2) + '\n').encode())
    save(args.out or files.png, data)
    if not args.out:
        save(files.receipt, (json.dumps(receipt(config, data), indent=2) + '\n').encode())
        check_atlas(files.png)
    print(args.out or files.png, hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
