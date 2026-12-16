"""GP09. Original art, independently editable from HistoryMarker.blend.

2017 and 2022 Virginia DHR photos, 2021 Farragutful church view. See
docs/phase4a/survey/sources.csv. Street side observed, sidewalk face inferred.
The heading identifies the adjacent church, as named in its August 2026
brochure. No transcription of the unknown marker inscription or copied seal.
Cinzel © 2020 The Cinzel Project Authors, SIL OFL 1.1. Google Fonts revision
97b86ff6f36da243cc5de16185f9e82eebec2970, ofl/cinzel/Cinzel[wght].ttf.
Use --paint with Pillow 13.0.0. Verify --check without Pillow.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from random import Random

from reg import label
from signs import LIB, ROOT, receipt, save

FILE = LIB/'HistoryMarker.blend'
PNG = LIB/'T_Fred_HistoryMarker.png'
FONT = ROOT/'Saved/phase3l/type/cinzel/Cinzel[wght].ttf'
FONT_HASH = 'f4d83d34d1f6c741193e4acf4b3dff9531e5a67b6aa65228d00a7db72a4e0f34'
RECIPE = dict(heading=["ST. GEORGE'S","EPISCOPAL CHURCH"],weight=640,
              red='#803633',back='#8b4039',gold='#d4af70',ivory='#f1dfab',
              font=FONT_HASH,art='Steeple 1',grain=409)
RECEIPT = {'recipe_sha256':'c70b4d9ed69274c032eb516dc6eea68d6b5c1ce2e33b358b9be483ecab2e26b0',
           'png_sha256':'6e20e3e32ced46b2470d8f20c255a8f3d942d767d997de5ee69bc2a5aca94e67'}


def check_atlas(path=PNG):
    if Path(path).resolve()!=PNG.resolve() or receipt(RECIPE,PNG.read_bytes())!=RECEIPT:
        raise ValueError('Review GP09 artwork and update the HistoryMarker receipt')


def artwork():
    from PIL import Image, ImageChops, ImageDraw, ImageFont, __version__
    if __version__!='13.0.0' or sha256(FONT.read_bytes()).hexdigest()!=FONT_HASH:
        raise ValueError('Check Pillow and Cinzel against history_marker.py')
    font = ImageFont.truetype(str(FONT),320,layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([RECIPE['weight']])
    ivory,gold = RECIPE['ivory'],RECIPE['gold']
    red = RECIPE['red']
    face = Image.new('RGB',(2048,1024),red)
    pen = ImageDraw.Draw(face)

    def line(coords,color=gold,width=3):
        pen.line([(2*x,2*y) for x,y in coords],fill=color,width=2*width)

    def shape(coords,color):
        pen.polygon([(2*x,2*y) for x,y in coords],fill=color)

    def arch(x,b,w,h,color):
        pen.rectangle((2*(x-w),2*(b-h),2*(x+w),2*b),fill=color)
        pen.ellipse((2*(x-w),2*(b-h-w),2*(x+w),2*(b-h+w)),fill=color)

    for edge,weight in ((65,4),(74,1)):
        pen.rounded_rectangle((2*edge,2*edge-18,2048-2*edge,1024-2*edge+18),
                              width=2*weight,outline=gold,radius=26)
    # Small vignette of the three portals, clock and spire. No emblem
    # or text implying authorship by the parish or a historical society.
    shape([(425,269),(425,204),(490,169),(534,169),(599,204),(599,269)],gold)
    shape([(488,268),(488,157),(497,148),(527,148),(536,157),(536,268)],ivory)
    shape([(488,157),(512,79),(536,157)],gold)
    line([(512,77),(512,101)],ivory,2)
    line([(505,84),(519,84)],ivory,2)
    pen.ellipse((1002,360,1046,404),fill=red)
    line([(512,184),(512,191),(519,191)],ivory,2)
    for x in (454,512,570):
        arch(x,269,12 if x==512 else 10,29 if x==512 else 26,red)
    for x in (500,512,524):
        arch(x,170,3,8,red)
    line([(416,271),(608,271)])
    for sign in (-1,1):
        def wing(x):
            return 512+sign*x
        line([(wing(123),206),(wing(300),206)],gold,2)
        line([(wing(142),215),(wing(282),215)],gold,1)
        shape([(wing(108),206),(wing(118),201),(wing(128),206),(wing(118),211)],gold)
    a,b = RECIPE['heading']
    label(face,font,ivory,a,.5,.642,.595,.104,.034)
    label(face,font,ivory,b,.5,.786,.682,.071,.065)
    # Separate blank back in its own lower UV island.
    image = Image.new('RGB',(1024,1024),RECIPE['back'])
    image.paste(face.resize((1024,512),Image.Resampling.LANCZOS))
    rng = Random(RECIPE['grain'])
    for w,h,strength in [(11,7,7),(64,42,3),(1024,1024,5)]:
        noise = Image.frombytes('L',(w,h),rng.randbytes(w*h))
        noise = noise.point(lambda i:128+strength*(i-128)/128)
        image = ImageChops.add(image,noise.resize(image.size,Image.Resampling.BICUBIC).convert('RGB'),offset=-128)
    data = BytesIO()
    image.save(data,format='PNG')
    return data.getvalue()


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--paint',action='store_true')
    mode.add_argument('--check',action='store_true')
    if parser.parse_args().paint:
        data = artwork()
        print('RECEIPT =',receipt(RECIPE,data))
        if PNG.exists() and sha256(PNG.read_bytes()).hexdigest()!=RECEIPT.get('png_sha256'):
            raise ValueError('Preserving unreviewed edits to HistoryMarker')
        save(PNG,data)
    else:
        check_atlas()
        print(PNG.name,'verified')
