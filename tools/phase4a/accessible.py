"""N18 plate artwork. Repaint without running the geometry seed."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reg import Plate, label
from signs import FONT, FONT_SHA256, LIB, ROOT, receipt, save

CONFIG = Path(__file__).with_suffix('.json')
HASHES = CONFIG.with_suffix('.hashes.json')
PNG = LIB / 'T_Fred_Accessible.png'
FILE = LIB / 'Accessible.blend'
SIZE = (512,1024)
PLATES = {
    'Main': Plate((80,12,352,528),.305,.457,.020,()),
    'Upper': Plate((80,560,352,176),.305,.152,.014,(),.105),
    'Lower': Plate((80,760,352,234),.305,.202,.014,(),-.080)
}


def recipe():
    config = json.loads(CONFIG.read_bytes())
    if (set(config) != {'colors','heading'} or set(config['colors']) != {'ground','green','blue'}
            or any(not re.fullmatch('#[0-9a-fA-F]{6}', c) for c in config['colors'].values())
            or not isinstance(config['heading'],list) or len(config['heading']) != 2):
        raise ValueError('Check the two heading lines and colors in accessible.json')
    return config


def check_atlas(path=PNG):
    if Path(path).resolve() != PNG.resolve() or (
            receipt(recipe(),PNG.read_bytes()) != json.loads(HASHES.read_bytes())):
        raise ValueError('Repaint with accessible.py')


def wheelchair(pen, x, y, side, colors):
    """Original drawing on a 100-unit grid, with a clear gap above the wheel."""
    white = colors['ground']
    def xy(a,b):
        return (round(x+a*side/100),round(y+b*side/100))
    def circle(a,b,r):
        pen.ellipse((*xy(a-r,b-r),*xy(a+r,b+r)),fill=white)
    def stroke(points,width):
        pen.line([xy(*pt) for pt in points],fill=white,width=round(side*width/100),joint='curve')
    pen.rectangle((*xy(0,0),*xy(100,100)),fill=colors['blue'])
    pen.arc((*xy(12,36),*xy(66,90)),start=15,end=255,fill=white,width=round(.067*side))
    circle(35,15,8.2)
    stroke([(35,24),(40,52),(64,52),(76,77),(87,72)],8)
    stroke([(38,36),(60,36)],6.5)
    circle(40,52,4)
    circle(64,52,4)


def atlas(config):
    from PIL import Image, ImageDraw, ImageFont, __version__
    if __version__ != '13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError('Use Pillow 13.0.0 and the Oswald revision in signs.md')
    font = ImageFont.truetype(str(FONT),320,layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([520])
    colors = config['colors']
    image = Image.new('RGB',tuple(v*3 for v in SIZE),colors['ground'])
    for key,plate in PLATES.items():
        x,y,w,h = [v*3 for v in plate.rect]
        tile = Image.new('RGB',(w,h),colors['ground'])
        pen = ImageDraw.Draw(tile)
        d = round(w*.026)
        pen.rounded_rectangle((d,d,w-d,h-d),radius=round(.032*w),outline=colors['green'],
                              width=round(.017*w))
        if key == 'Main':
            for i,text in enumerate(config['heading']):
                label(tile,font,colors['green'],text,.5,.218+.158*i,.814,.122,.064)
            side = round(w*.51)
            wheelchair(pen,(w-side)//2,round(h*.486),side,colors)
        image.paste(tile,(x,y))
    return image.resize(SIZE,Image.Resampling.LANCZOS)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--check',action='store_true')
    if not args.parse_args().check:
        cfg = recipe()
        stream = BytesIO()
        atlas(cfg).save(stream,format='PNG')
        data = stream.getvalue()
        save(PNG,data)
        save(HASHES,(json.dumps(receipt(cfg,data),indent=2)+'\n').encode())
    check_atlas()
    print(PNG,hashlib.sha256(PNG.read_bytes()).hexdigest())
