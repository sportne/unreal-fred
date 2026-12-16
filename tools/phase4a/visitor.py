"""N22 • visitor information board. See visitor.md for references.

Paint using --paint with Pillow 13.0.0 and Oswald per signs.md.
Use --check for the standard-library artwork guard.
"""
import argparse
import hashlib
from io import BytesIO
import json
import re

from signs import FONT, FONT_SHA256, LIB, ROOT, receipt, save

FILE = LIB/'Visitor.blend'
PNG = LIB/'T_Fred_Visitor.png'
CONFIG = ROOT/'tools/phase4a/visitor.json'
HASHES = CONFIG.with_suffix('.hashes.json')
WIDTH, HEIGHT = 6.70, 2.30
COLORS = ('blue','night','river','sky','cream','white','brick','gold')


def recipe():
    cfg = json.loads(CONFIG.read_bytes())
    if (set(cfg) != {'heading','colors'} or set(cfg['colors']) != set(COLORS)
            or not all(re.fullmatch('#[a-fA-F0-9]{6}',s) for s in cfg['colors'].values())
            or not isinstance(cfg['heading'],list) or len(cfg['heading']) != 2
            or not all(re.fullmatch('[A-Z]{3,10}',s) for s in cfg['heading'])):
        raise ValueError('Use two short uppercase words and the specified sRGB palette')
    return cfg


def check_atlas(path=PNG):
    if path.resolve()!=PNG.resolve() or receipt(recipe(),path.read_bytes())!=json.loads(HASHES.read_bytes()):
        raise ValueError('Check visitor artwork against visitor.py --paint')


def artwork(cfg):
    from PIL import Image, ImageDraw, ImageFont, __version__
    if __version__!='13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest()!=FONT_SHA256:
        raise ValueError('Use Pillow 13.0.0 and the Oswald revision from signs.md')
    from reg import label
    blue,night,river,sky,cream,white,brick,gold = (cfg['colors'][k] for k in COLORS)
    # Design in centimetres. The final UVs restore the 6.70 × 2.30 m aspect.
    s = 5
    tile = Image.new('RGB',(670*s,230*s),blue)
    d = ImageDraw.Draw(tile)

    def p(*a):
        return tuple(round(v*s) for v in a)

    def box(c,*a):
        d.rectangle(p(*a),c)

    def poly(c,*a):
        d.polygon(p(*a),c)

    def disk(c,x,y,r):
        d.ellipse(p(x-r,y-r,x+r,y+r),c)

    # A riverfront skyline, drawn from basic shapes. The townscape and
    # reflections fill the left side without using a seal or brand mark.
    disk(sky,148,126,83)
    disk(cream,148,128,73)
    disk(gold,148,131,64)
    for x,y,w in ((45,81,71),(17,92,77),(221,66,57),(236,72,67)):
        box(sky,x,y,x+w,y+2)
    poly(river,0,137,45,118,80,127,115,107,170,122,220,85,262,118,
         289,113,330,134,330,168,0,168)
    for x,y,r in [(25,140,22),(45,136,14),(277,125,14),(302,136,13),
                  (292,133,11),(171,119,16),(185,121,14)]:
        disk(night,x,y,r)
    box(night,0,142,327,169)

    def facade(x,y,w,c):
        box(c,x,y,x+w,161)
        box(night,x+w-5,y,x+w,161)
        poly(night,x-4,y,x+3,y-10,x+w-6,y-10,x+w+2,y)
        box(cream,x-2,y,x+w+1,y+2)
        for a in range(x+4,x+w-8,9):
            for b in range(y+5,155,15):
                box(night,a,b,a+4,b+9)
                box(sky,a+1,b+1,a+2,b+6)
    facade(11,139,25,gold)
    facade(43,118,38,cream)
    facade(77,130,34,brick)
    # A pale clock tower and copper spire above the roofline.
    box(cream,115,93,147,153)
    box(blue,140,93,147,154)
    box(night,119,67,144,91)
    for x in (121,128,135):
        box(sky,x,70,x+3,87)
    poly(night,115,67,130,19,145,67)
    poly(river,119,65,130,19,131,65)
    disk(gold,130,18,2)
    box(night,112,90,149,94)
    disk(night,128,106,10)
    disk(cream,128,106,7)
    d.line(p(128,101,128,106,132,108),night,2*s)
    facade(99,132,47,brick)
    facade(149,143,35,gold)
    facade(189,118,48,cream)
    facade(238,129,40,brick)
    facade(280,144,22,cream)
    box(blue,0,164,334,230)
    for x,y,w,c in [(0,164,316,night),(24,169,311,river),(102,175,142,sky),
                    (30,179,90,sky),(196,184,81,river),(111,184,59,gold),
                    (87,192,68,river),(145,197,95,sky),(166,207,43,river),
                    (287,180,30,river),(40,188,27,river),(118,202,18,cream)]:
        box(c,x,y,x+w,y+3)

    font = ImageFont.truetype(str(FONT),440,layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([505])
    for title,y in zip(cfg['heading'],(.33,.665),strict=True):
        label(tile,font,white,title,.739,y,.399,.256,.074)
    data = BytesIO()
    tile.resize((1024,512),Image.Resampling.LANCZOS).save(data,format='PNG')
    return data.getvalue()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--paint',action='store_true')
    mode.add_argument('--check',action='store_true')
    args = parser.parse_args()
    if args.paint:
        cfg = recipe()
        if PNG.exists() and hashlib.sha256(PNG.read_bytes()).hexdigest()!=json.loads(HASHES.read_bytes())['png_sha256']:
            raise ValueError('Preserving edited visitor artwork')
        data = artwork(cfg)
        save(PNG,data)
        save(HASHES,(json.dumps(receipt(cfg,data),indent=2)+'\n').encode())
    check_atlas()
    print(PNG.name,'verified')
