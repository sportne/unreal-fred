"""Repaint N06 without editing Blender geometry. See parking.md."""
from io import BytesIO
from pathlib import Path
import argparse
import hashlib
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reg import Plate, label
from signs import ROOT, LIB, FONT, FONT_SHA256, receipt, save

CONFIG = Path(__file__).with_suffix('.json')
HASHES = CONFIG.with_suffix('.hashes.json')
PNG = LIB / 'T_Fred_Parking.png'
FILE = LIB / 'Parking.blend'
SIZE = (1024, 512)
PLATES = {
    'ParkingRight': Plate((8,24,464,464), .610, .610, .032, (-.24,.24)),
    'ParkingLeft': Plate((488,24,224,224), .381, .381, .012, (), .1935),
    'ArrowLeft': Plate((488,264,224,224), .381, .381, .012, (), -.1935),
    'ParkingTwoHour': Plate((724,37,292,438), .305, .457, .020, ()),
}


def recipe():
    cfg = json.loads(CONFIG.read_bytes())
    if (set(cfg) != {'colors', 'legends'} or set(cfg['colors']) != {'sheet','green','blue','cream'}
            or not all(re.fullmatch('#[a-fA-F0-9]{6}', c) for c in cfg['colors'].values())
            or set(cfg['legends']) != {'ParkingRight','ParkingLeft','ParkingTwoHour'}
            or not isinstance(cfg['legends']['ParkingTwoHour'], list)
            or len(cfg['legends']['ParkingTwoHour']) != 3):
        raise ValueError('Check the fixed slots and colors in parking.json')
    return cfg


def check_atlas(path=PNG):
    if Path(path).resolve() != PNG.resolve() or (
            receipt(recipe(), PNG.read_bytes()) != json.loads(HASHES.read_bytes())):
        raise ValueError('Repaint the parking atlas with parking.py')


def paint(tile, key, font, cfg):
    from PIL import ImageDraw
    w,h = tile.size
    colors, words = cfg['colors'], cfg['legends']
    blue,green,cream = (colors[k] for k in ('blue','green','cream'))
    draw = ImageDraw.Draw(tile)
    def xy(x,y):
        return round(w*x), round(h*y)
    def arrow(x,y,s,ink):
        outline = [(-1,-.23),(.19,-.23),(.04,-.72),(1,0),
                   (.04,.72),(.19,.23),(-1,.23)]
        draw.polygon([xy(x+a*s,y+b*abs(s)) for a,b in outline], ink)
    def frame():
        draw.rounded_rectangle((*xy(.036,.036),*xy(.964,.964)), radius=round(.035*w),
                               outline=green, width=round(.017*w))
    if key == 'ParkingRight':
        # Large geometric P shares its baseline with the small ARKING.
        frame()
        draw.rounded_rectangle((*xy(.119,.156),*xy(.548,.561)),radius=round(w*.123),fill=green)
        draw.rectangle((*xy(.119,.156),*xy(.255,.824)),fill=green)
        draw.rounded_rectangle((*xy(.220,.262),*xy(.466,.459)),radius=round(w*.066),fill=colors['sheet'])
        draw.rectangle((*xy(.219,.262),*xy(.34,.459)),fill=colors['sheet'])
        draw.rectangle((*xy(.219,.558),*xy(.256,.826)),fill=colors['sheet'])
        arrow(.741,.416,.160,green)
        label(tile,font,green,words[key],.571,.764,.585,.120,.086)
    elif key == 'ParkingLeft':
        draw.ellipse((*xy(.108,.108),*xy(.892,.892)),fill=blue)
        label(tile,font,cream,words[key],.51,.5,.287,.455)
    elif key == 'ArrowLeft':
        arrow(.5,.5,-.271,cream)
    else:
        frame()
        digit,unit,notice = words[key]
        draw.rounded_rectangle((*xy(.102,.21),*xy(.439,.552)),radius=round(w*.014),fill=green)
        label(tile,font,colors['sheet'],digit,.270,.381,.218,.266)
        label(tile,font,green,unit,.682,.381,.406,.148)
        label(tile,font,green,notice,.50,.695,.786,.139)


def atlas(cfg):
    from PIL import Image, ImageFont, __version__
    if __version__ != '13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError('Use Pillow 13.0.0 and the Oswald revision in signs.md')
    font = ImageFont.truetype(str(FONT),320,layout_engine=ImageFont.Layout.BASIC)
    result = Image.new('RGB', tuple(v*3 for v in SIZE),cfg['colors']['sheet'])
    for key,plate in PLATES.items():
        x,y,w,h = (v*3 for v in plate.rect)
        rim = {'ParkingLeft':'cream', 'ArrowLeft':'blue'}.get(key,'sheet')
        color = cfg['colors'][rim]
        result.paste(color,(x-18,y-18,x+w+18,y+h+18))
        tile = Image.new('RGB',(w,h),color)
        font.set_variation_by_axes([620 if key=='ParkingLeft' else 500])
        paint(tile,key,font,cfg)
        result.paste(tile,(x,y))
    return result.resize(SIZE,Image.Resampling.LANCZOS)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    if not parser.parse_args().check:
        config = recipe()
        stream = BytesIO()
        atlas(config).save(stream,format='PNG')
        data = stream.getvalue()
        save(PNG,data)
        save(HASHES,(json.dumps(receipt(config,data),indent=2)+'\n').encode())
    check_atlas()
    print(PNG,hashlib.sha256(PNG.read_bytes()).hexdigest())
