"""GP10 original wood, slate and paper. No reference pixels or event copy.

2017 Caitlin Sylvester and 2022 Calder Loth, Virginia DHR. Private visual
comparisons only. Artwork on the glazed paper cannot be resolved. Use
--paint with Pillow 13.0.0 to review changes, then --check without Pillow.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from math import cos, sin, tau
from pathlib import Path
from random import Random

from signs import LIB, receipt, save

FILE = LIB/'ChurchDisplay.blend'
PNG = LIB/'T_Fred_ChurchDisplay.png'
RECIPE = dict(paper='#e2ded1',wood='#70422c',slates=['#453f3b','#514943','#413d3b','#50453c'],
              ink='#636268',accent='#936e50',seed=410,art='Roundel 1')
RECEIPT = {'recipe_sha256':'b1cc0bb04c4a5ccb592ed3572a25001399316287777cbfbb546af895057daec6',
           'png_sha256':'8ebaf422b005841cd2ff5ec26cff80d5f9e9f649f70b4ab0bdd06f2b64cd4650'}


def check_atlas(path=PNG):
    if Path(path).resolve()!=PNG.resolve() or receipt(RECIPE,PNG.read_bytes())!=RECEIPT:
        raise ValueError('Review GP10 artwork against the church_display.py receipt')


def artwork():
    from PIL import Image, ImageChops, ImageDraw, __version__
    if __version__!='13.0.0':
        raise ValueError('Use Pillow 13.0.0')
    rng = Random(RECIPE['seed'])

    def texture(tile,fields):
        for w,h,contrast in fields:
            noise = Image.frombytes('L',(w,h),rng.randbytes(w*h))
            noise = noise.point(lambda a:128+contrast*(a-128)/128)
            band = noise.resize(tile.size,Image.Resampling.BICUBIC).convert('RGB')
            tile = ImageChops.add(tile,band,offset=-128)
        return tile

    atlas = Image.new('RGB',(1024,1024))
    wood = Image.new('RGB',(256,1024),RECIPE['wood'])
    wood = texture(wood,[(9,5,16),(83,3,12),(170,13,9),(256,1024,7)])
    atlas.paste(wood,(512,0))
    for index,color in enumerate(RECIPE['slates']):
        shingle = texture(Image.new('RGB',(256,256),color),
                          [(5,5,13),(54,16,10),(256,256,8)])
        atlas.paste(shingle,(768,index*256))

    # Original architectural vignette on a separate paper panel.
    paper = Image.new('RGB',(1024,2048),RECIPE['paper'])
    pen = ImageDraw.Draw(paper)
    ink,accent = RECIPE['ink'],RECIPE['accent']
    for margin,line in ((117,5),(133,2)):
        pen.rounded_rectangle((margin,margin,1024-margin,2048-margin),
                              outline=accent,radius=27,width=line)
    for x in (331,512,693):
        width = 72 if x==512 else 58
        shoulder = 965 if x==512 else 1030
        for offset in (0,14):
            r = width-offset
            pen.arc((x-r,shoulder-r,x+r,shoulder+r),180,360,fill=ink,width=5)
            pen.line([(x-r,shoulder),(x-r,1312-offset),(x+r,1312-offset),
                      (x+r,shoulder)],fill=ink,width=5)
        pen.line((x,shoulder-width+14,x,1298),fill=accent,width=4)
        for y in (1082,1190):
            pen.line((x-width+14,y,x+width-14,y),fill=accent,width=4)
    for r in (120,105,25):
        pen.ellipse((512-r,679-r,512+r,679+r),outline=ink,width=5)
    for j in range(8):
        a = tau*j/8
        x,y = 512+59*cos(a),679+59*sin(a)
        pen.ellipse((x-22,y-22,x+22,y+22),outline=accent,width=4)
    for top in (403,1515):
        pen.line((243,top,781,top),fill=accent,width=5)
        pen.polygon([(512,top-16),(539,top),(512,top+16),(485,top)],fill=accent)
    paper = paper.resize((512,1024),Image.Resampling.LANCZOS)
    atlas.paste(texture(paper,[(13,16,5),(512,1024,7)]),(0,0))
    data = BytesIO()
    atlas.save(data,format='PNG')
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
            raise ValueError('Preserving unreviewed ChurchDisplay artwork')
        save(PNG,data)
    else:
        check_atlas()
        print(PNG.name,'verified')
