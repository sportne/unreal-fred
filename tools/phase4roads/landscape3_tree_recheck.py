"""Revalidate an installed tree transfer after ground-only changes.

Keep the installed placements and authoring file intact. Recompute the current
support/clearance fields in recheck/, compare transforms and stable identities,
and refresh the vector proof required by the UE helper. Run before textures
are installed or verified. On a tree change run landscape3_tree.py instead.
"""
import shutil
import landscape3_tree as trial
from landscape3_tree import OUT,GROUND,digest,read,save,ground,supports,base
from landscape3_tree_edges_check import check
from landscape3_tree_coverage import coverage
from landscape3_tree_indicators import compare


def recheck():
    frozen={k:digest(OUT/(k+'.json')) for k in
            ('authored','placements','candidates','audit','clearances','proxy')}
    audit=read(OUT/'audit.json')
    assert frozen['authored']==audit['source'] and frozen['placements']==audit['authored']
    assert frozen['proxy']==audit['proxy']
    scratch=OUT/'recheck'
    scratch.mkdir(exist_ok=True)
    installed=read(OUT/'placements.json')
    start={name:digest(GROUND/name) for name in ('ground.npz','decisions.json')}
    d,old=ground()
    grid=supports(d)
    world=base.objects(d)
    shutil.copyfile(OUT/'authored.json',scratch/'authored.json')
    trial.OUT=scratch
    try:
        trial.publish(old,grid,world)
    finally:
        trial.OUT=OUT
    current=read(scratch/'placements.json')
    assert current['grades']==installed['grades'] and current['ground']==start['ground.npz']
    assert len(installed['placements'])==len(current['placements'])
    differences={}
    for a,b in zip(installed['placements'],current['placements']):
        # A new pavement edge can change drive clearance and the descriptive
        # stand tag. Neither is an input to the trunk or artwork transforms.
        changed={k:[a.get(k),b.get(k)] for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)}
        assert changed.keys()<={'clearance_m','placement'},(a['id'],changed)
        if changed:differences[a['id']]=changed
    check()
    vector=read(OUT/'vector_check.json')
    assert vector['placements']==frozen['placements']
    assert all(digest(OUT/(k+'.json'))==v for k,v in frozen.items())
    assert vector['ground']==start['ground.npz'] and vector['controls']==start['decisions.json']
    coverage()
    compare()
    assert all(digest(GROUND/name)==value for name,value in start.items())
    report=dict(installed=frozen['placements'],source_ground=installed['ground'],
        current_ground=current['ground'],controls=vector['controls'],
        current_evidence=digest(scratch/'placements.json'),
        vector_check=digest(OUT/'vector_check.json'),
        transforms_unchanged=len(current['placements']),metadata_changes=differences)
    save(scratch/'result.json',report)
    print(report)


if __name__=='__main__':
    recheck()
