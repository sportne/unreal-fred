"""R8g streams the R8e sections. R8h keeps the same visuals resident.

Set R8G_MODE, R8H_MODE or R8I_MODE to probe, install, verify in separate UE
Python commandlets. R8h leaves the existing World Partition grid untouched.
The two R8perf terrain actors retain their original continuous collision.
"""
from pathlib import Path
import json
import math
import os
import sys

import unreal as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ue_terrain_batch as terrain

VARIANT, = [v for v in ('R8g', 'R8h', 'R8i') if v.upper() + '_MODE' in os.environ]
RESIDENT = VARIANT == 'R8h'
ROOT = Path(__file__).resolve().parents[3] / 'Saved/regional-rollout' / VARIANT
TRIAL = ROOT.parent / 'R8e/full'
MODE = os.environ[VARIANT.upper() + '_MODE']
INSTALL = MODE == 'install'
GRID = 'None' if RESIDENT else 'TerrainGrid'
TAG = 'R8hTerrain' if RESIDENT else 'R8gTerrain'
PREFIX = TAG + '_'
# R8e preserves triangles across 250 m boundaries. The largest piece has
# sqrt(XY bounds area) = 251.732 m. Allow location placement for all of them
# without shrinking render bounds or changing the original Buildings grid.
SIZE, RANGE = 25200, 100000
W = u.WorldPartitionBlueprintLibrary
A = u.get_editor_subsystem(u.EditorActorSubsystem)
L = u.get_editor_subsystem(u.LevelEditorSubsystem)


def read(p):
    return json.loads(p.read_bytes())


def write(name, value):
    (ROOT / (name + '.json')).write_text(json.dumps(value, sort_keys=True, indent=2))


def collect():
    source = read(TRIAL / 'source.json')
    batches = read(TRIAL / 'verified_batches.json')
    pieces = read(ROOT / 'pieces.json')
    assert len(pieces) == 120 and batches.keys() == terrain.COUNTS.keys()
    meshes, sections = {}, {}
    for parent, row in sorted(batches.items()):
        tile = parent.split('_')[2]
        offset = source[parent]['origin']
        for path, counts in sorted(row.items()):
            key = int(path[-2:])
            label = f'{PREFIX}{tile}_{key:02d}'
            disk = path.split('.')[0].replace('/Game/', 'Content/') + '.uasset'
            assert disk in pieces
            sm = u.load_asset(path)
            assert [sm.get_num_triangles(0), sm.get_num_vertices(0)] == counts
            assert terrain.build_settings(sm).get_editor_property('use_full_precision_u_vs')
            box = sm.get_bounding_box()
            lo = [v + d for v, d in zip(box.min.to_tuple(), offset)]
            hi = [v + d for v, d in zip(box.max.to_tuple(), offset)]
            center = [(v+w)*.5 for v, w in zip(lo, hi)]
            edge = math.sqrt((hi[0]-lo[0])*(hi[1]-lo[1]))
            sections[label] = dict(mesh=path, origin=offset, parent=parent, counts=counts,
                                   lo=lo, hi=hi, center=center, size=edge)
            meshes[label] = sm
    assert len(meshes) == 120
    return source, sections, meshes


def grid():
    spatial, = [obj for obj in u.ObjectIterator(u.WorldPartitionRuntimeSpatialHash)
                if obj.get_path_name().startswith(terrain.LEVEL + '.')]
    grids = list(spatial.get_editor_property('grids'))
    # R8i appends terrain to the exact R8d grid configuration.
    existing = read(ROOT.parent / 'R8d/owners.json')['grids'] if VARIANT == 'R8i' else [grids[0].export_text()]
    assert len(grids) == len(existing) + int(not INSTALL and not RESIDENT)
    baseline = grids[0].export_text()
    assert 'GridName="Buildings",CellSize=60000,LoadingRange=100000.' in baseline
    if RESIDENT:
        return [baseline]
    if INSTALL:
        g = u.SpatialHashRuntimeGrid()
        for k, v in dict(grid_name=GRID, cell_size=SIZE, loading_range=RANGE,
                         block_on_slow_streaming=True,
                         debug_color=u.LinearColor(.3, .6, .15, 1)).items():
            g.set_editor_property(k, v)
        spatial.modify()
        spatial.set_editor_property('grids', grids + [g])
        grids = list(spatial.get_editor_property('grids'))
    assert [g.export_text() for g in grids[:-1]] == existing
    g = grids[-1]
    assert str(g.get_editor_property('grid_name')) == GRID
    assert g.get_editor_property('cell_size') == SIZE
    assert g.get_editor_property('loading_range') == RANGE
    assert g.get_editor_property('block_on_slow_streaming')
    assert g.get_editor_property('origin').to_tuple() == (0, 0)
    assert 'HLODLayer=None' in g.export_text()
    return [v.export_text() for v in grids]


def spawn(label, row, mesh, parent):
    a = A.spawn_actor_from_class(u.StaticMeshActor, u.Vector(*row['origin']), u.Rotator())
    a.set_actor_label(label)
    a.set_editor_property('tags', [u.Name(TAG), u.Name(label)])
    a.set_editor_property('enable_auto_lod_generation', False)
    if not RESIDENT:
        a.set_editor_property('runtime_grid', GRID)
    a.set_editor_property('is_spatially_loaded', not RESIDENT)
    c = a.static_mesh_component
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    c.set_editor_property('component_tags', [u.Name(label)])
    c.set_editor_property('override_materials', list(parent.get_editor_property('override_materials')))
    c.set_editor_property('generate_overlap_events', False)
    c.set_collision_profile_name('NoCollision')
    return a


def assemble(source, sections, meshes):
    grids = grid()
    descs = {str(d.label): d for d in W.get_actor_descs()
             if str(d.label) in source or str(d.label).startswith(PREFIX)}
    assert descs.keys() == (source.keys() if INSTALL else source.keys() | sections.keys())
    W.load_actors([d.guid for d in descs.values()])
    actors = {a.get_actor_label(): a for a in A.get_all_level_actors() if a.get_actor_label() in descs}
    assert actors.keys() == descs.keys()
    packages, owners, cells = [], {}, set()
    for label, row in source.items():
        actor = actors[label]
        parent = actor.root_component
        assert not descs[label].is_spatially_loaded and actor.get_actor_enable_collision()
        assert parent.static_mesh.get_path_name() == row['mesh']
        assert list(parent.get_world_location().to_tuple()) == row['origin']
        settings = terrain.check(parent, parent)
        assert settings['materials'] == row['settings']['materials']
        if INSTALL:
            assert settings == row['settings']
            actor.modify()
            parent.modify()
            parent.set_visibility(False, False)
            parent.set_hidden_in_game(True, False)
            parent.set_cast_shadow(False)
            packages.append(actor.get_package())
        assert not parent.get_editor_property('visible') and parent.get_editor_property('hidden_in_game')
        assert not parent.get_editor_property('cast_shadow')
    for label, row in sorted(sections.items()):
        parent = actors[row['parent']].root_component
        mesh = meshes[label]
        expected = source[row['parent']]['settings']
        a = spawn(label, row, mesh, parent) if INSTALL else actors[label]
        assert a.get_editor_property('is_spatially_loaded') == (not RESIDENT)
        assert str(a.get_editor_property('runtime_grid')) == GRID
        assert not a.get_editor_property('enable_auto_lod_generation')
        assert [str(v) for v in a.get_editor_property('tags')] == [TAG, label]
        c = a.static_mesh_component
        assert c.static_mesh == mesh and c.get_world_location() == parent.get_world_location()
        assert c.get_world_scale() == u.Vector(1, 1, 1)
        assert c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
        assert c.get_editor_property('bounds_scale') == 1
        assert c.get_editor_property('mobility') == u.ComponentMobility.STATIC
        assert [str(s) for s in c.get_material_slot_names()] == terrain.SLOTS
        assert [c.get_material(i).get_path_name() for i in range(5)] == expected['materials']
        assert {k: c.get_editor_property(k) for k in terrain.FLAGS} == expected['flags']
        assert terrain.build_settings(mesh).export_text() == terrain.build_settings(parent.static_mesh).export_text()
        owners[label] = dict(source=a.get_path_name(), package=a.get_package().get_name(),
                             mesh=mesh.get_path_name())
        if INSTALL:
            packages.append(a.get_package())
        else:
            assert descs[label].is_spatially_loaded == (not RESIDENT)
        if RESIDENT:
            continue
        assert row['size'] <= SIZE
        cell = tuple(math.floor(v / SIZE) for v in row['center'][:2])
        assert cell not in cells
        cells.add(cell)
        owners[label]['cell'] = list(cell)
        if not INSTALL:
            b = descs[label].bounds
            assert (b.max.x-b.min.x)*(b.max.y-b.min.y) <= SIZE**2, (label, b)
            assert tuple(math.floor((v+w)*.5/SIZE) for v,w in zip(b.min.to_tuple()[:2], b.max.to_tuple()[:2])) == cell
    record = dict(grids=grids, groups=owners)
    if INSTALL:
        assert len(packages) == 122
        if not RESIDENT:
            assert L.save_current_level()
        assert u.EditorLoadingAndSavingUtils.save_packages(packages, False)
        write('owners', record)
    else:
        assert read(ROOT / 'owners.json') == record
    report = dict(actors=len(owners), addresses=len(cells),
                  triangles=sum(row['counts'][0] for row in sections.values()),
                  vertices=sum(row['counts'][1] for row in sections.values()))
    if not RESIDENT:
        report.update(grid_size=SIZE, loading_range=RANGE)
    assert report['triangles'] == 1059788 and report['vertices'] == 2764698, report
    write(MODE, report)
    u.log(VARIANT + ' ' + str(report))


def main():
    assert __debug__ and MODE in ('probe', 'install', 'verify')
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT / 'region'
    assert read(ROOT / 'stage.json')['independent']
    assert L.load_level(terrain.LEVEL)
    source, sections, meshes = collect()
    write('bounds', sections)
    if MODE == 'probe':
        write('probe', dict(max_pitch_cm=max(row['size'] for row in sections.values())))
        return
    assemble(source, sections, meshes)


if __name__ == '__main__':
    main()
