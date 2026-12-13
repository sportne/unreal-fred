"""Market Square frontage corrections from the owner's 13 December 2026 review.

The side exit, panel spacing and weathering are interpretations of the supplied
George photograph. Coordinates follow the 2B alley and 3L detail meshes.
The image is reference only. All surfaces here are generated locally.
"""
from dataclasses import dataclass
from math import hypot

from pilot import local, world, signed


@dataclass(frozen=True)
class Driveway:
    """World stations, so both sides of an internal tile join agree."""
    low: float
    high: float
    lower_flare: float
    upper_flare: float

    def check_stations(self, stations):
        for edge in (self.low, self.high):
            if min(stations)-.0001 <= edge <= max(stations)+.0001:
                if min(abs(x-edge) for x in stations) > .0001:
                    raise ValueError('The driveway needs a road station at each jamb')

    def inside(self, x):
        return self.low-.0001 <= x <= self.high+.0001

    def reveal(self, x):
        if self.inside(x):
            return 0.
        return min(1., max((self.low-x)/self.lower_flare, (x-self.high)/self.upper_flare))


class Frontages:
    def __init__(self, recipe):
        self.start = recipe['frontages']['george_start']
        flare = recipe['frontages']['alley_flare']
        self.ground, self.alley = recipe['_ground'], recipe['_alley']
        pts = [local(p) for p in self.alley['vertices']]
        u, v, _ = zip(*pts)
        self.caroline = Driveway(round(min(v), 4), round(max(v), 4), flare, flare)
        # The uphill edge lies on the street tile seam. Spread the uphill
        # transition further to avoid adding 12 cm to the steepest slab.
        self.george = Driveway(47.25, 50.25, flare, 5.5)
        assert abs(min(u)-9.25)<.001 and abs(max(u)-50.25)<.001
        self.report = dict(george_start=self.start, slab_tile_m=[4.5, 3.5],
                           alley_span=[self.caroline.low, self.caroline.high], alley_end=50.25,
                           george_span=[self.george.low, self.george.high])

    @staticmethod
    def slab_uv(u, v):
        return ((u-9.25)/4.5, (115-v)/3.5)

    @staticmethod
    def george_alley(u, v):
        """Grid cells between the Caroline backs and St George's.

        The owner's overhead view shows the turn behind Caroline 04.
        Extend the edges just under the façades to cover their skew.
        Where the church wall ends, continue to the retaining corner.
        """
        if not 58.8 < v < 111.5:
            return False
        shops = 46.25
        if 83.659 < v < 96.585:
            shops = 35.25 if v < 91.613 else 29.25
        church = 55.2 if v < 65.76 else 54.135
        if v > 102.551:
            church = 50.25
        return shops < u < church

    def finish(self, u, v, mat):
        if mat not in ('SiteSidewalk', 'SiteBrick', 'BrickV'):
            return mat
        if self.start < u < 87.5 and 111.50 < v < 115:
            return 'SiteSlab'
        if 5.25 < u < 9.25 and self.caroline.inside(v):
            return 'Asphalt'
        return mat

    def split_stop(self, walk):
        """Share the exact brick stop between the retained strip and new patch.

        The outer pier on 900 Caroline measures u=8.938..8.941. Keep all
        original heights, cutting through one inherited cell. Bisect the
        diagonal first so a straight edge joins the two paving materials.
        """
        xyz, uv = walk['vertices'], walk['uv0']
        p = [local(a) for a in xyz]
        def in_cell(i):
            x, y, _ = p[i]
            return 8.249 < x < 9.251 and 111.499 < y < 112.376
        cuts = set()
        for f in walk['faces']:
            for i, j in zip(f, f[1:]+f[:1]):
                if in_cell(i) and in_cell(j):
                    a,b = sorted((i,j), key=lambda k:p[k][0])
                    if p[a][0] < self.start < p[b][0]:
                        cuts.add((a,b))
        count = 0
        for i, j in sorted(cuts, key=lambda ij:-abs(p[ij[0]][1]-p[ij[1]][1])):
            t = (self.start-p[i][0])/(p[j][0]-p[i][0])
            n = len(xyz)
            for arr in (xyz, uv):
                arr.append([a+t*(b-a) for a,b in zip(arr[i],arr[j])])
            for idx,f in enumerate(list(walk['faces'])):
                if i in f and j in f:
                    a,b = (i,j) if f[(f.index(i)+1)%3]==j else (j,i)
                    c, = set(f) - {a,b}
                    walk['faces'][idx] = [a,n,c]
                    walk['faces'].append([n,b,c])
                    walk['slots'].append(walk['slots'][idx])
                    count += 1
        assert count==6

    def resurface(self, mesh, ground=False):
        """Rebind whole grid cells without creating a second road or collider."""
        xyz, uv, mats = mesh['vertices'], mesh['uv0'], mesh['materials']
        pts = [local(p) for p in xyz]
        indices = {}
        for j, f in enumerate(mesh['faces']):
            u,v,_ = (sum(x)/3 for x in zip(*(pts[i] for i in f)))
            old = mats[mesh['slots'][j]]
            if ground:
                # The adjoining row at the shop thresholds and three grid
                # cells across the existing iron gate (posts at 73.18, 75.20).
                if (14.25<u<47.25 and 110.506<v<111.50 or
                        72.585<u<75.50 and 109.51<v<111.50):
                    new = 'SiteSlab'
                elif old == 'SiteGround' and self.george_alley(u, v):
                    new = 'Asphalt'
                else:
                    continue
            else:
                new = self.finish(u, v, old)
                if new == old:
                    continue
            if new not in mats:
                mats.append(new)
            mesh['slots'][j] = mats.index(new)
            face = []
            for i in f:
                if (new,i) not in indices:
                    indices[new,i] = len(xyz)
                    xyz.append(xyz[i])
                    x,y,_ = pts[i]
                    tex = self.slab_uv(x,y) if new=='SiteSlab' else (x/4,-y/4)
                    uv.append([round(t,8) for t in tex])
                face.append(indices[new,i])
            mesh['faces'][j] = face
        used = sorted({j for f in mesh['faces'] for j in f})
        index = {j:i for i,j in enumerate(used)}
        for key in ('vertices','uv0'):
            mesh[key] = [mesh[key][j] for j in used]
        mesh['faces'] = [[index[j] for j in f] for f in mesh['faces']]
        if ground:
            # The original grey threshold row may now have no triangles.
            slots = sorted(set(mesh['slots']))
            mesh['materials'] = [mats[i] for i in slots]
            mesh['slots'] = [slots.index(i) for i in mesh['slots']]

    def complete(self, walk, patch, probes, original):
        from streets import Height
        from upstand import trim_bank, retaining_wall
        trim_bank(self.ground, walk)
        self.resurface(walk)
        self.resurface(self.ground, ground=True)
        self.report['retaining_faces'] = retaining_wall(walk)
        self.ground['name'] = 'SM_3M_Ground'
        slot = walk['materials'].index('Asphalt')
        offset = len(walk['vertices'])
        for e,n,z in self.alley['vertices']:
            p = [e,n,round(z-10,7)]
            u,v,_ = local(p)
            walk['vertices'].append(p)
            walk['uv0'].append([round(u/4,8),round(-v/4,8)])
        peak = 0.
        for f in self.alley['faces']:
            walk['faces'].append([offset+i for i in f])
            walk['slots'].append(slot)
            a,b,c = [self.alley['vertices'][i] for i in f]
            dx = (b[1]-a[1])*(c[2]-a[2])-(c[1]-a[1])*(b[2]-a[2])
            dy = (b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2])
            peak = max(peak, hypot(dx,dy)/signed(a,b,c))
        self.report.update(retained_alley_faces=len(self.alley['faces']),
                           retained_alley_peak_pct=round(100*peak,3))
        # Sample only the asphalt. Missing triangles or a surviving curb bar
        # beneath any of these samples must stop the build.
        tris = []
        for m in (patch,walk):
            pts = [local(p) for p in m['vertices']]
            for f,i in zip(m['faces'],m['slots']):
                if m['materials'][i]=='Asphalt':
                    tris.append(tuple(pts[j] for j in f))
        height = Height(tris)
        low, high = self.caroline.low, self.caroline.high
        for v in (low+.16, (low+high)/2, high-.16):
            for u in (4.86,5.22,5.29,5.51,7.06,8.24,8.26,9.24,9.26,24.,42.,50.23):
                z = height.at(u,v)
                # Like the other street probes, compare against the pre-cut
                # street input. The retained walk strip and alley keep Z.
                z0 = original.at(u,v) if u<8.25 else z
                e,n,_ = world(u,v,z)
                probes.append(dict(tile='William_Caroline',u=u,v=v,kind='alley',
                                   x_cm=round(100*e,5), y_cm=round(-100*n,5),
                                   new_z_cm=round(100*z,4),old_z_cm=round(100*z0,4)))
        return self.ground
