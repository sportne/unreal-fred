"""F01 original illustration atlas. Use --paint with Pillow 13 and EB Garamond.

Edit panels.json for art changes. Keep the supplied geometry and UV islands.
Only the headings are transcribed. See panels.md for sources and usage.
"""
import argparse
import hashlib
from io import BytesIO
import json
from math import cos, pi, sin
from pathlib import Path
import re

from signs import LIB, ROOT, receipt, save

FILE = LIB/'Panels.blend'
PNG = LIB/'T_Fred_Panels.png'
CONFIG = Path(__file__).with_suffix('.json')
HASHES = CONFIG.with_suffix('.hashes.json')
FONT = ROOT/'Saved/phase3l/type/ebgaramond/EBGaramond-Italic[wght].ttf'
FONT_HASH = 'bba2c4499c93c9612b90b9825d32b07da52fce2fe57562a1eb6b833553f93c4e'
SIZE = 2048
WIDTH,HEIGHT = 1000,580
SLOTS = {'Rights':(12,46),'Crisis':(1036,46),'Civil':(12,734),
         'Alley':(1036,734),'Footsteps':(12,1422)}
COLORS = {'ink','blue','sky','paper','ivory','gold','brick','shade'}


def recipe():
    cfg = json.loads(CONFIG.read_bytes())
    if set(cfg) != COLORS|{'faces'} or set(cfg['faces']) != set(SLOTS):
        raise ValueError('Check panel colors and stable face IDs')
    for key in COLORS:
        if not re.fullmatch('#[0-9a-fA-F]{6}',cfg[key]):
            raise ValueError('Expected sRGB hex colors')
    for key,face in cfg['faces'].items():
        if (set(face) != {'title','illustration'}
                or face['illustration'] not in ('quill','scales','street','square','bank')
                or not isinstance(face['title'],list) or not 1 <= len(face['title']) <= 4
                or not all(re.fullmatch("[A-Za-z][A-Za-z ’'-]{0,19}",line) and line.strip()==line
                           for line in face['title'])):
            raise ValueError(f'Check the illustration and title lines for {key}')
    return cfg


def check_atlas(path=PNG):
    if path.resolve()!=PNG.resolve() or receipt(recipe(),path.read_bytes())!=json.loads(HASHES.read_bytes()):
        raise ValueError('Check panel artwork. Regenerate using panels.py --paint')


def draw_face(cfg,key):
    from PIL import Image, ImageDraw, ImageFont
    ink,blue,sky,paper,ivory,gold,brick,shade = (
        cfg[k] for k in ('ink','blue','sky','paper','ivory','gold','brick','shade'))
    spec = cfg['faces'][key]
    art = spec['illustration']
    scale = 2
    tile = Image.new('RGB',(WIDTH*scale,HEIGHT*scale),paper)
    d = ImageDraw.Draw(tile)

    def xy(*coords):
        return tuple(round(a*scale) for a in coords)

    def box(c,x,y,u,v):
        d.rectangle(xy(x,y,u,v),c)

    def poly(c,*p):
        d.polygon(xy(*p),c)

    def stroke(c,k,*p):
        d.line(xy(*p),c,k*scale,joint='curve')

    def dot(c,x,y,r):
        d.ellipse(xy(x-r,y-r,x+r,y+r),c)

    def window(x,y,w,h):
        box(shade,x-5,y-3,x+w+7,y+h+7)
        box(ivory,x-3,y-4,x+w+3,y+h+3)
        box(ink,x,y,x+w,y+h)
        poly(blue,x,y,x+w,y,x,y+h)
        stroke(paper,2,x+w/2,y,x+w/2,y+h)
        for k in (1,2,3):
            stroke(paper,2,x,y+k*h/4,x+w,y+k*h/4)
        box(paper,x-6,y+h,x+w+6,y+h+5)

    # A miniature street plan with a dot at the relevant edge of the block.
    # The local +u axis points right and +v runs down the diagram.
    box(blue,0,0,268,580)
    box(ink,0,0,9,580)
    box(ink,0,536,268,580)
    box(gold,268,0,273,580)
    box(sky,25,290,244,494)
    for x1,x2 in ((25,52),(62,207),(217,244)):
        for y1,y2 in ((290,309),(319,466),(476,494)):
            box(blue,x1,y1,x2,y2)
    box(ink,62,319,207,466)
    box(sky,63,368,160,375)
    box(sky,136,341,193,394)
    box(paper,187,347,205,390)
    for x,y in [(70,326),(70,389),(70,440),(114,326),(114,402),(169,438)]:
        box(blue,x,y,x+23,y+17)
    mark = {'Footsteps':(201,315),'Alley':(58,369)}.get(key,(65,315))
    for radius,color in [(15,ink),(12,ivory),(8,brick)]:
        dot(color,*mark,radius)
    stroke(gold,2,25,265,244,265)
    for x in range(85,192,25):
        poly(gold,x,550,x+7,557,x,564,x-7,557)

    # Fit headings in the same measured left column without stretching glyphs.
    lines = spec['title']
    for size in range(63,27,-1):
        font = ImageFont.truetype(str(FONT),size*scale,layout_engine=ImageFont.Layout.BASIC)
        font.set_variation_by_axes([630])
        if (all(font.getlength(t)<226*scale for t in lines) and len(lines)*size<236):
            break
    else:
        raise ValueError(f'Title too long for {key}')
    for i,line in enumerate(lines):
        d.text(xy(135,135+(i-(len(lines)-1)/2)*size),line,font=font,fill=ivory,anchor='mm')

    # Framed illustration field. Flat inks, no photographs, body text or logos.
    box(blue,291,18,981,423)
    box(ivory,298,25,974,416)
    box(sky,302,29,970,412)
    dot(paper,641,202,164)
    box(ink,302,372,970,412)
    if art=='bank':
        box(brick,302,29,970,341)
        for y in range(38,340,12):
            stroke('#b8664a',1,302,y,970,y)
            for x in range(304+(y//12%2)*22,970,44):
                stroke('#b8664a',1,x,y-9,x,y)
        for x in (368,821):
            for a in (x-35,x+89):
                box(ink,a,104,a+29,277)
                for j in range(110,274,8):
                    stroke(blue,2,a+3,j,a+25,j)
            window(x,107,83,164)
        for color,r in ((shade,109),(ivory,100),(paper,90),(ink,80)):
            dot(color,636,145,r)
        box(ink,556,144,716,319)
        for i in range(1,8):
            t = i*pi/8
            stroke(paper,3,636,145,636+79*cos(t),145-79*sin(t))
        dot(paper,636,145,28)
        box(ivory,535,142,737,154)
        for x in (535,714):
            box(paper,x,154,x+23,316)
            box(ivory,x,154,x+13,316)
        for x in (574,640):
            box(shade,x,161,x+58,315)
            for y in (170,239):
                box(brick,x+7,y,x+50,y+59)
                box(shade,x+11,y+5,x+46,y+55)
        dot(gold,622,248,5)
        for j in range(5):
            x,y = 526-j*20,316+j*19
            box(sky,x,y,1272-x,y+18)
            box(ivory,x-4,y,1276-x,y+6)
    if art in ('square','street'):
        # Market court or downtown storefront rhythm.
        square = art=='square'
        box(brick,302,132,970,353)
        for x,u,y,c in [(302,407,96,brick),(408,505,124,shade),
                        (506,593,143,brick),(674,847,132,brick),(848,970,100,shade)]:
            box(c,x,y,u,352)
            if square and x==674:
                poly(ink,x,132,x+28,57,u-31,57,u,132)
                box(shade,u-31,39,u-14,130)
            box(ink,x,y,u,y+9)
            box(ivory,x,y+8,u,y+13)
            for off in range(x+14,u-28,44):
                window(off,y+30,23,55)
            if square:
                window(x+21,261,32,87)
            else:
                box(ink,x+6,242,u-6,351)
                box(sky,x+11,246,u-11,302)
                for col in range(x+13,u-8,22):
                    box(ink,col,245,col+3,351)
                for i in range(8):
                    a=x+(u-x)*i/8
                    box((paper,gold)[i%2],a,225,a+(u-x)/8,251)
        box(ink,594,143,673,352)
        if square:
            box(sky,594,95,673,199)
            box(shade,594,181,673,231)
            poly(ink,591,181,618,161,672,161,673,181)
            poly(paper,594,272,673,272,759,358,508,358)
            box(brick,302,352,970,412)
            for i in range(-3,4):
                stroke(paper,3,636+i*51,352,636+i*111,412)
            for y in (352,365,390):
                stroke(paper,3,302,y,970,y)
            for x in (407,866):
                box(ink,x-5,198,x+5,378)
                poly(ink,x-17,186,x+17,186,x+10,225,x-10,225)
                poly(ink,x-22,186,x,167,x+22,186)
                box(gold,x-8,192,x+8,216)
        else:
            # Walking silhouettes. No claim about the identities of participants.
            box(sky,302,317,970,412)
            box(ivory,302,313,970,318)
            box(paper,592,173,674,349)
            for i,x in enumerate((415,500,584,678,763,855)):
                y = [210,181,191,197,179,218][i]
                coat = [ink,paper,blue,brick,ink,gold][i]
                dot(ivory,x,y,22)
                dot(ink,x,y,20)
                box(ink,x-8,y+13,x+7,y+30)
                for s in (-1,1):
                    stroke(ink,12,x+8*s,y+95,x+14*s,337,x+21*s,386,x+32*s,386)
                    stroke(coat,13,x+17*s,y+35,x+25*s,y+70,x+37*s,y+104)
                poly(coat,x-21,y+26,x+18,y+22,x+24,y+111,x-24,y+111)
            stroke(paper,2,378,399,921,399)
    if art in ('quill','scales'):
        for x in (322,881):
            box(blue,x,51,x+68,368)
            for i in range(5):
                box(ink,x+8+i*12,63,x+12+i*12,360)
            for y in (44,353):
                box(ink,x-12,y,x+80,y+18)
                box(gold,x-8,y+4,x+76,y+9)
        if art=='quill':
            poly(shade,484,102,780,102,736,358,441,358)
            poly(ivory,468,91,769,91,725,344,425,344)
            for x,y in ((466,91),(423,330)):
                box(gold,x,y,x+313,y+18)
                dot(brick,x,y+9,10)
                dot(shade,x,y+9,6)
            poly(brick,515,230,551,230,545,322,527,303,503,321)
            dot(shade,531,228,42)
            dot(brick,531,228,37)
            dot(gold,531,228,27)
            dot(brick,531,228,23)
            poly(ink,635,309,679,170,726,110,817,55,877,45,856,118,828,149,
                 793,154,814,164,778,197,728,208,746,214,690,240)
            for j in range(6):
                stroke(blue,3,693+j*23,210-j*23,711+j*23,146-j*16)
            stroke(gold,5,607,336,694,224,852,66)
            poly(blue,770,277,834,277,827,305,855,318,843,367,757,367,747,318,777,305)
            box(ink,766,270,837,285)
            box(gold,783,325,822,344)
        else:
            box(ink,624,91,648,347)
            for j in range(3):
                box(ink,585-17*j,328+14*j,687+17*j,341+14*j)
            stroke(ink,14,483,95,789,158)
            dot(ink,636,123,30)
            dot(gold,636,123,18)
            dot(ink,636,123,9)
            dot(ink,636,74,13)
            for x,y in ((483,95),(789,158)):
                stroke(ink,4,x-74,y+122,x,y,x+74,y+122)
                dot(ink,x,y,10)
                poly(shade,x-76,y+122,x+76,y+122,x+42,y+164,x-42,y+164)
                box(gold,x-78,y+117,x+78,y+126)

    # Continuous city profile under the image echoes the illustrated history strip.
    for x,w,h,c in [(308,66,52,brick),(377,47,41,blue),(427,69,60,shade),
                    (498,57,37,brick),(558,69,49,blue),(683,84,54,brick),
                    (770,57,41,shade),(828,82,57,blue),(914,51,39,brick)]:
        box(c,x,544-h,x+w,543)
        poly(ink,x-2,544-h,x+10,532-h,x+w-10,532-h,x+w+2,544-h)
        for a in range(x+9,x+w-8,16):
            box(paper,a,551-h,a+7,566-h)
    box(ink,632,483,678,543)
    poly(blue,631,483,655,437,679,483)
    dot(paper,655,501,9)
    stroke(ink,5,292,545,981,545)
    stroke(gold,2,292,555,981,555)
    return tile.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)


def atlas(cfg):
    from PIL import Image, __version__
    if __version__!='13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest()!=FONT_HASH:
        raise ValueError('Use pinned EB Garamond Italic and Pillow 13.0.0')
    result = Image.new('RGB',(SIZE,SIZE),cfg['paper'])
    for key,(u,v) in SLOTS.items():
        tile = draw_face(cfg,key)
        # Nearest-edge color in mip gutters.
        for x in (-1,0,1):
            for y in (-1,0,1):
                a,b = max(x,0)*(WIDTH-1),max(y,0)*(HEIGHT-1)
                w,h = 1 if x else WIDTH,1 if y else HEIGHT
                part = tile.crop((a,b,a+w,b+h))
                part = part.resize((12 if x else WIDTH,40 if y else HEIGHT))
                result.paste(part,(u+(-12 if x<0 else WIDTH if x else 0),
                                   v+(-40 if y<0 else HEIGHT if y else 0)))
    buf = BytesIO()
    result.save(buf,format='PNG')
    return buf.getvalue()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--paint',action='store_true')
    mode.add_argument('--check',action='store_true')
    args = parser.parse_args()
    if args.paint:
        cfg = recipe()
        if PNG.exists() and hashlib.sha256(PNG.read_bytes()).hexdigest()!=json.loads(HASHES.read_bytes())['png_sha256']:
            raise ValueError('Preserving modified panel artwork')
        data = atlas(cfg)
        save(PNG,data)
        save(HASHES,(json.dumps(receipt(cfg,data),indent=2)+'\n').encode())
    check_atlas()
    print(PNG.name,'verified')

