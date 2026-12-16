"""Combine exclusive WilliamPilot mesh edits in Saved only.

From Blender 5.2, pass -- Label work/path=2317350 other/work=2317360,2317343
Paths are relative to Saved/phase4b. Keep the frozen artist/baseline alongside.
Output is Saved/phase4b/artist/Label/{merged,current.json,report.json}.
"""
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'phase4handoff'))
import pilot
from assembly import LIBRARY, ROOT, material, require, sha, stamp, write_new
from trial import changed, signatures

WORK = ROOT/'Saved/phase4b'
BASE = WORK/'artist/baseline'
FILES = (*pilot.FILES, 'registry/divisions.json')


def hashes(path):
    return {name: sha(path/name) for name in FILES}


def copy_scene(src, dst):
    dst.mkdir(parents=True, exist_ok=False)
    (dst/'registry').mkdir()
    for name in FILES:
        shutil.copyfile(src/name,dst/name)


def metadata():
    result = {}
    for obj in bpy.context.scene.objects:
        key = obj.get('project_id') or obj['placement_id']
        result[key] = (obj.name, obj.parent and obj.parent.name, dict(obj.items()),
                       tuple(tuple(row) for row in obj.matrix_world), obj.data and obj.data.name)
    return result


def bodies():
    return {obj['placement_id']:obj for obj in bpy.context.scene.objects if obj.type=='MESH'}


def digest(obj):
    mesh = obj.data
    return stamp([[list(v.co) for v in mesh.vertices],
                  [[list(f.vertices),f.material_index] for f in mesh.polygons],
                  [m.name for m in mesh.materials]])


def append(scene, updates):
    targets = bodies()
    with bpy.data.libraries.load(str(scene),link=False) as (_,to):
        to.meshes = [name for name,_ in updates.values()]
    for pid, mesh in zip(updates,to.meshes,strict=True):
        obj = targets[pid]
        old = obj.data
        name, slots = updates[pid]
        require(old.users==1 and old.name==name and mesh and len(mesh.materials)==len(slots),pid)
        for i,label in enumerate(slots):
            actual = mesh.materials[i]
            expected = bpy.data.materials[label]
            require(material(actual,LIBRARY)==material(expected,LIBRARY), label)
            mesh.materials[i]=expected
        obj.data=mesh
        bpy.data.meshes.remove(old)
        mesh.name=name


def intersections(data, owners):
    """Flag non-adjacent triangle intersections within each approved parent."""
    results = {}
    for m in data['meshes']:
        for o in m['objects']:
            if o['id'] not in owners:
                continue
            faces = m['faces'][o['start']:o['start']+o['count']]
            tree = BVHTree.FromPolygons(m['vertices'],faces,all_triangles=True)
            hits = [(i,j) for i,j in tree.overlap(tree) if i<j and set(faces[i]).isdisjoint(faces[j])]
            results[o['id']] = dict(triangles=len(faces),intersections=len(hits),sample=hits[:8])
    return results


def stage(label, edits, tmp):
    require(bpy.app.version[:2]==(5,2) and label.isalnum() and edits, label)
    out = WORK/'artist'/label
    require(out.resolve()==out and not out.exists(),out)
    before = hashes(BASE)
    require(before==hashes(pilot.SOURCE),'Baseline no longer matches the production artist scene')
    merged = tmp/'merged'
    copy_scene(BASE,merged)
    base = pilot.transfer(merged)
    require(stamp(base)==sha(pilot.WORK/'publish/current.json'),'Mismatch with published C1 baseline')
    meta = metadata()
    original = {k:digest(o) for k,o in bodies().items()}
    expected = signatures(base)
    palette = base['materials'].copy()
    groups, sources, owners, parts = [], {}, set(), {}
    for index,edit in enumerate(edits):
        rel,ids = edit.split('=')
        work = WORK/rel
        require(work.is_relative_to(WORK) and work.resolve()==work,work)
        names = sorted('VGIN:'+i for i in ids.split(','))
        require(owners.isdisjoint(names),'Overlapping author groups')
        owners.update(names)
        source = hashes(work)
        require(all(source[k]==before[k] for k in FILES if k!=pilot.SCENE),'Changed artist registry')
        scratch = tmp/f'author{index}'
        copy_scene(work,scratch)
        require(hashes(scratch)==source,'Input changed while copying')
        data = pilot.transfer(scratch)
        require(metadata()==meta,'Change outside mesh data in '+rel)
        sig = signatures(data)
        require(changed(signatures(base),sig)==names,'Wrong changed parents in '+rel)
        expected.update({name:sig[name] for name in names})
        for key,record in data['materials'].items():
            require(palette.setdefault(key,record)==record,'Conflicting finish '+key)
        updates = {}
        for pid,obj in bodies().items():
            if obj.parent['project_id'] not in names:
                continue
            value = digest(obj)
            if value!=original[pid]:
                parts[pid]=value
                updates[pid]=(obj.data.name,[m.name for m in obj.data.materials])
        sources[rel]=dict(ids=names,scene=source[pilot.SCENE],export=stamp(data),parts=sorted(updates))
        groups.append((scratch/pilot.SCENE,updates))

    pilot.reopen(merged/pilot.SCENE,[])
    for scene,updates in groups:
        append(scene,updates)
    pilot.save(merged/pilot.SCENE,[])
    result = pilot.transfer(merged)
    require(metadata()==meta and {k:digest(o) for k,o in bodies().items()}==original|parts,
            'Unexpected mesh or metadata changed during merge')
    require(signatures(result)==expected and result['materials']==palette,'Merge differs from author exports')
    require(pilot.transfer(merged)==result,'Reopening changed transfer')
    publish=tmp/'publish'
    pilot.publish(base,publish)
    delta=pilot.publish(result,publish)
    require(delta['objects']==sorted(owners) and not delta['instances'],delta)
    require(not any(pilot.publish(result,publish).values()),'Unexpected repeat writes')
    require(hashes(BASE)==hashes(pilot.SOURCE)==before,'Baseline changed during staging')
    report=dict(before=before,merged=hashes(merged),export=stamp(result),baseline=stamp(base),
                sources=sources,changed=delta,repeat_equal=True,checks=intersections(result,owners),
                blender=bpy.app.version_string,script=sha(Path(__file__)))
    copy_scene(merged,out/'merged')
    shutil.copyfile(publish/'current.json',out/'current.json')
    require(sha(out/'current.json')==report['export'] and hashes(out/'merged')==report['merged'],
            'Error writing staged files')
    write_new(out/'report.json',report)
    print(out, report['export'],report['checks'])


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    with tempfile.TemporaryDirectory(dir=pilot.WORK) as directory:
        stage(args[0],args[1:],Path(directory))
