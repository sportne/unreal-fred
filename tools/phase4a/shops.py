"""WC11 visitor directions. Repaint with python tools/phase4a/shops.py.

Edit shops.json for the legend, arrows (both, left, right) or sRGB palette.
See signs.md for the shared Oswald font, license and paint environment.
The two Crown photographs are undated visual references only. The reverse
legend, clamp, exact dimensions and shade of brown are estimates.
"""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re

from signs import FONT, FONT_SHA256, LIB, PLATES, lettering, receipt, save

PNG = LIB/'T_Fred_Shops.png'
FILE = LIB/'Shops.blend'
CONFIG = Path(__file__).with_suffix('.json')
HASHES = CONFIG.with_suffix('.hashes.json')
SIZE = (1024, 256)
RECT = (24, 32, 976, 192)


def placements(at, rows):
    from layout import mount
    post, name = rows['L02_W_001'], rows['N01_W_001']
    assert post['mesh'] == 'SM_Fred_RoadwayPost' and post['scale'] == [1,1,1]
    assert name['mesh'] == 'SM_Fred_StreetWilliam' and name['yaw'] == 0
    key = 'N08_W_001'
    z = 2.285
    taper = (.096-.047)/(7.61-.134)
    ratio = (.096-taper*(z-.134))/(.096-taper*(2.67-.134))
    bands = mount(at,post,key+'_Bands','SignBladeBands',0,(0,0,z),
                  'Lower straps sized to the Crown mast taper. Estimated.')
    bands['scale'] = [ratio,ratio,1]
    grip = mount(at,bands,key+'_Grip','SignBladeGrip',0,(0,0,0),
                 'Inferred slotted clamp for the visitor blade.')
    # Preserve the 6 mm throat while moving the back of the casting out.
    grip['scale'] = [ratio,1,1]
    blade = mount(at,grip,key,'Shops',0,(.116*ratio + PLATES['William'][1]/2,0,0),
                  'Two outward arrows below William. Height and reverse estimated.')
    for row in (bands,grip,blade):
        row.update(observation=['WC11'], confidence='Low')
    return [bands,grip,blade]


def config():
    c = json.loads(CONFIG.read_bytes())
    if (set(c) != {'legend','arrows','face','rule','ink'}
            or c['arrows'] not in ('both','left','right')
            or not re.fullmatch(r"[A-Z0-9][A-Z0-9 .'-]{0,18}[A-Z0-9.]", c['legend'])
            or not all(re.fullmatch('#[a-fA-F0-9]{6}', c[k]) for k in ('face','ink','rule'))):
        raise ValueError('Check the uppercase legend, arrows and colors in shops.json')
    return c


def check_atlas(path):
    if (Path(path).resolve() != PNG.resolve()
            or json.loads(HASHES.read_bytes()) != receipt(config(), PNG.read_bytes())):
        raise ValueError('Check the image path and repaint with shops.py')


def paint(c):
    from PIL import Image, ImageDraw, ImageFont, __version__
    if __version__ != '13.0.0' or hashlib.sha256(FONT.read_bytes()).hexdigest() != FONT_SHA256:
        raise ValueError('Check Pillow and the Oswald revision against signs.md')
    font = ImageFont.truetype(str(FONT), 320, layout_engine=ImageFont.Layout.BASIC)
    font.set_variation_by_axes([490])
    x,y,w,h = (n*2 for n in RECT)
    tile = Image.new('RGB', (w,h), c['face'])
    draw = ImageDraw.Draw(tile)
    # Thin rules above and below. The casting overlaps the inner 35 mm.
    for top in (0,h-10):
        draw.rectangle((0,top,w-1,top+9),fill=c['rule'])
    for side in ('left','right'):
        if c['arrows'] in ('both',side):
            outline = [(104,0),(211,-72),(211,-29),(317,-29),
                       (317,29),(211,29),(211,72)]
            draw.polygon([(a if side=='left' else w-1-a,h//2+b) for a,b in outline],
                         fill=c['ink'])
    mask = lettering(font, c['legend'], 236, .089)
    if mask.width > 1880:
        raise ValueError('Abbreviate the legend to keep both arrows clear')
    mask = mask.resize((min(1184,mask.width),mask.height), Image.Resampling.LANCZOS)
    a,b = (w-mask.width)//2,(h-mask.height)//2
    tile.paste(c['ink'],(a,b,a+mask.width,b+mask.height),mask)
    result = Image.new('RGB', tuple(n*2 for n in SIZE), '#aaa99f')
    result.paste(c['rule'], (0,y-16,result.width,y+h+16))
    result.paste(c['face'], (0,y+10,result.width,y+h-10))
    result.paste(tile, (x,y))
    return result.resize(SIZE, Image.Resampling.LANCZOS)


if __name__ == '__main__':
    recipe = config()
    buf = BytesIO()
    paint(recipe).save(buf, format='PNG')
    data = buf.getvalue()
    save(PNG,data)
    save(HASHES,(json.dumps(receipt(recipe,data),indent=2)+'\n').encode())
    check_atlas(PNG)
