"""Use the checked Landscape 01 ISM path in the isolated Landscape 02 copy."""
import hashlib
import importlib.util
from pathlib import Path

import unreal as u


def process(install):
    here = Path(__file__).resolve()
    base = here.parents[2] / 'Saved/landscape2'
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root == (base / 'world/region').resolve()
    spec = importlib.util.spec_from_file_location('tree_02_import', here.with_name('landscape_tree_ue.py'))
    lib = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lib)
    lib.BASE, lib.OUT = base, base / 'trees'
    # Inset only the visible flares on the sloping bank. Collider centers and
    # ground probes retain the exact surface elevation of the editable point.
    original_groups = lib.groups
    def groups(rows):
        ground = original_groups(rows)
        visible = original_groups([dict(r,z=r['z']-r['sink_m']) for r in rows])
        return {key: (ground[key] if key[1]=='Cylinder' else visible[key]) for key in ground}
    lib.groups = groups
    lib.guard()
    audit = lib.read('audit')
    assert hashlib.sha256((lib.OUT/'authored.json').read_bytes()).hexdigest() == audit['source']
    # Both canopy actors have already been reviewed and shipped in the staged parent.
    actors = {a.get_actor_label():a for a in lib.A.get_all_level_actors()}
    for area, count in [('C1', 1032), ('C2', 7488)]:
        c = actors['SM_WP_'+area+'_trees_pass'].root_component
        assert c.static_mesh.get_num_triangles(0) == count and c.is_visible()
        if area == 'C2':
            assert lib.E.get_metadata_tag(c.static_mesh,'LandscapeTreePreview') == audit['proxy']
    report = lib.process(install)
    live = [a.get_actor_label() for a in lib.A.get_all_level_actors()
            if a.get_actor_label().startswith(lib.PREFIX)]
    assert sorted(live) == sorted(report)
    return report


def install():
    return process(True)


def verify():
    return process(False)
