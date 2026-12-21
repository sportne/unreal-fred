"""Rehearse a shape and UV edit on a copy. The artist file is only opened for reading."""
import json
import shutil
import tempfile
from pathlib import Path

import bpy
import bmesh


def check(path, seed, export, save, onto=None):
    original = export(path)
    try:
        seed(path.parent, path.stem)
    except FileExistsError:
        pass
    else:
        raise AssertionError('Reseed accepted')
    # A curb has interior vertices even when the walk is only one quad wide.
    obj = next(o for o in bpy.context.scene.objects if o['project_id'].endswith('/curb'))
    oid = obj['project_id']
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    interior = [v.index for v in bm.verts if v.is_manifold and not v.is_boundary]
    bm.free()
    index = interior[len(interior)//2]
    obj.name = 'Hand-edited curb'
    obj.data.vertices[index].co.z += .002
    obj.data.uv_layers[0].uv[0].vector.x += .125
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        copy = Path(tmp) / path.name
        shutil.copyfile(path.with_name('registry.json'), copy.with_name('registry.json'))
        save(copy)
        after = export(copy)
        assert after['changed_ids'] == [oid] and export(copy) == after
        src, dst = [x['meshes']['New'] for x in (original, after)]
        assert src['ids'] == dst['ids']
        delta = [(k, i, round(b-a, 5)) for k, row, edited in zip(src['ids'], src['tri'], dst['tri'], strict=True)
                 for i, (a, b) in enumerate(zip(row, edited, strict=True)) if a != b]
        assert all(k == oid and (i % 5, d) in {(3, .002), (4, .125)} for k, i, d in delta)
        assert {i % 5 for _, i, _ in delta} == {3, 4}
        if onto and path.stem == 'William':
            # William has one patch. A new frontage changes the patch even
            # if the particular curb vertex edited above is unchanged.
            fresh = json.loads(onto.read_bytes())['meshes']['New']
            assert fresh != src and export(path, onto)['meshes']['New'] == fresh
            try:
                export(copy, onto)
            except ValueError as error:
                assert 'Competing edit' in str(error)
            else:
                raise AssertionError('Stale William edit accepted')
            print('Verified William regeneration and conflict refusal', onto)
        elif onto:
            fresh = json.loads(onto.read_bytes())['meshes']['New']
            merged = export(copy, onto)['meshes']['New']
            assert merged['ids'] == fresh['ids']
            assert [r for k, r in zip(merged['ids'], merged['tri']) if k == oid] == [
                r for k, r in zip(dst['ids'], dst['tri']) if k == oid]
            assert all(a == b for k, a, b in zip(merged['ids'], merged['tri'], fresh['tri'], strict=True)
                       if k != oid)
            assert fresh != src and merged != fresh
            bad = Path(tmp) / (path.stem+'.json')
            fresh['tri'][fresh['ids'].index(oid)][4] += .5
            bad.write_text(json.dumps(dict(meshes=dict(New=fresh))))
            try:
                export(copy, bad)
            except ValueError as error:
                assert 'Competing edit' in str(error)
            else:
                raise AssertionError('Conflicting regeneration accepted')
            print('Verified independent regeneration and conflict refusal', onto)
        export(copy)
        obj = bpy.context.scene.objects['Hand-edited curb']
        obj['project_id'] = 'incorrect'
        invalid = copy.with_name('invalid.blend')
        save(invalid)
        try:
            export(invalid)
        except ValueError as error:
            assert 'project_id' in str(error)
        else:
            raise AssertionError('Mismatched ID accepted')
    assert export(path) == original
    print(json.dumps(dict(site=path.stem, objects=len(set(src['ids'])), triangles=len(src['tri']),
                          changed=oid, neighbors_unchanged=len(set(src['ids']))-1, vertex=index,
                          edit_m=.002, uv_offset=.125, repeat_identical=True, source_untouched=True,
                          reseed_rejected=True, bad_id_rejected=True)))
