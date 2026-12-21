"""Independent geometry and overlap checks on the disposable road transfers."""
import argparse
import hashlib
import json
from collections import Counter

from regional_plan import OUT, ROOT, BASE, read, save, work_options
import numpy as np
import shapely as sh


def source_check(plan):
    """Collect original road triangles and area ownership across the selected scope."""
    pieces = []
    owners = []
    stats = {}
    for key, area in plan['areas'].items():
        path = ROOT/area['input']
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != area['sha256']:
            raise ValueError(('Stale input', key))
        if key in ('C1', 'C2') and read(path.parent/'index/dependencies.json')['transfer_sha256'] != area['sha256']:
            raise ValueError(('Changed publication', key))
        data = json.loads(payload)
        mesh, = [m for m in data['meshes'] if m['kind']=='road']
        loc, = [o['position'] for o in data['instances'] if o['mesh']==mesh['name']]
        coords = np.array(mesh['vertices']) + loc
        faces = np.array(mesh['faces'])
        hold = np.zeros(len(faces), dtype=bool)
        for obj in mesh['objects']:
            i = obj.get('origin_id', obj['id']).split(':')[1]
            if plan['links'][i]['treatment'] != 'original':
                continue
            start, count = obj['start'], obj['count']
            hold[start:start+count] = True
            owners.extend([obj['id']]*count)
            pieces.append(coords[faces[start:start+count]])
        stats[key] = dict(position_hash=hashlib.sha256(coords.tobytes()).hexdigest(),
                          face_hash=hashlib.sha256(faces.tobytes()).hexdigest(),
                          count=int(hold.sum()), protected=np.flatnonzero(hold))
    return stats, np.concatenate(pieces), np.array(owners)


def check(scope, out=OUT):
    plan = read(out/f'{scope}.json')
    folder = out.parent/'geo'/scope
    stats, fixed, owners = source_check(plan)
    polys = sh.polygons(fixed[:,:,:2])
    tree = sh.STRtree(polys)
    path = BASE/'builds/geo_b4/protect/ownership_local.geojson'
    authored = sh.union_all([sh.geometry.shape(f['geometry']) for f in read(path)['features']
                             if f['properties']['name'] in ('visible_ground_authored','legacy_street_2B_kept')])
    ext = ROOT/'Saved/roads2/world/SM_RoadExtension.json'
    controls = read(ROOT/'tools/phase4roads/frontage_controls.json')
    if hashlib.sha256(ext.read_bytes()).hexdigest() != controls['extension_readback']:
        raise ValueError('Changed extension readback')
    extensions = sh.union_all(sh.polygons(np.array([f[1:] for f in read(ext)])[:,:,:2]))
    masks = {'fixed_ground': authored, 'fixed_extensions': extensions}
    hits = Counter()
    info = {}
    for key in sorted(plan['areas']):
        value = read(folder/f'{key}.json')
        road = value['road']
        s = stats[key]
        # Index buffer, all 3D positions and original protected materials/UVs must be exact.
        if (hashlib.sha256(np.array(road['vertices'],dtype=float).tobytes()).hexdigest() != s['position_hash']
                or hashlib.sha256(np.array(road['faces']).tobytes()).hexdigest() != s['face_hash']):
            raise ValueError(('Road triangles changed',key))
        if any(road['material'][i]!='Road' or road['uv'][i]!=[[0,1],[1,1],[0,0]] for i in s['protected']):
            raise ValueError(('Protected road repainted',key))
        rec = info[key] = dict(road_faces=len(road['faces']), protected_faces=s['count'], new_faces=0)
        if 'terrain' not in value:
            continue
        surface = value['terrain']
        ids = np.array(surface['material'])!='Terrain'
        tris = np.array(surface['vertices'])[np.array(surface['faces'])[ids]]
        rec['new_faces'] = len(tris)
        new = sh.polygons(tris[:,:,:2])
        for label, geometry in masks.items():
            candidates = new[sh.intersects(new, geometry.envelope)]
            hits[label] += float(sh.area(sh.intersection(candidates,geometry)).sum())
        a,b = tree.query(new,predicate='intersects')
        if len(a):
            areas = sh.area(sh.intersection(new[a],polys[b]))
            for j, area in zip(b[areas>0],areas[areas>0]):
                hits[owners[j]] += float(area)
    result = dict(scope=scope,areas=info,hashes={k:area['sha256'] for k,area in plan['areas'].items() if k in ('C1','C2')},
                  road_faces=sum(i['road_faces'] for i in info.values()),
                  protected_faces=sum(i['protected_faces'] for i in info.values()),
                  new_faces=sum(i['new_faces'] for i in info.values()), projected_overlap_m2=hits)
    save(out/f'{scope}_protection.json',result)
    print({k:v for k,v in result.items() if k!='areas'})
    # Reject a cumulative increase over one square millimetre, even across areas.
    if sum(hits.values()) > 1e-6:
        raise ValueError(('New ground over protected road or deck', hits))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope',choices=('pilot','region'))
    work_options(parser)
    args = parser.parse_args()
    check(args.scope, ROOT/'Saved'/args.work/'plan')
