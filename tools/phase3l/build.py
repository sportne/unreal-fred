"""Build independently placeable 3L exteriors, one assembly at a time.

Run python tools/phase3l/build.py. Use --only Caroline_03 to test one
building without overwriting the block transfer. Review evidence and source
dates live outside version control. Shapes and colors are original estimates
over the 2B lidar/GIS shells and 3K owner-corrected street schedules.
"""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
from kit import Mesh, Edge, PALETTE, point, hypot, surface, slate_courses

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'Saved/phase3m1/detail'
KEEP = {'SM_3K_'+s for s in ('E_steps','C_walk','C_fence','C_marker','C_umber','C_clay','C_shrub')}
CONTEXT = {'SM_MarketContext'+s for s in ('Openings','Trim','Iron','Stack','Plant')}
UNITS = {
    'Alley_South':('Alley_South_Low','Alley_South_Gable'),
    'Caroline_04':('Caroline_04','Caroline_04_Rear'),
    'George_Service':('George_Court','George_Rear'),
    'William_04':('William_04','William_04_Rear'),
    'William_West':('William_West','William_West_Rear'),
    'St_Georges':('Church_Nave','Church_East','Church_Tower','Church_Spire',
                  *('Church_Belfry_'+str(i) for i in range(1,5)))
}
# Full wall treatment kept independent from later shop cladding.
FINISHES = {'Whitewash':('pale','cream'),'BrickField':('clay','umber')}


def bank_division(g,shells):
    """Transfer the end bays to the uphill shop in the editable visual shells.

    The shared front eaves lie on one straight line. Move both party walls
    together, without projecting the neighboring front onto the bank wall.
    The 2B file, public street line and exterior collision remain unchanged.
    """
    for name in ('William_Corner','William_02'):
        e=next(e for e in g['elevations'] if e.name==name and e.side=='-v')
        length=(30.99-e.x)/e.t[0]
        y=e.xy(length,0)[1]
        z=e.ztop(length)
        vs=shells[name]['vertices']
        n=len(vs)//2
        for i,(x,v,h) in enumerate(g['shells'][name]):
            if abs(x-33.3)<.0001:
                if v<9:
                    v,h=y,z
                g['shells'][name][i]=(30.99,v,h)
                vs[i]=point(30.99,v,h)
                vs[i+n]=point(30.99,v,vs[i+n][2])
        old=e.L
        if name=='William_Corner':
            e.L,e.Z=length,z
        else:
            e.x,e.y,e.z,e.L=30.99,y,z,e.L-length
        for p in e.pieces:
            p.s*=e.L/old
            p.w*=e.L/old
            p.polygon=[(s*e.L/old,h) for s,h in p.polygon]


def sources():
    generate = runpy.run_path(str(HERE.parent/'phase3k/block.py'))['generate']
    g = generate.__globals__
    cls = g['Edge']
    init,solid = cls.__init__,cls.solid
    def start(e,name,a,b,side,fixed=False):
        init(e,name,a,b,side,fixed)
        e.side,e.pieces = side,[]
    def capture(e,*args,**kw):
        solid(e,*args,**kw)
        p = SimpleNamespace(**g['parts'][-1])
        x,h = zip(*p.polygon)
        p.s,p.w = (min(x)+max(x))/2,max(x)-min(x)
        p.b,p.t = min(h),max(h)
        e.pieces.append(p)
    cls.__init__,cls.solid = start,capture
    data,_ = generate()
    shells = {m['name'][3:]:m for m in json.loads(g['SOURCE'].read_bytes())['meshes']
              if m['name'] in data['wall_overrides']}
    bank_division(g,shells)
    assert sum(len(e.pieces) for e in g['elevations'])==len(g['parts'])
    palette = PALETTE.copy()
    for k,rgb in data['palette'].items():
        if k.lower() not in {s.lower() for s in palette}:
            palette[k]=[*rgb,.79,0]
    units = dict(UNITS)
    for name in shells:
        if not any(name in names for names in units.values()):
            units[name]=(name,)
    assert sum(map(len,units.values()))==len(shells)==32
    return g,data,shells,palette,units


def shell(mesh,name,record,local):
    """Emit unmodified 2B outer skin except explicitly cut doorway strips."""
    pts = record['vertices']
    v = list(map(lambda p:local(*p),pts))
    n = len(pts)//2
    finish = mesh.walls[name]
    pitch = 'SlateField'
    if name.startswith(('Church_Belfry','Church_Tower','Church_Spire')):
        pitch = 'copper'
    if name in ('Alley_South_Low','William_04_Rear','George_Court'):
        pitch = 'Tar'
    if name=='William_West':
        pitch = 'redroof'
    removed = set()
    openings=defaultdict(list)
    for e,cuts in mesh.cuts.items():
        if e.name!=name:
            continue
        def at(s):
            x,y = e.xy(s,0)
            i = min(range(n),key=lambda i:hypot(v[i][0]-x,v[i][1]-y))
            assert hypot(v[i][0]-x,v[i][1]-y)<.00001
            return i
        a,b = at(0),at(e.L)
        openings[a,b].append((e,cuts))
    for (a,b),jobs in openings.items():
        e=jobs[0][0]
        cuts=[cut for _,items in jobs for cut in items]
        floor = pts[a+n][2]
        assert abs(floor-pts[b+n][2])<1e-5
        ids = {i for i,f in enumerate(record['faces']) if set(f)<={a,b,a+n,b+n}}
        assert len(ids)==2
        removed |= ids
        def strip(left,right,z,Z=None):
            if right-left<1e-6:
                return
            pl = [point(*e.xy(s),h) for s,h in
                  ((left,z),(right,z),(right,Z or e.ztop(right)),(left,Z or e.ztop(left)))]
            mesh.poly(finish,pl if e.orientation>0 else pl[::-1])
        # Separate vertical strip at every jamb. Allows stacked windows
        # of different widths without a boolean modifier or co-planar mask.
        xs=sorted({0,e.L}|{s for cut in cuts for s in cut[:2]})
        for left,right in zip(xs,xs[1:]):
            if right-left<1e-6:
                continue
            prev=floor
            spans=sorted((z,Z) for x,X,z,Z in cuts if x<=left and X>=right)
            for z,Z in spans:
                assert prev<=z<Z<min(e.ztop(left),e.ztop(right)),(name,spans)
                if z-prev>1e-6:
                    strip(left,right,prev,z)
                prev=Z
            strip(left,right,prev)
    roof_uv=None
    if name=='William_West_Rear':
        # The two outer eave points follow the long gutter over the service
        # door. Keep a continuous set of courses across the skewed triangles.
        outer=sorted([i for i in range(n) if v[i][1]>26],key=lambda i:v[i][0])
        assert len(outer)==2
        a,b=outer
        uphill=min(range(n),key=lambda i:v[i][1])
        roof_uv=slate_courses(pts[:n],pts[b],pts[a],pts[uphill])
    for i,f in enumerate(record['faces']):
        if i not in removed:
            mat = pitch if i in record['roof'] else finish
            # George 204. The pale gable behind the stair is the exposed
            # end of Caroline 05, not another extrusion above the low range.
            if name=='Caroline_05' and all(abs(v[j][1]-106.4)<.0001 for j in f):
                mat = 'Whitewash'
            if name=='William_West_Rear' and i not in record['roof'] and min(v[j][0] for j in f)>74:
                mat = 'BrickField'
            uv=[roof_uv[j] for j in f] if roof_uv and i in record['roof'] else None
            mesh.poly(mat,[pts[j] for j in f],uvs=uv)


def module(e):
    if e.name.startswith('Alley_') or (e.name=='George_Low' and e.side=='-u'):
        return 'caroline'
    return e.name.split('_')[0].lower()


def context(mesh,names,g):
    """Rebuild the 3G inner faces, never overlay a proxy. Keep the original
    window/pipe/lantern stations from tools/phase3f/dressing.py, except 3K
    blocked openings and the connector stack in the owner's elevated view.
    """
    def face(name,a,b,side):
        return Edge(mesh,g['Edge'](name,a,b,side),g['grade'])

    def drain(e,s,z,Z):
        e.box('Zinc',s,.091,z,Z,.131,.009)
        e.box('Flashing',s,.113,z-.02,z+.34,.14,.002)
        for h in (z+.52,(z+Z)/2,Z-.54):
            e.box('Flashing',s,.12,h,h+.035,.141,.004)

    def grille(e,s,w,z,Z,d):
        e.box('Flashing',s,w,z,Z,d,d-.12)
        count = max(2,round((Z-z)/.108))
        step = (Z-z)/count
        for j in range(count):
            b = z+step*(j+.19)
            e.box('Zinc',s,w-.079,b,b+.047,d+.044,d-.022,.029)

    def gutter(e):
        end=e.L+(.042 if e.name=='William_West_Rear' else -.012)
        for lo,hi,d,mat in ((-.19,-.075,.135,'Ivory'),(-.075,.029,.212,'Zinc')):
            e.solid(mat,[(.012,e.z+lo),(end,e.Z+lo),(end,e.Z+hi),(.012,e.z+hi)],d)

    if 'Church_Hall' in names:
        e = face('Church_Hall',(55,59),(71,59),'-v')
        e.box('Whitewash',e.L/2,e.L,13.80,17.09,.19)
        e.box('Stone',e.L/2,e.L,17.09,17.16,.23)
        e.cornice(.01,e.L-.01,e.z)
        for i in range(5):
            s=56.23+i*3.06-e.x
            for j,z in enumerate((17.66,20.30)):
                e.window(s,1.066,z,z+1.56,cols=3,rows=4,recess=.126,
                         glass='Glass' if (i+j)%3 else 'LightGlass')
                e.box('Ivory',s,1.17,z+1.56,z+1.65,.047)
        for s in (.26,e.L-.27):
            drain(e,s,17.14,e.z-.31)

    if 'Church_Annex' in names:
        e = face('Church_Annex',(71,59.5),(77.6,59.5),'-v')
        e.box('Whitewash',e.L/2,e.L,13.80,17.06,.19)
        e.box('Stone',e.L/2,e.L,17.06,17.13,.221)
        gutter(e)
        for x in (72.10,74.15,76.18):
            e.window(x-e.x,.978,18.92,20.41,cols=3,rows=4,recess=.121)
        drain(e,e.L-.29,17.13,e.z-.18)

    if 'Church_West' in names:
        e = face('Church_West',(77.7,59),(90.3,59),'-v')
        e.cornice(.025,e.L-.025,e.z)
        # The last bay is the window above the passage stairs. Set back
        # the complete run beneath the same square-cut brick reveals.
        for x in (79.32,83.15,87.33):
            e.window(x-e.x,1.037,20.03,21.61,cols=3,rows=4,recess=.145)
        drain(e,e.L-.32,19.27,e.z-.29)
        # Slender pale stack near the roof junction, visible from the plaza.
        e.box('Whitewash',.081,.713,22.08,26.73,-.52,-1.21)
        e.box('Ivory',.081,.801,26.52,26.69,-.47,-1.26)
        e.box('Stone',.081,.852,26.72,26.82,-.448,-1.283)
        e.box('Flashing',.081,.65,26.82,26.843,-.545,-1.19)
        # R34 also shows these on the short gable that faces Princess Anne.
        e = face('Church_West',(90,59),(90,64),'+u')
        c=62.305-e.y
        # The old proxy started below this sloping approach. Reference the
        # uphill jamb so the door, lower panels and latch all clear grade.
        sill=max(e.ground(c+dx) for dx in (-.595,0,.595))+.003
        e.door(c,1.19,sill,22.06,recess=.145)
        e.box('Ivory',c,1.36,22.06,22.19,.029)
        e.window(59.88-e.y,.96,20.45,21.89,cols=3,rows=4,recess=.145)

    if 'Alley_South_Gable' in names:
        e = face('Alley_South_Gable',(50,45),(50,53),'+u')
        e.box('BrickField',7.43,.745,21.65,23.36,-3.46,-4.36)
        e.box('Mortar',7.43,.851,23.32,23.47,-3.39,-4.43)
        e.box('Flashing',7.43,.68,23.47,23.51,-3.47,-4.35)
        gutter(e)
        for s,z in ((.214,13.77),(e.L-.174,13.99)):
            drain(e,s,z,e.ztop(s)-.17)
        c=46.76-e.y
        # Unadorned dark service leaves below the horizontal transom.
        e.box('Flashing',c,1.52,14.32,16.42,.128)
        for sign in (-1,1):
            e.box('Sash',c+sign*.342,.667,14.375,16.35,.149,.107)
            e.box('Flashing',c+sign*.716,.088,14.36,16.42,.179,.106)
            e.box('Zinc',c+sign*.059,.031,15.23,15.46,.198,.135)
        e.box('Sash',c,1.52,16.35,16.42,.179,.107)
        e.window(c,1.52,16.42,16.96,'Sash','DarkGlass',cols=3,rows=1,d=.18)
        e.box('Flashing',c,1.68,16.96,17.08,.233)
        e=face('Alley_South_Low',(9,45),(42,45),'-v')
        gutter(e)
        for x in (12.3,26.2,41.9):
            drain(e,x-e.x,11.65,e.ztop(x-e.x)-.185)
        for x in (16.80,23.47,30.14,36.81):
            s=x-e.x
            e.box('Flashing',s,.155,15.81,16.14,.084)
            e.box('Flashing',s,.05,15.977,16.037,.43)
            e.solid('Flashing',[(s-.187,15.811),(s+.187,15.811),
                                 (s+.06,15.998),(s-.06,15.998)],.546,.224)
            e.box('Ivory',s,.19,15.731,15.812,.481,.289)

    if 'Caroline_01' in names:
        e=face('Caroline_01',(50,53),(50,59),'+u')
        gutter(e)
        for i,y in enumerate((53.90,56.03,58.19)):
            s=y-e.y
            e.window(s,1.056,16.88,18.25,'Ivory','Glass' if i else 'DarkGlass',3,4,recess=.113)
            grille(e,s,.80,14.18,14.95,.087)

    for name,x,X in [('William_04_Rear',46.7,53.5),('William_05',53.5,61.3),
                     ('William_06',61.3,68.4),('William_West_Rear',68.4,74.36)]:
        if name not in names:
            continue
        e=face(name,(x,26.35),(X,26.35),'+v')
        gutter(e)
        drain(e,.27,14.,e.z-.17)
        if name=='William_West_Rear':
            e.solid('Stone',[(.06,18.80),(5.89,18.09),(5.89,18.39),(.06,19.10)],.115)
            e.solid('BrickField',[(4.58,15.44),(5.91,15.44),(5.91,19.46),(4.58,19.67)],.169,-.086)
            # Continue brick directly to the zinc return. No coping block
            # projects from the jamb beneath the slate.
            e.box('BrickField',5.99,.32,15.46,19.46,.14,-1.79)
            grille(e,5.29,1.018,18.37,19.08,.208)
            edge=face(name,(74.36,26.37),(75.05,24),'+u')
            edge.solid('Zinc',[(-.169,edge.z-.125),(edge.L,edge.Z-.125),
                               (edge.L,edge.Z+.014),(-.169,edge.z+.014)],.078,-.042)
        else:
            z=e.z
            for i in (1,2,3):
                e.window(i*e.L/4,.967,z-2.35,z-1.04,glass='Glass' if i!=2 else 'DarkGlass',recess=.117)
            # Tall service door with glazed transom and flashed hood.
            e.door(2.455,1.23,14.18,16.77,'Sash',d=.15)
            e.window(2.455,1.23,16.77,17.36,'Sash','DarkGlass',cols=3,rows=1,d=.15)
            e.box('Zinc',2.455,1.42,17.36,17.49,.33)
            c=e.L-1.585
            e.box('Stone',c,1.49,z+.035,z+.826,-.57,-1.98)
            e.box('Zinc',c,1.55,z+.802,z+.873,-.534,-2.017)
            grille(e,c,1.264,z+.358,z+.702,-.536)


def assembly(key,names,g,data,shells,palette,plugins):
    points = list(zip(*[p for name in names for p in shells[name]['vertices']]))
    origin = [round((min(a)+max(a))/2,3) for a in points[:2]]+[min(points[2])]
    m = Mesh(key,origin,palette)
    m.walls = {}
    authored = []
    for name in names:
        k = data['wall_overrides']['SM_'+name]
        m.walls[name] = next((mat for mat,cols in FINISHES.items() if k in cols),k)
        for src in g['elevations']:
            if src.name!=name:
                continue
            parts = [p for p in src.pieces if p.batch not in KEEP]
            if not parts:
                continue
            e = Edge(m,src,g['grade'])
            handler = plugins.get(module(e))
            if handler and handler(e,parts):
                authored.append([name,e.side,round(e.L,2)])
            else:
                for p in parts:
                    e.default(p)
    context(m,names,g)
    for name in names:
        shell(m,name,shells[name],g['local'])
    rec,instance,minimum = m.finish()
    stats = dict(parts=names,authored=authored,openings=sum(map(len,m.cuts.values())),
                 triangles=len(rec['faces']),vertices=len(rec['vertices']),
                 sections=len(rec['materials']),min_area=minimum)
    return rec,instance,stats


def run(only=None,plain=False):
    g,data,shells,palette,units = sources()
    if only:
        units = {k:v for k,v in units.items() if only==k or only in v}
        assert units,only
    plugins = {}
    needed = {module(e) for e in g['elevations'] if any(e.name in ns for ns in units.values())}
    if not plain:
        for name in sorted(needed):
            path = HERE/(name+'.py')
            if path.exists():
                plugins[name]=runpy.run_path(str(path))['detail']
    hide = (set(data['wall_overrides'])|CONTEXT|{m['name'] for m in data['meshes']})-KEEP
    result = dict(meshes=[],instances=[],materials={},hide=sorted(hide) if not only else [])
    stats = {}
    for key,names in units.items():
        rec,ins,s = assembly(key,names,g,data,shells,palette,plugins)
        result['meshes'].append(rec)
        result['instances'].append(ins)
        result['materials'].update({k:surface(k,palette[k]) for k in rec['materials']})
        stats[key]=s
        print(f"{key:<20} {s['triangles']:6} tri {s['sections']:3} slots {s['openings']:2} openings")
    OUT.mkdir(parents=True,exist_ok=True)
    path = OUT/((only or 'block')+('_plain' if plain else ''))
    path.with_suffix('.json').write_text(json.dumps(result,allow_nan=False,separators=(',',':')))
    path.with_suffix('.stats.json').write_text(json.dumps(stats,indent=2))
    print(path.with_suffix('.json'),sum(s['triangles'] for s in stats.values()),'triangles')
    return result


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--only',help='Generate a building in isolation under its own filename')
    parser.add_argument('--plain',action='store_true',help='Ignore custom building modules')
    args = parser.parse_args()
    run(args.only,args.plain)
