"""Optional offline typesetting for the 3L exterior signs, 2026-12-12.

The production builder only reads signs.json. This script uses FontTools
4.69.1, uharfbuzz 0.57.0 and Shapely 2.2.0 to draw complete, fixed lines of
lettering with open typefaces from https://github.com/google/fonts/tree/main/ofl .
Place font inputs and their OFL.txt licenses in Saved/phase3l/type/<family>.
Use the 'ofl/<family>/<file>' paths below from the Google Fonts archive,
revision 97b86ff6f36da243cc5de16185f9e82eebec2970.

All four families use SIL Open Font License 1.1. Credits from the archive:
UnifrakturCook © 2010 j. 'mach' wust, © 2009 Peter Wiegel
Alegreya © 2011 The Alegreya Project Authors
Cinzel © 2020 The Cinzel Project Authors
Oswald © 2016 The Oswald Project Authors
See https://openfontlicense.org/ofl-faq/ section 1.1 for artwork use.
No font software or glyph library ships. The outputs are painted signs
composed in original arrangements, with no sampled photos or copied logos.
"""
from pathlib import Path
import json

from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
import uharfbuzz as hb
import shapely as geo

HERE = Path(__file__).resolve().parent
TYPE = HERE.parents[1]/'Saved/phase3l/type'
FACES = dict(script='unifrakturcook/UnifrakturCook-Bold.ttf',
             italic='alegreya/Alegreya-Italic[wght].ttf',
             book='alegreya/Alegreya[wght].ttf',
             roman='cinzel/Cinzel[wght].ttf',
             block='oswald/Oswald[wght].ttf')
# Source line, set text, typeface, weight, tracking (thousandths of em).
COPY = [
    ('CAROLINE SQUARE','Caroline Square','script',700,32),
    ('RAVEN HI FI','Raven Hi Fi','italic',760,43),
    ("PICKER'S SUPPLY","PICKER’S SUPPLY",'book',815,11),
    ('JEWEL BOX','JEWEL BOX','roman',800,7),
    ('CROWN','CROWN','roman',780,8),
    ('JEWELERS','JEWELERS','roman',785,12),
    ("GALVIN'S","GALVIN’S",'roman',800,8),
    ('DELI','DELI','block',590,88),
    ('OLDIES BUT GOODIES','Oldies But Goodies','italic',820,8),
    ('ANTIQUE','ANTIQUE','roman',745,26),
    ('COURT OF SHOPPES','Court of Shoppes','book',745,8),
    *((t,t.title(),'italic',765,11) for t in ('TWO','PRIMITIVE','SISTERS')),
    *((t,t,'block',645,38) for t in ('ANTIQUES','COLLECTIBLES','BLUE SHARK')),
    *((t,t,'block',565,61) for t in ('216','218','900','902','912','920')),
]


class Outline(BasePen):
    def __init__(self,glyphs):
        super().__init__(glyphs)
        self.shells,self.holes = [],[]

    def _moveTo(self,p):
        self.line = [p]

    def _lineTo(self,p):
        self.line.append(p)

    def _curveToOne(self,a,b,c):
        start = self.line[-1]
        for i in range(1,10):
            t = i/9
            q = 1-t
            self.line.append(tuple(q**3*x+3*t*q*q*y+3*t*t*q*z+t**3*w
                                   for x,y,z,w in zip(start,a,b,c)))

    def _closePath(self):
        if len(self.line)>2:
            loop = geo.Polygon(self.line)
            # TrueType winding. Cinzel draws overlapping pen strokes that
            # must be united before punching out its counters.
            (self.holes if loop.exterior.is_ccw else self.shells).append(loop.buffer(0))

    @property
    def shape(self):
        return geo.union_all(self.shells).difference(geo.union_all(self.holes))


def draw(text,style,weight,tracking):
    from shapely.affinity import translate
    path = TYPE/FACES[style]
    assert 'SIL Open Font License' in path.with_name('OFL.txt').read_text('utf-8')
    font = TTFont(path)
    glyphs = font.getGlyphSet(location={'wght':weight} if 'fvar' in font else None)
    em = font['head'].unitsPerEm
    face = hb.Font(hb.Face(path.read_bytes()))
    face.set_variations({'wght':weight})
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face,buf)
    x = 0
    forms = []
    for gid,pos in zip(buf.glyph_infos,buf.glyph_positions):
        assert gid.codepoint, text
        pen = Outline(glyphs)
        glyphs[font.getGlyphName(gid.codepoint)].draw(pen)
        forms.append(translate(pen.shape,x+pos.x_offset,pos.y_offset))
        x += pos.x_advance+tracking*em/1000
    region = geo.union_all(forms)
    x,y,X,Y = region.bounds
    H = Y-y
    # Flat paint on the signboard. No rear or sides for sub-centimetre ink.
    clean = geo.set_precision(region.simplify(H*.0063),H/2200)
    tris = geo.constrained_delaunay_triangles(clean)
    verts,indices,faces = [],{},[]
    for p in geo.get_parts(tris):
        tri=[]
        for u,v in list(geo.orient_polygons(p).exterior.coords)[:3]:
            xy = (round((u-x)*2200/H),round((v-y)*2200/H))
            if xy not in indices:
                indices[xy] = len(verts)
                verts.append(xy)
            tri.append(indices[xy])
        (a,b),(c,d),(e,f)=[verts[i] for i in tri]
        if (c-a)*(f-b)-(d-b)*(e-a)>18:
            faces.append(tri)
    assert len(faces)>0
    return dict(points=verts,faces=faces)


if __name__=='__main__':
    data={key:draw(*args) for key,*args in COPY}
    (HERE/'signs.json').write_text(json.dumps(data,separators=(',',':')))
    print(len(data),'signs;',sum(len(v['faces']) for v in data.values()),'triangles')
