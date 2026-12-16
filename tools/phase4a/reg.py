"""Paint regulatory sign sheets independently of Blender. See reg.md."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from typing import NamedTuple

from signs import FONT, FONT_SHA256, LIB, ROOT, lettering, receipt, save


class Plate(NamedTuple):
    rect: tuple  # Permanent atlas island in pixels from top left
    width: float
    height: float
    radius: float
    rails: tuple  # X positions, metres. Empty for separate post bracket.
    center: float = 0  # Local Z relative to shared assembly pivot


SHEETS = {
    'OneWay': ((1024, 512), {
        'OneWayLeft': Plate((152, 8, 720, 240), .915, .305, .022, (-.24, .24)),
        'OneWayRight': Plate((152, 264, 720, 240), .915, .305, .022, (-.24, .24)),
    }),
    'PedYield': ((1024, 512), {
        'PedYieldLeft': Plate((73, 12, 366, 488), .610, .813, .030, (-.24, .24)),
        'PedYieldRight': Plate((585, 12, 366, 488), .610, .813, .030, (-.24, .24)),
    }),
    'Business3': ((512, 1024), {
        'Business3': Plate((8, 16, 496, 646), .510, .664, .023, (0,), .1505),
        'Business3ArrowLeft': Plate((8, 698, 496, 286), .510, .295, .019, (), -.335),
    }),
    'Restrictions': ((1024, 1024), {
        'DoNotEnter': Plate((12, 12, 528, 528), .762, .762, .029, ()),
        'SidewalkNotice': Plate((12, 564, 578, 446), .560, .432, .021, ()),
        'NoBikeSidewalk': Plate((606, 12, 402, 536), .457, .610, .024, ()),
    }),
}


def paths(sheet):
    base = Path(__file__).with_name('reg_' + sheet)
    return (base.with_suffix('.json'), base.with_suffix('.hashes.json'),
            LIB / f'T_Fred_{sheet}.png', LIB / f'{sheet}.blend')


def recipe(sheet):
    cfg = json.loads(paths(sheet)[0].read_bytes())
    counts = {'Business3ArrowLeft': 0, 'SidewalkNotice': 6}
    palette = {'ink', 'sheet'}
    if sheet == 'Restrictions':
        palette.add('red')
    if (set(cfg) != {'colors', 'legends'} or set(cfg['colors']) != palette
            or not all(re.fullmatch('#[a-fA-F0-9]{6}', c) for c in cfg['colors'].values())
            or cfg['legends'].keys() != SHEETS[sheet][1].keys()
            or not all(isinstance(words, list) and len(words) == counts.get(key, 3 if sheet=='PedYield' else 2)
                       for key, words in cfg['legends'].items())):
        raise ValueError(f'Check the colors and legend slots for {sheet}')
    return cfg


def check_atlas(sheet):
    _, hashes, png, _ = paths(sheet)
    if receipt(recipe(sheet), png.read_bytes()) != json.loads(hashes.read_bytes()):
        raise ValueError(f'Repaint {sheet} with reg.py')


def label(tile, font, ink, text, cx, cy, width, height, tracking=.063):
    from PIL import Image
    w, h = tile.size
    mask = lettering(font, text, round(h*height), tracking)
    ratio = w*width/mask.width
    if not .6 < ratio < 2:
        raise ValueError(f'Check the fit of {text!r}')
    mask = mask.resize((round(w*width), mask.height), Image.Resampling.LANCZOS)
    xy = (round(w*cx-mask.width/2), round(h*cy-mask.height/2))
    tile.paste(ink, (*xy, xy[0]+mask.width, xy[1]+mask.height), mask)


def one_way(tile, key, font, words, colors):
    from PIL import ImageDraw
    pen = ImageDraw.Draw(tile)
    w, h = tile.size
    black, white = colors['ink'], colors['sheet']

    gap = round(h*.044)
    pen.rounded_rectangle((gap, gap, w-gap-1, h-gap-1), radius=gap, fill=black)
    points = [(.062,.5), (.305,.098), (.272,.264), (.918,.264),
              (.918,.736), (.272,.736), (.305,.902)]
    if key.endswith('Right'):
        points = [(1-x, y) for x,y in points]
    pen.polygon([(round(x*w), round(y*h)) for x,y in points], fill=white)
    # Mirror the arrow alone. Both legends read from the viewer's left.
    label(tile, font, black, ' '.join(words), .405 if key.endswith('Right') else .595, .5, .572, .322)


def ped_yield(tile, key, font, lines, colors):
    from PIL import ImageDraw
    w,h = tile.size
    ink = colors['ink']
    pen = ImageDraw.Draw(tile)
    gap = round(w*.032)
    pen.rounded_rectangle((gap, gap, w-gap-1, h-gap-1), radius=gap,
                          outline=ink, width=round(w*.014))
    heading = .685 if key.endswith('Right') else .62
    label(tile, font, ink, lines[0], .5, .159, heading, .095, .10)
    label(tile, font, ink, lines[1], .5, .318, .54, .095, .10)
    label(tile, font, ink, lines[2], .5, .852, .80, .089, .083)

    # The pedestrian walks toward the viewer's right on both signs.
    # Coordinates in a square around the figure, with two rows of crosswalk marks.
    def xy(x, y):
        return round(.5*w+x*.0028*h), round((.419+y*.0028)*h)
    def circle(x, y, radius):
        pen.ellipse((*xy(x-radius,y-radius), *xy(x+radius,y+radius)), ink)
    def stroke(points, thickness):
        pen.line([xy(x,y) for x,y in points], ink, round(.0028*h*thickness), joint='curve')
        for x,y in points:
            circle(x, y, thickness/2)
    for row in (87,109):
        for x in (-59,-39,28,48) if row==87 else (-56,-36,-16,4,24,44):
            pen.rectangle((*xy(x,row), *xy(x+13,row+2.6)), ink)
    circle(8, 7, 7)
    stroke([(-2,23),(-20,32),(-20,52)], 7)
    stroke([(4,24),(13,39),(26,46)], 7)
    stroke([(-3,53),(-9,74),(-18,95)], 10)
    stroke([(-4,52),(12,70),(20,95)], 10)
    stroke([(2,25),(-3,42),(-4,52)], 17)


def business(tile, key, font, words, colors):
    from PIL import ImageDraw
    w,h = tile.size
    black, white = colors['ink'], colors['sheet']
    pen = ImageDraw.Draw(tile)
    def point(x,y):
        return round(x*w), round(y*h)
    if key == 'Business3ArrowLeft':
        pen.rounded_rectangle((*point(.155,.065), *point(.845,.935)),
                              radius=round(w*.072), fill=white)
        arrow = [(.232,.50),(.502,.20),(.47,.405),(.735,.405),
                 (.735,.595),(.47,.595),(.502,.80)]
        pen.polygon([point(*p) for p in arrow], black)
        return

    pen.rounded_rectangle((*point(.042,.033), *point(.958,.271)),
                          radius=round(w*.062), fill=white)
    label(tile, font, black, words[0], .50, .152, .804, .133, .121)
    # Rounded shoulder and continuous curved sides tapering to one low point.
    def curve(points,ctrl_a,ctrl_b,end):
        start = points[-1]
        for i in range(1,41):
            t = i/40
            points.append(tuple((1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d
                                for a,b,c,d in zip(start,ctrl_a,ctrl_b,end)))
    left = [(.50,.32), (.199,.32)]
    curve(left,(.08,.32), (.045,.372), (.045,.46))
    left.append((.045,.56))
    curve(left,(.045,.76), (.22,.939), (.50,.979))
    pen.polygon([point(x,y) for x,y in left] + [point(1-x,y) for x,y in reversed(left)], white)
    # A hand-drawn open 3 with diagonal terminals, as on the WP03 shield.
    if words[1] != '3':
        raise ValueError('Business3 uses the route 3 artwork')
    digit = [(.363,.545)]
    curve(digit, (.414,.441), (.621,.457), (.621,.559))
    curve(digit, (.621,.589), (.611,.606), (.578,.629))
    curve(digit, (.624,.649), (.638,.675), (.638,.712))
    curve(digit, (.638,.829), (.410,.849), (.353,.740))
    digit.append((.408,.717))
    curve(digit, (.447,.787), (.578,.775), (.578,.710))
    curve(digit, (.578,.674), (.537,.655), (.50,.655))
    digit.extend([(.471,.655), (.471,.61), (.50,.61)])
    curve(digit, (.538,.61), (.562,.591), (.562,.559))
    curve(digit, (.562,.505), (.452,.499), (.414,.568))
    pen.polygon([point(*p) for p in digit], black)


def restriction(tile, key, font, words, colors):
    from PIL import ImageDraw
    pen = ImageDraw.Draw(tile)
    w,h = tile.size
    black, white, red = (colors[key] for key in ('ink','sheet','red'))
    if key == 'DoNotEnter':
        pad = round(w*.026)
        pen.ellipse((pad,pad,w-pad-1,h-pad-1), red)
        pen.rectangle((.104*w,.420*h,.896*w,.580*h), white)
        label(tile,font,white,words[0],.5,.291,.642,.142,.086)
        label(tile,font,white,words[1],.5,.710,.507,.142,.086)
        return
    gap = round(w*.034)
    pen.rounded_rectangle((gap,gap,w-gap-1,h-gap-1), radius=round(.025*w),
                          outline=black, width=round(.014*w))
    if key == 'SidewalkNotice':
        for i,(text,width) in enumerate(zip(words,[.612,.218,.852,.142,.595,.720])):
            label(tile,font,black,text,.5,.151+i*.1396,width,.091,.09)
        return
    label(tile,font,black,words[0],.5,.665,.155,.070,.088)
    label(tile,font,black,words[1],.5,.786,.661,.077,.088)

    # A diamond-frame bicycle. Use physical aspect for the wheels and red ring.
    def point(x,y):
        return round(w*(.5+x)), round(h*.353+w*y)
    def stroke(points,width,color=black):
        pen.line([point(x,y) for x,y in points], color, round(width*w), joint='curve')
    for hub in (-.136,.136):
        pen.ellipse((*point(hub-.088,-.058), *point(hub+.088,.118)),
                    outline=black, width=round(.015*w))
    crank = (-.028,.03)
    stroke([(-.136,.03),(-.062,-.086),(.092,-.094),crank,(-.136,.03)], .016)
    stroke([crank,(-.071,-.118)],.016)
    stroke([(-.106,-.12),(-.039,-.12)],.023)
    stroke([(.136,.03),(.077,-.13),(.121,-.153)],.017)
    pen.ellipse((*point(-.046,.012),*point(-.010,.048)),black)
    stroke([crank,(-.009,.059),(.016,.059)],.011)
    pen.ellipse((*point(-.314,-.314),*point(.314,.314)), outline=red,width=round(.043*w))
    stroke([(-.21,-.21),(.21,.21)],.047,red)


def atlas(sheet, cfg):
    from PIL import Image, ImageFont, __version__
    if __version__ != '13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError('Use Pillow 13.0.0 and the Oswald revision in signs.md')
    font = ImageFont.truetype(str(FONT), 320, layout_engine=ImageFont.Layout.BASIC)
    paint, weight = {'OneWay': (one_way,565), 'PedYield': (ped_yield,445),
                     'Business3': (business,435), 'Restrictions': (restriction,535)}[sheet]
    font.set_variation_by_axes([weight])
    (w,h), plates = SHEETS[sheet]
    # Continue each rim color into the mip gutters.
    rim = cfg['colors']['ink' if sheet=='Business3' else 'sheet']
    result = Image.new('RGB', (w*3,h*3), rim)
    for key, plate in plates.items():
        x, y, tw, th = plate.rect
        tile = Image.new('RGB', (tw*3, th*3), rim)
        paint(tile, key, font, cfg['legends'][key], cfg['colors'])
        result.paste(tile, (x*3, y*3))
    return result.resize((w,h), Image.Resampling.LANCZOS)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheet', choices=SHEETS)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    _, hashes, png, _ = paths(args.sheet)
    if not args.check:
        config = recipe(args.sheet)
        stream = BytesIO()
        atlas(args.sheet, config).save(stream, format='PNG')
        data = stream.getvalue()
        save(png, data)
        save(hashes, (json.dumps(receipt(config, data), indent=2)+'\n').encode())
    check_atlas(args.sheet)
    print(png, hashlib.sha256(png.read_bytes()).hexdigest())
