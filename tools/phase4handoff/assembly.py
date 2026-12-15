"""Phase 4C Blender 5.2 experiment. One editable assembly per tile, stable per-object ranges."""
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from time import perf_counter

import bpy

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'Saved/phase4c/c0/v2'
CROSSING = WORK.parent/'crossing'
CROSSING_B4 = WORK.parent/'crossing_b4'
C1_WORK = ROOT/'Saved/phase4c/c1/blender'
C1_REVISION = ROOT/'Saved/phase4c/c1/revision/blender'
C1_SOURCE = ROOT/'Art/World/WilliamPilot'
FROZEN = ROOT / 'Saved/phase4c/builds/iso_a'
LIBRARY = ROOT / 'Art/Library/Architecture.blend'
BUILDINGS = {'building', 'building_provisional'}
AREAS = ROOT/'Art/World'
AREA_ID = r'C[1-9][0-9]*'


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(doc):
    return json.dumps(doc, allow_nan=False, sort_keys=True, separators=(',', ':'))


def stamp(doc):
    return hashlib.sha256(encode(doc).encode()).hexdigest()


def write_new(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as out:
        out.write(encode(doc))


def sandbox(path):
    for root in (WORK, CROSSING, CROSSING_B4, C1_WORK, C1_REVISION):
        if path.resolve() == path and path.is_relative_to(root):
            return root
    work = area_work(path)
    if work:
        return work
    raise ValueError(f'Outside trial folders: {path}')


def area_work(path):
    base=ROOT/'Saved/phase4c'
    if path.resolve()==path and path.is_relative_to(base):
        parts=path.relative_to(base).parts
        if len(parts)>=2 and re.fullmatch(r'c[1-9][0-9]*',parts[0]) and parts[1]=='blender':
            return base/parts[0]/'blender'


def artist_scene(path):
    return path.parent.parent==AREAS and path.name==path.parent.name+'.blend' and path.resolve()==path


def center(tile):
    if re.fullmatch(r'C3[0-9]{2}',tile) and tile!='C399':
        n=int(tile[2:])
        require(n<36,tile)
        return ((n%6-3)*2000+1000,(n//6-3)*2000+1000,0)
    if tile=='barriers' or re.fullmatch(AREA_ID,tile):
        return (0, 0, 0)
    return tuple(int(x)*500 + 250 for x in tile.split('_')) + (0,)


def digits(coords):
    return [round(v, 6) for v in coords]


def collection(parent, name):
    result = bpy.data.collections.new(name)
    parent.children.link(result)
    return result


def object_in(group, name, mesh=None):
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    return obj


def records(tile):
    """Unpack ranges without welding unrelated buildings or deriving identity from list position."""
    for m in tile['meshes']:
        cursor = 0
        for src in m['objects']:
            start = src['face_start']
            cursor += src['face_count']
            require(start == cursor - src['face_count'], (m['name'], start, cursor))
            tris = m['faces'][start:cursor]
            require(len(tris) == src['face_count'], src)
            indices = sorted({i for tri in tris for i in tri})
            remap = {idx: i for i, idx in enumerate(indices)}
            points = [m['vertices'][i] for i in indices]
            faces = [tuple(remap[i] for i in tri) for tri in tris]
            # Fascia and barrier ribbons may explicitly contain the reversed side.
            # Blender rejects identical vertex sets, so keep the back as a separate sheet.
            seen, back = {}, {}
            for j, face in enumerate(faces):
                key = tuple(sorted(face))
                if key in seen:
                    a, b, c = seen[key]
                    require(face in ((a,c,b), (c,b,a), (b,a,c)), ('Repeated front', src))
                    for v in face:
                        if v not in back:
                            back[v] = len(points)
                            points.append(points[v])
                    faces[j] = tuple(back[v] for v in face)
                else:
                    seen[key] = face
            yield m, src, points, faces
        require(cursor == len(m['faces']), m['name'])


def seed(src, path, log, run, selected_ids=None):
    if path.exists() or path.is_symlink():
        raise FileExistsError(f'Refusing to seed over {path}')
    sandbox(run)
    require(path.resolve().is_relative_to(run) and path.resolve() == path, path)
    data = read(src)
    tile = data['tile']
    pilot = area_work(run)
    if pilot and pilot.parent.name=='c3':
        require(re.fullmatch(r'C3[0-9]{2}',tile) and data['pivot']==list(center(tile)),tile)
    else:
        require(tile == pilot.parent.name.upper() if pilot else re.fullmatch(r'[+-]\d+_[+-]\d+|barriers', tile), tile)
    registry = run/'registry'/f'{tile}.json'
    if registry.exists():
        raise FileExistsError(f'Tile {tile} already registered in {run}')
    manifest = read(src.parent.parent/'manifest.json')
    require(manifest['tiles'][src.name]['sha256'] == sha(src), src)
    if pilot:
        stage = {'fingerprint': manifest['revision']}
    else:
        stage = read(src.parents[2]/'.pipeline/greybox.json')
        require(stage['outputs']['greybox/tiles/'+src.name] == sha(src), src)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'T_' + tile
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene['source_sha256'] = sha(src)
    scene['tile'] = tile
    scene['frame'] = data['frame']
    scene['generator'] = 'phase4c.'+pilot.parent.name+'_surface' if pilot else manifest.get('generator','phase4c.greybox')
    scene['generator_revision'] = stage['fingerprint']
    scene['seed_script_sha256'] = sha(Path(__file__))
    expected = {}
    layers = {}
    ids = set()
    for m, src_obj, points, faces in records(data):
        oid, kind = src_obj['id'], m['kind']
        if selected_ids is not None and oid not in selected_ids:
            continue
        require(oid not in ids, oid)
        ids.add(oid)
        building = kind in BUILDINGS
        layer = 'Buildings' if building else kind.replace('_', ' ').title()
        if not points:
            layer = 'No geometry • unresolved position'
        if layer not in layers:
            layers[layer] = collection(scene.collection, layer)
        group = collection(layers[layer], oid) if building else layers[layer]
        root = object_in(group, oid)
        root.empty_display_size = 0.4
        root['project_id'] = oid
        root['source_json'] = encode(dict(src_obj, source_mesh=src_obj.get('source_mesh',m['name']),
                                          source_collision=m['collision']))
        root['kind'] = kind
        expected[oid] = dict(source=stamp(root['source_json']), kind=kind, empty=not points)
        root['collision'] = src_obj['zone'] == 'play' if building else bool(m['collision'])
        root['visible'] = m['visible']
        if not points:
            root['missing_geometry'] = True
            root.hide_select = True
            root.hide_viewport = True
            root.location = (*center(tile)[:2], src_obj.get('base_m', 0))
            continue
        x, y, z = zip(*points)
        root.location = ((min(x)+max(x))/2, (min(y)+max(y))/2, min(z))
        mesh = bpy.data.meshes.new('Body ' + oid)
        verts = [tuple(c - anchor for c, anchor in zip(p, root.location)) for p in points]
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        require(not mesh.validate(), f'Invalid input topology for {oid}')
        mat_name = ('M_WP_' if pilot else 'M_C0_') + kind
        mat = bpy.data.materials.get(mat_name)
        if mat is None:
            mat = bpy.data.materials.new(mat_name)
            mat.diffuse_color = (*m['color'], 1)
            mat.roughness = 0.87
            shader = mat.node_tree.nodes['Principled BSDF']
            shader.inputs['Base Color'].default_value = mat.diffuse_color
            shader.inputs['Roughness'].default_value = mat.roughness
        mesh.materials.append(mat)
        body = object_in(group, mesh.name, mesh)
        body.parent = root
        body['placement_id'] = oid + '/body'
        if not root['visible']:
            body.display_type = 'WIRE'
            body.hide_render = True

    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.region_3d.view_location = (*center(tile)[:2], 25)
            space.region_3d.view_distance = 12000 if tile=='C399' else 2600 if len(tile)==4 else 620
            space.clip_end = 30000 if tile=='C399' else 5000
            space.shading.color_type = 'MATERIAL'
            space.overlay.show_extras = False
            space.overlay.show_relationship_lines = False
    require(selected_ids is None or ids == set(selected_ids), 'Missing source IDs in '+tile)
    # Exclusive creation reserves this tile before any .blend write, even after a rename.
    write_new(registry, dict(tile=tile, path=path.relative_to(run).as_posix(), ids=expected,
                            revision=stage['fingerprint'], source_sha256=sha(src),
                            script_sha256=scene['seed_script_sha256']))
    save(path, log)


def save(path, log):
    folder = sandbox(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    start = perf_counter()
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path)), path)
    log.append(dict(save=str(path.relative_to(folder)), seconds=perf_counter()-start, bytes=path.stat().st_size))


def reopen(path, log):
    # Only open the persistent artist source for reading. save() remains restricted to Saved/.
    folder = path.parent if artist_scene(path) else sandbox(path)
    require(path.resolve() == path, path)
    start = perf_counter()
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False), path)
    log.append(dict(open=str(path.relative_to(folder)), seconds=perf_counter()-start, bytes=path.stat().st_size))


def check_link(block, library):
    require(block and not block.is_missing and block.library, 'Missing library data')
    name = block.library.filepath
    require(name.startswith('//') and Path(bpy.path.abspath(name)).resolve() == library.resolve(), name)
    if library == LIBRARY:
        require(artist_scene(Path(bpy.data.filepath)) and library.resolve()==library,
                'Production library is read-only and only valid for the artist scene')
    else:
        require(library.is_relative_to(WORK) and library.resolve() == library and
                not library.samefile(LIBRARY), 'Unsafe library link')


def material(mat, library):
    require(mat and not mat.is_missing, 'Unresolved material')
    if mat.library:
        check_link(mat, library)
    require(bool(mat.library) != mat.name.startswith(('M_C0_', 'M_WP_')), 'Material namespace collision '+mat.name)
    outputs = [n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
    require(len(outputs) == 1 and outputs[0].inputs['Surface'].is_linked, 'Unconnected material '+mat.name)
    shader = outputs[0].inputs['Surface'].links[0].from_node
    links = [(i.name, i.links[0].from_node.type) for i in shader.inputs if i.is_linked]
    # The C0 transfer intentionally omits two known procedural normal maps.
    allowed = [('Normal', 'BUMP')] if mat.library and mat.name in ('Stone','Brick0') else []
    require(shader.type == 'BSDF_PRINCIPLED' and links == allowed,
            'Unsupported material graph '+mat.name)
    return digits([*shader.inputs['Base Color'].default_value[:3],
                   shader.inputs['Roughness'].default_value, shader.inputs['Metallic'].default_value])


def transform(obj):
    loc, rot, scale = obj.matrix_world.decompose()
    e = rot.to_euler()
    require(max(abs(x-1) for x in scale) < 1e-5 and abs(e.x)+abs(e.y) < 1e-5,
            'Apply scale and tilt on ' + obj.name)
    return digits(loc), round(math.degrees(e.z), 5)


def append_geometry(mesh, body, pivot, materials, library):
    require(not body.modifiers and not body.data.shape_keys, 'Apply modifiers and shape keys on ' + body.name)
    source = body.data
    slots = []
    for slot in body.material_slots:
        mat = slot.material
        record = material(mat, library)
        require(materials.setdefault(mat.name, record) == record, mat.name)
        if mat.name not in mesh['materials']:
            mesh['materials'].append(mat.name)
        slots.append(mesh['materials'].index(mat.name))
    start = len(mesh['vertices'])
    if pivot is None:
        mesh['vertices'].extend(digits(v.co) for v in source.vertices)
    else:
        # Float32 world-space multiplication here would lose sub-mm detail far from the origin.
        loc, yaw = transform(body)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        dx, dy, dz = (a-b for a, b in zip(loc, pivot))
        mesh['vertices'].extend(digits((dx+c*x-s*y, dy+s*x+c*y, dz+z))
                                for x, y, z in (v.co for v in source.vertices))
    source.calc_loop_triangles()
    for t in source.loop_triangles:
        require(t.area > 1e-10, body.name)
        mesh['faces'].append([i+start for i in t.vertices])
        mesh['slots'].append(slots[t.material_index])


def empty_mesh(name, kind, tile, visible, collision):
    return dict(name=name, kind=kind, tile=tile, visible=bool(visible), collision=bool(collision),
                vertices=[], faces=[], materials=[], slots=[], objects=[])


def check_registry(run, scene, tile):
    record = read(run/'registry'/f'{tile}.json')
    require(record['tile'] == tile and record['revision'] == scene['generator_revision'] and
            record['source_sha256'] == scene['source_sha256'] and
            record['script_sha256'] == scene['seed_script_sha256'], 'Seed identity mismatch '+tile)
    roots = {}
    placements = {}
    for obj in scene.objects:
        if obj.type == 'EMPTY':
            oid = obj['project_id']
            require(oid not in roots, f'Missing or duplicate ID {oid}')
            roots[oid] = dict(source=stamp(obj['source_json']), kind=obj['kind'], empty=bool(obj.get('missing_geometry')))
        else:
            pid = obj['placement_id']
            require(pid not in placements and obj.parent and obj.parent.name in scene.objects,
                    'Detached or duplicate part '+pid)
            placements[pid] = [obj.parent['project_id'], bool(obj.get('window') or obj.get('library_part'))]
    expected = record['ids']
    diff = [i for i in roots.keys() | expected.keys() if roots.get(i) != expected.get(i)]
    require(not diff, f'Root registry mismatch {tile} {sorted(diff)}')
    required = {oid+'/body': [oid, False] for oid, rec in expected.items() if not rec['empty']}
    divisions = {}
    path = run/'registry/divisions.json'
    if re.fullmatch(AREA_ID,tile) and (path.exists() or 'division_sha256' in scene):
        require(path.is_file(), 'Missing reviewed divisions')
        roster = read(path)
        require(scene.get('division_sha256')==stamp(roster) and roster['tile']==tile and
                roster['identity_sha256']==stamp(record), 'Stale division registry')
        divisions = roster['parents']
        for oid, item in divisions.items():
            require(expected[oid]['kind'] in BUILDINGS and item['retired']==oid+'/body'
                    and len(item['children'])>=2, oid)
            del required[item['retired']]
            for child in item['children']:
                pid = child['id']
                require(pid.startswith(oid+'/C') and pid not in required, pid)
                required[pid] = [oid, False]
    edits = run/'registry/placements.json'
    if edits.exists():
        extra = read(edits).get(tile, {})
        require(not (extra.keys() & required.keys()) and
                not any(k+'/body' in extra for k in divisions), 'Conflicting placement registration')
        required.update(extra)
    diff = [i for i in required.keys() | placements.keys() if required.get(i) != placements.get(i)]
    require(not diff, f'Placement registry mismatch {tile} {sorted(diff)}')
    return divisions


def close_shell(mesh, oid, first, first_vertex):
    """Weld exactly coincident siblings in this parent only. Fail closed on a torn riser."""
    vertices = mesh['vertices']
    lookup, remap = {}, []
    for point in vertices[first_vertex:]:
        remap.append(lookup.setdefault(tuple(point), first_vertex+len(lookup)))
    vertices[first_vertex:] = [list(v) for v in lookup]
    edges, triangles = Counter(), set()
    volume6 = 0
    for j in range(first, len(mesh['faces'])):
        face = [remap[i-first_vertex] for i in mesh['faces'][j]]
        key = tuple(sorted(face))
        require(len(set(face))==3 and key not in triangles, 'Duplicate or collapsed triangle '+oid)
        triangles.add(key)
        mesh['faces'][j] = face
        edges.update(zip(face, face[1:]+face[:1]))
        (a,b,c),(d,e,f),(g,h,i) = (vertices[k] for k in face)
        volume6 += a*(e*i-f*h)+b*(f*g-d*i)+c*(d*h-e*g)
    require(volume6>0 and all(n==1 and edges[y,x]==1 for (x,y),n in edges.items()),
            'Open or inconsistent division shell. Edit all shared seam vertices together on '+oid)


def extract(paths, library, log, regroup=False, *, pilot_root=None):
    """The open .blend data is authoritative. Source geography is never reread here."""
    batches, mats, instances, missing, ids, inputs = {}, {}, [], [], set(), {}
    run = pilot_root or library.parents[2]
    if run.parent==AREAS:
        require(run.resolve()==run and library==LIBRARY, run)
    else:
        sandbox(run)
    prefix = 'SM_WP_' if pilot_root else 'SM_C0_'

    def claim(oid):
        require(oid and oid not in ids, f'Missing or duplicate ID {oid}. Give duplicates a new ID.')
        ids.add(oid)

    for path in paths:
        require(path.is_relative_to(run), path)
        reopen(path, log)
        scene = bpy.context.scene
        tile = scene['tile']
        require(bool(pilot_root) == bool(re.fullmatch(AREA_ID,tile)), tile)
        require(tile not in inputs and scene.unit_settings.scale_length == 1, tile)
        inputs[tile] = scene['source_sha256']
        children={}
        for obj in scene.objects:
            require((obj.type == 'EMPTY' and obj.get('project_id') and obj.parent is None) or
                    (obj.type == 'MESH' and obj.get('placement_id') and obj.parent and obj.parent.get('project_id')),
                    'Unregistered object ' + obj.name)
            if obj.parent:
                children.setdefault(obj.parent['project_id'],[]).append(obj)
        divisions = check_registry(run, scene, tile)
        roots = sorted((o for o in scene.objects if o.type == 'EMPTY'), key=lambda o: o['project_id'])
        for root in roots:
            oid, kind = root['project_id'], root['kind']
            claim(oid)
            src = json.loads(root['source_json'])
            src['source_id'] = src.pop('id')
            src['source_start'] = src.pop('face_start')
            src['source_count'] = src.pop('face_count')
            if root.get('missing_geometry'):
                require(not root.children, 'Resolve missing_geometry flag on ' + oid)
                missing.append(dict(id=oid, tile=tile, kind=kind, collision=bool(root['collision']), **src))
                continue
            collision = bool(root['collision'])
            visible = bool(root['visible'])
            if kind in BUILDINGS:
                require(collision == (src['zone'] == 'play'), oid)
            suffix = str(int(stamp(oid)[:2], 16) % 2) if regroup and kind in BUILDINGS else ''
            name = prefix + tile.replace('-', 'n').replace('+', 'p') + '_' + kind
            name += ('_block' if collision else '_pass') + ('' if visible else '_hidden') + suffix
            require(re.fullmatch('[A-Za-z0-9_]+', name), name)
            pivot = center(tile)
            if name not in batches:
                batches[name] = empty_mesh(name, kind, tile, visible, collision)
                instances.append(dict(id=name, name=name, mesh=name, position=list(pivot), yaw=0))
            mesh = batches[name]
            pos, yaw = transform(root)
            first = len(mesh['faces'])
            first_vertex = len(mesh['vertices'])
            parts = []
            for child in sorted(children.get(oid,()), key=lambda o: o['placement_id']):
                pid = child['placement_id']
                claim(pid)
                if child.get('window') or child.get('library_part'):
                    part = child.data
                    if part.library:
                        check_link(part, library)
                        if pilot_root:
                            require(part.name in read(ROOT/'data/library.json')['meshes'], part.name)
                    else:
                        require(part.name.startswith(prefix) and part.users == 1, part.name)
                    for mat in part.materials:
                        check_link(mat, library)
                    window = empty_mesh(part.name, child.get('library_part','window'), 'library',
                                        True, child.get('collision', True))
                    append_geometry(window, child, None, mats, library)
                    require(batches.setdefault(part.name, window) == window, part.name)
                    wp, wy = transform(child)
                    instances.append(dict(id=pid, name=pid, parent=oid, mesh=part.name, position=wp, yaw=wy))
                else:
                    require(not child.data.library, child.name)
                    if oid in divisions:
                        require(child.get('division_id')==pid and child.data.users==1 and
                                len(child.data.polygons)>0, 'Invalid division child '+pid)
                    begin = len(mesh['faces'])
                    append_geometry(mesh, child, pivot, mats, library)
                    parts.append(dict(id=pid, start=begin, count=len(mesh['faces'])-begin))
            count = len(mesh['faces'])-first
            require(count > 0, oid)
            if oid in divisions:
                close_shell(mesh, oid, first, first_vertex)
            mesh['objects'].append(dict(id=oid, pivot=pos, yaw=yaw, start=first, count=count, parts=parts, **src))
    return dict(schema='c0-v1', inputs=inputs, materials=mats, meshes=list(batches.values()),
                instances=instances, missing=missing)
