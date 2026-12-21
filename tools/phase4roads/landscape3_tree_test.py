"""Audit a second generation and edit round trip without touching installed inputs."""
import shutil
from copy import deepcopy

import landscape3_tree as trial
from landscape3_tree import OUT,PREV,save,read,digest,base,supports,ground
from landscape3_tree_edges_check import check
import landscape3_tree_edges_check as drives


def test():
    original={k:digest(OUT/(k+'.json')) for k in
              ('authored','candidates','placements','audit','clearances','proxy','vector_check')}
    revised=read(OUT/'placements.json')['ground']!=digest(trial.GROUND/'ground.npz')
    scratch=OUT/('test_revised' if revised else 'test_edits')
    scratch.mkdir(exist_ok=True)
    d,old=ground()
    grid=supports(d)
    world=base.objects(d)
    trial.OUT=drives.OUT=scratch
    rows=trial.fit(d,old,grid,world)
    candidates=save(scratch/'candidates.json',dict(placements=rows))
    if revised:
        # The installed transfer stays frozen when only a texture changes.
        # New masks may change which candidates are offered to a *new* pilot.
        assert rows==trial.fit(d,old,grid,world)
        proof=read(OUT/'recheck/result.json')
        assert proof['installed']==original['placements']
        assert proof['vector_check']==original['vector_check']
    else:
        assert candidates==original['candidates']
    shutil.copyfile(OUT/'authored.json',scratch/'authored.json')
    trial.publish(old,grid,world)
    check()
    if revised:
        assert digest(scratch/'placements.json')==proof['current_evidence']
        for k in ('authored','placements','audit','clearances','proxy'):
            assert digest(scratch/(k+'.json'))==digest(OUT/'recheck'/(k+'.json'))
        report=read(scratch/'vector_check.json')
        assert report['placements']==proof['current_evidence']
        report['placements']=original['placements']
        assert report==read(OUT/'vector_check.json')
    else:
        assert all(digest(scratch/(k+'.json'))==v for k,v in original.items())
    bundle=read(scratch/'authored.json')
    # Select a tree in the open and make a small visible rotation. Poison
    # derived fields to confirm that the edited placement refreshes from XY.
    t=max((r for r in bundle['placements'] if r['area']=='C2'),key=lambda r:r['clearance_m'])
    before=t['yaw_deg']
    t.update(yaw_deg=(before+5)%360,hits=-1,p85_m=-1,class_2021=-1,z=-99,clearance_m=-1)
    path=scratch/'authored.json'
    edited=save(path,bundle)
    outputs=[]
    for _ in range(2):
        trial.publish(old,grid,world)
        check()
        assert digest(path)==edited
        placed=read(scratch/'placements.json')['placements']
        moved=next(r for r in placed if r['id']==t['id'])
        assert all(moved[k]==v for k,v in grid[t['x'],t['y']].items())
        assert moved['yaw_deg']==t['yaw_deg']
        outputs.append(digest(scratch/'placements.json'))
    assert len(set(outputs))==1 and outputs[0]!=original['placements']
    rejected=[]
    for key in ['locked_xy','bank_change','missing_id']:
        changed=deepcopy(bundle)
        entries=changed['placements']
        if key=='locked_xy':
            next(r for r in entries if r['area']=='C2')['x']+=1
        elif key=='bank_change':
            next(r for r in entries if r['area']=='C1')['yaw_deg']+=1
        else:entries.pop()
        save(path,changed)
        try:trial.publish(old,grid,world)
        except AssertionError:rejected.append(key)
    assert len(rejected)==3
    save(path,bundle)
    assert all(digest(OUT/(k+'.json'))==v for k,v in original.items())
    report=dict(unchanged=original,rejected=rejected,edited=t['id'],before=before,
                current_candidates=candidates,ground=digest(trial.GROUND/'ground.npz'),
                after=t['yaw_deg'],repeat_edits=outputs)
    save(scratch/'result.json',report)
    print(report)


if __name__=='__main__':
    test()
