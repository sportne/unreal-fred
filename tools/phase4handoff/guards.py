"""Negative and transform tests on copies. No writes to the authored sample."""
import sys
import shutil
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import LIBRARY, WORK, check_link, extract, reopen, require, save, sha, write_new
from trial import changed, protected, signatures


def rejected(action, message):
    try:
        action()
    except ValueError as exc:
        require(message in str(exc), str(exc))
        return str(exc)
    raise RuntimeError('Unexpected success')


def main():
    root = WORK/'guards'
    require(root.resolve() == root, root)
    root.mkdir()
    path = WORK/'edit/T_-03_+00.blend'
    library = WORK/'edit/Library/Architecture.blend'
    protected_before = protected()
    initial = [sha(path), sha(library)]
    baseline = extract([path], library, [])
    window = bpy.data.objects['C0_W2']
    original = window.parent
    proof = dict(link_rejected=rejected(lambda: check_link(window.data, LIBRARY), 'Architecture.blend'))
    duplicate = original.copy()
    original.users_collection[0].objects.link(duplicate)
    save(root/'duplicate.blend', [])
    proof['duplicate_rejected'] = rejected(lambda: extract([root/'duplicate.blend'], library, []),
                                           'Missing or duplicate ID')
    for case, message in {
        'deleted': 'Root registry mismatch', 'changed_id': 'Root registry mismatch',
        'detached': 'Unregistered object', 'missing_window': 'Placement registry mismatch',
        'reparented': 'Placement registry mismatch', 'tilt': 'Apply scale and tilt',
        'scale': 'Apply scale and tilt', 'modifier': 'Apply modifiers',
        'shape_key': 'Apply modifiers', 'texture': 'Unsupported material graph',
        'external_library': 'Other.blend', 'missing_library': 'Missing library data'
    }.items():
        reopen(path, [])
        window = bpy.data.objects['C0_W2']
        original = window.parent
        body = next(c for c in original.children if not c.get('window'))
        if case == 'deleted':
            for item in [*original.children, original]:
                bpy.data.objects.remove(item, do_unlink=True)
        elif case == 'changed_id':
            original['project_id'] = 'VGIN:bad'
        elif case == 'detached':
            body.parent = None
        elif case == 'missing_window':
            bpy.data.objects.remove(window, do_unlink=True)
        elif case == 'reparented':
            body.parent = next(o for o in bpy.context.scene.objects if o.get('kind') == 'building' and o != original)
        elif case == 'tilt':
            original.rotation_euler.x = .1
        elif case == 'scale':
            body.scale.x = 2
        elif case == 'modifier':
            body.modifiers.new('Test', 'BEVEL')
        elif case == 'shape_key':
            body.shape_key_add(name='Basis')
        elif case == 'texture':
            tree = body.data.materials[0].node_tree
            tex = tree.nodes.new('ShaderNodeTexImage')
            tree.links.new(tex.outputs['Color'], tree.nodes['Principled BSDF'].inputs['Base Color'])
        else:
            destination = root/('Other.blend' if case == 'external_library' else 'Missing.blend')
            if case == 'external_library':
                shutil.copyfile(library, destination)
            window.data.library.filepath = bpy.path.relpath(str(destination))
        test = root/(case+'.blend')
        save(test, [])
        proof[case] = rejected(lambda: extract([test], library, []), message)
    reopen(path, [])
    window = bpy.data.objects['C0_W2']
    original = window.parent
    original.name = 'Moved assembly'
    window.name = 'Renamed placement'
    original.location.x += 2
    save(root/'moved.blend', [])
    moved = extract([root/'moved.blend'], library, [])
    proof['changed_on_move'] = changed(signatures(baseline), signatures(moved))
    require(proof['changed_on_move'] == ['VGIN:2310846'], proof)
    a, b = [next(i for i in d['instances'] if i['id'] == 'C0_W2') for d in (baseline, moved)]
    require(b['position'][0] == a['position'][0]+2 and b['position'][1:] == a['position'][1:]
            and b['yaw'] == a['yaw'] and b['parent'] == a['parent'], b)
    proof['placement_move'] = [a, b]
    require(initial == [sha(path), sha(library)] and protected_before == protected(), 'Source changed')
    print(proof)
    write_new(root/'tests.json', proof)


if __name__ == '__main__':
    main()
