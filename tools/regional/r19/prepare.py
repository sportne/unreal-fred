"""Prepare position-invariant changes and summarize the measured baseline."""
from pathlib import Path
import json
from normals import np, smooth

OUT = Path(__file__).resolve().parents[3]/'Saved/R19'
TYPE = np.dtype([('id','<u4'),('xyz','<f4',(3,3)),('n','<f4',(3,3))])


def load():
    cat = json.loads((OUT/'actors.json').read_bytes())
    meshes = {name: np.fromfile(OUT/(name+'.bin'), dtype=TYPE) for name in cat}
    xyz = np.concatenate([m['xyz']+cat[name]['origin'] for name,m in meshes.items()])
    return cat, meshes, xyz


def main():
    cat, meshes, xyz = load()
    before = np.concatenate([m['n'] for m in meshes.values()])
    after = smooth(xyz)
    changes = (np.linalg.norm(after-before,axis=-1)>.0005) & (after[:,:,2]>0)
    after[~changes] = 0
    flat = (np.linalg.norm(before-before[:,0:1],axis=-1)<.0001).all(1)
    result = dict(actors=len(meshes), faces=len(xyz), flat=int(flat.sum()),
                  revised=int(changes.any(1).sum()), corners=int(changes.sum()))
    start = 0
    for name,m in meshes.items():
        span=slice(start,start+len(m))
        start+=len(m)
        keep = changes[span].any(1)
        records = np.empty(keep.sum(),dtype=[('id','<u4'),('n','<f4',(3,3))])
        records['id'] = m['id'][keep]
        records['n'] = after[span][keep]
        records.tofile(OUT/(name+'.lit'))
        cat[name]['changes'] = int(keep.sum())
        cat[name]['flat'] = int(flat[span].sum())
        cat[name]['ground'] = len(m)
    print(result)
    (OUT/'study.json').write_text(json.dumps(dict(summary=result, meshes=cat),indent=2))


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['bank']:
        OUT = OUT/'bank'
    main()
