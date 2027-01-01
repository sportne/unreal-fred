"""Independent commandlet readback of the surveyed ground faces."""
from prepare import OUT, TYPE, np, json


def verify():
    report = json.loads((OUT/'study.json').read_bytes())
    measured = 0
    edited = 0
    for name, row in report['meshes'].items():
        reference = np.fromfile(OUT/(name+'.bin'), dtype=TYPE)
        check = np.fromfile(OUT/(name+'-after.bin'), dtype=TYPE)
        changes = np.fromfile(OUT/(name+'.lit'), dtype=[('id','<u4'),('n','<f4',(3,3))])
        assert len(reference)==len(check)==row['ground']
        assert np.array_equal(reference['id'], check['id']),name
        assert np.array_equal(reference['xyz'], check['xyz']),name
        at = np.searchsorted(reference['id'], changes['id'])
        assert np.array_equal(reference['id'][at],changes['id'])
        expect = reference['n'].copy()
        expect[at] = np.where((changes['n']!=0).any(2,keepdims=True),changes['n'],expect[at])
        diff = np.linalg.norm(check['n']-expect,axis=2)
        assert diff.max(initial=0)<.0001,(name, np.sum(diff>.0001),diff.max())
        measured += len(check)
        edited += int((np.linalg.norm(check['n']-reference['n'],axis=2)>.0001).sum())
    assert measured==report['summary']['faces'] and edited==report['summary']['corners']
    print(measured,'ground faces retain their coordinates,',edited,'edited corner normals verified')


if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['bank']:
        OUT = OUT/'bank'
    verify()
