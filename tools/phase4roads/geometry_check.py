"""Exercise deterministic geometry, isolated edits and cut-edge guards offline."""
from copy import deepcopy
from pathlib import Path
import tempfile

import geometry as geo
from geometry import np


def reject(fn, fragment):
    try:
        fn()
    except ValueError as exc:
        assert fragment in str(exc), exc
        return
    raise AssertionError('Accepted ' + fragment)


def verify():
    recipe = geo.read(geo.PROFILE)
    # Two adjacent splits must preserve the shared corner even when the
    # first edge and the closing edge are split in the same triangle.
    points = [(0.,0.), (2.,0.), (0.,2.)]
    cuts = {((0.,0.),(2.,0.)):[(1.,0.)], ((0.,0.),(0.,2.)):[(0.,1.)]}
    _, ring = geo.subdivisions(points,np.array(points),cuts)
    assert [q for q,_ in ring] == [(0,0),(1,0),(2,0),(0,2),(0,1)]
    assert all(np.array_equal(p,uv) for p,uv in ring)
    reject(lambda:geo.check_seams([('','',points,None)],{},[]),'Open seam')

    # Keep the exact first trial independent of the extended frontage.
    previous = deepcopy(recipe)
    previous['areas']['William']['patches'][0].pop('frontage')
    demo = deepcopy(recipe)
    demo['areas']['Germania']['patches'][0]['exceptions'] = [
        dict(type='driveway',side='right',id='testDrive',depth=2.2,extent=[105,108.2],finish='Concrete'),
        dict(type='crossing',side='both',id='testCross',extent=[164,166.6],marked=True)]
    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory)
        geo.run(recipe,out)
        original = {p:p.stat().st_mtime_ns for p in out.iterdir()}
        geo.run(recipe,out)
        assert original == {p:p.stat().st_mtime_ns for p in out.iterdir()}
        revised = geo.read(out/'William_report.json')['patches']['RCL:353509']
        controls = revised['lip_controls']
        assert [revised['lip_finishes'][side]['triangles'] for side in ('left','right')]==[16,21]
        mesh = geo.read(out/'William.json')['meshes']
        # One complete inherited triangle fits inside the seam on the bike
        # shop side. It must be concrete, with the original collision points.
        def intact(row):
            return [row[i:i+3] for i in (1,6,11)]==controls['untrimmed_left_xyz']
        assert not any(intact(t) for t in mesh['Terrain']['tri'])
        assert [(row[0],oid) for row,oid in zip(mesh['New']['tri'],mesh['New']['ids'])
                if intact(row)]==[('Concrete','RCL:353509/left/lip')]
        contacts = revised['frontage']['thresholds']
        grades = revised['frontage']['grades']
        assert len(contacts)==8 and all(0<min(t['rise'])<=max(t['rise'])<.065 for t in contacts)
        assert revised['frontage']['graded_walk_clearance_m']>.02
        assert revised['seam_z_error_m']==0
        assert grades['walk']['original']['across']<.028
        assert grades['walk']['full']['combined']<.075
        assert grades['all_paving']['full']['combined']<.126
        geo.run(previous,out/'previous','William')
        prior = geo.read(out/'previous/William_report.json')['patches']['RCL:353509']
        assert revised['walk']['max_along'] < .5*prior['walk']['max_along']
        assert revised['walk']['max_cross'] < .55*prior['walk']['max_cross']
        # The two historical hashes cover unchanged T, 16 connections,
        # ground trims and the original protected approach.
        assert geo.read(out/'Germania_report.json')['digest']==(
            '153ad105f2dbe4b6a56a699afc59ad2df61b00c2528d5c2bf194aa6ed9b8effc')
        assert geo.read(out/'previous/William_report.json')['digest']==(
            '5303e0618a5662791f16ccf1af602e98497babc00dae27b11e620a8d3031470d')
        before = geo.read(out/'Germania.json')['meshes']['New']
        base = geo.read(out/'Germania_report.json')['patches']
        assert len(base['RCL:353920']['entries'])==16
        assert len(geo.read(out/'Germania_crossings.json'))==3
        assert all(row[0]!='Stripe' for row in before['tri'])
        geo.run(demo,out,'Germania')
        after = geo.read(out/'Germania.json')['meshes']['New']
        assert all(p.stat().st_mtime_ns==t for p,t in original.items() if p.stem.startswith('William'))
        assert any(row[0]=='Stripe' for row in after['tri'])
        assert 'RCL:353920/testDrive' in after['ids']
        def intersection(mesh):
            return [(k,t) for k,t in zip(mesh['ids'],mesh['tri']) if k.startswith('T:353835/')]
        assert intersection(before)==intersection(after)
        w = recipe['areas']['William']
        cfg = w['patches'][0]
        cfg['protect_from'] = 38.
        reject(lambda:geo.run(recipe,out,'William'),'Protected approach overlap')
        cfg['protect_from'] = 38.83
        for side,value,error in [
            ('left',dict(setback=False),'setback side'),
            ('right',dict(walls=['VGIN:2317372/C0001','VGIN:2317350/C0001']),'discontinuous frontage'),
            ('right',dict(walls=[]),'Missing frontage')]:
            bad = deepcopy(recipe)
            bad['areas']['William']['patches'][0]['frontage'][side].update(value)
            reject(lambda:geo.run(bad,out,'William'),error)
        incompatible = deepcopy(recipe)
        incompatible['areas']['William']['patches'][0]['id'] = 'RCL:other'
        reject(lambda:geo.run(incompatible,out,'William'),'William-specific frontage')
        cfg['override'] = dict(rise=-.1)
        reject(lambda:geo.run(recipe,out,'William'),'Invalid street dimensions')
        assert all(p.stat().st_mtime_ns==t for p,t in original.items() if p.stem.startswith('William'))
    print('Passed perimeter subdivisions, gap rejection, repeat, 16 approaches, linked drops, '
          'driveway, embedded stripes, unchanged T, 8 thresholds, grades, gaps, profile and protected join.')


if __name__=='__main__':
    verify()
