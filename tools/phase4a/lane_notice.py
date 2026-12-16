"""AG07, George lane. Owner view received Dec 2026, capture unknown.

Local visual reference only. Original paint and wear. NO PARKING is a
low-confidence reading of a very small sign. No hours or other text resolved.
Oswald © 2016 The Oswald Project Authors, SIL OFL 1.1. See signs.md.
Run --paint with Pillow 13.0.0, then --check without Pillow. Edit the
saved Blender mesh directly. Repainting never writes geometry or UVs.
"""
import argparse
import hashlib
from io import BytesIO
from random import Random

from reg import Plate, label
from signs import FONT, FONT_SHA256, LIB, receipt, save

FILE = LIB/'LaneNotice.blend'
PNG = LIB/'T_Fred_LaneNotice.png'
PLATE = Plate((0,0,384,512),.405,.540,.016,())
FIXING = .236
OFFSET = (0,.160,2.50)
LEGEND = ('NO','PARKING')
RECEIPT = {'recipe_sha256':'01e3f5d3fae894b909cd1d74fbcebe9bbde0b38780765938936105dcf1622789',
           'png_sha256':'03bed8bb4cdc5f76f724262e5aefa6e2f3b8862a08c66e860d3e289994f03c0c'}


def placements(at, rows):
    from layout import mount
    pole = rows['U11_G_003']
    assert pole['mesh'] == 'SM_Fred_TimberPole' and pole['scale'] == [1,1,1]
    assert pole['position'] == [49.93,107.62,14.64594] and pole['yaw'] == -90
    assert rows['L02_G_002']['host'] == pole['id']
    row = mount(at,pole,'N06_G_001','LaneNotice',180,OFFSET,
                'Weathered plate facing George on the inner lamp pole. Height, fittings and wording inferred.')
    return [dict(row,observation=['AG07'],confidence='Low')]


def check_atlas(path=PNG):
    if path.resolve() != PNG.resolve() or receipt(LEGEND,path.read_bytes()) != RECEIPT:
        raise ValueError('Check the lane notice legend and texture against lane_notice.py --paint')


def artwork():
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, __version__
    if __version__ != '13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError('Use Pillow 13.0.0 and the Oswald revision in signs.md')
    font = ImageFont.truetype(str(FONT),320,layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([565])
    w,h = PLATE.rect[2:]
    tile = Image.new('RGB',(w*3,h*3),'#dfddd0')
    ink = '#25343b'
    ImageDraw.Draw(tile).rounded_rectangle((30,30,w*3-31,h*3-31),radius=37,
                                            width=19,outline=ink)
    label(tile,font,ink,LEGEND[0],.5,.324,.597,.305)
    label(tile,font,ink,LEGEND[1],.5,.686,.856,.165,.044)
    tile = tile.resize((w,h),Image.Resampling.LANCZOS)

    # Weather streaks under both washers and a worn edge, without new lettering.
    rng = Random(7107)
    stains = Image.new('L',(w,h))
    pen = ImageDraw.Draw(stains)
    for y in [round(h*(.5+sign*FIXING/PLATE.height)) for sign in (-1,1)]:
        x = w//2
        pen.ellipse((x-14,y-14,x+14,y+14),fill=144)
        for _ in range(18):
            a = x+rng.randrange(-9,10)
            pen.line((a,y,a-1,y+rng.randrange(16,67)),fill=rng.randrange(24,84),width=2)
    tile.paste('#86512d',(0,0,w,h),stains.filter(ImageFilter.GaussianBlur(2)))
    for nx,ny,contrast in [(18,9,13),(67,30,9),(w,h,8)]:
        field = Image.frombytes('L',(nx,ny),rng.randbytes(nx*ny))
        field = field.point(lambda a: 128+contrast*(a-128)/128)
        noise = field.resize((w,h),Image.Resampling.BICUBIC).convert('RGB')
        tile = ImageChops.add(tile,noise,offset=-128)
    pen = ImageDraw.Draw(tile,'RGBA')
    for _ in range(600):
        x,y = rng.randrange(w),rng.randrange(h)
        if min(x,y,w-x,h-y)<23:
            color = (87,78,57,122)
        else:
            color = (215,207,184,106)
        pen.line((x,y,x+rng.randrange(-2,3),y+rng.randrange(1,6)),fill=color)
    data = BytesIO()
    # Power-of-two mip chain. The plate's full UV island restores the 3:4 aspect.
    tile.resize((h,h),Image.Resampling.LANCZOS).save(data,format='PNG')
    return data.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--paint',action='store_true')
    args = parser.parse_args()
    if args.paint:
        data = artwork()
        print('RECEIPT =',receipt(LEGEND,data))
        if PNG.exists() and hashlib.sha256(PNG.read_bytes()).hexdigest() != RECEIPT['png_sha256']:
            raise ValueError('Preserving modified lane notice artwork')
        save(PNG,data)
    else:
        check_atlas()
        print(PNG.name,'verified')
