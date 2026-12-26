"""R8a tree range experiment, run in an independent copy of the R5a release."""
import hashlib
import json
import os
from pathlib import Path
import sys

import unreal as u

root = Path(__file__).resolve().parents[3] / "Saved/regional-rollout"
here = root / "R8a"
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert __debug__ and project == here / "region"
stage = json.loads((here / "stage.json").read_bytes())
assert stage["independent"] and stage["source"] == "R5a-542b193fdc8c338f"
sys.path.insert(0, str(root / "R5a"))
from components import add

mode = os.environ["R8A_MODE"]
assert mode in ("install", "verify")
install = mode == "install"
art = here / "art"
E, M, W = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.WorldPartitionBlueprintLibrary
mp = u.MaterialProperty
tools = u.AssetToolsHelpers.get_asset_tools()
base = "/Game/RegionalVegetation"
folder = base + "/Intermediate"
level = "/Game/World/Regional/L_RegionalStream"
near, far = 11000, 55000
version = f"StemXYZ_{near}_{far}"
clip = 0.35


def node(mat, kind, x, y, **attrs):
    n = M.create_material_expression(mat, getattr(u, "MaterialExpression"+kind), x, y)
    for key, value in attrs.items():
        n.set_editor_property(key, value)
    return n


def link(src, dest, pin="", output=""):
    assert M.connect_material_expressions(src, output, dest, pin), (src, dest, pin)


def space(name):
    t = u.MaterialPositionTransformSource
    return getattr(t, next(k for k in dir(t) if k.upper() in (name, "TRANSFORMPOSSOURCE_"+name)))


def visibility(mat, kind):
    # All three representations use the same pivot. The adjacent masks agree
    # at the threshold even when the crown centres differ by several metres.
    zero = node(mat, "Constant3Vector", -2000, 250, constant=u.LinearColor(0,0,0,1))
    stem = node(mat, "TransformPosition", -1800, 250, transform_source_type=space("INSTANCE"),
                transform_type=space("WORLD"))
    link(zero, stem)
    dist = node(mat, "Distance", -1600, 250)
    link(stem, dist, "A")
    link(node(mat, "CameraPositionWS", -1800, 450), dist, "B")

    def outside(limit, y):
        div = node(mat, "Divide", -1400, y, const_b=float(limit))
        link(dist, div, "A")
        sat = node(mat, "Saturate", -1210, y)
        link(div, sat)
        step = node(mat, "Floor", -1030, y)
        link(sat, step)
        return step

    if kind == "Mid":
        value = node(mat, "Subtract", -840, 300)
        link(outside(near, 200), value, "A")
        link(outside(far, 450), value, "B")
    elif kind == "Far":
        value = outside(far, 250)
    else:
        value = node(mat, "OneMinus", -840, 300)
        link(outside(near, 250), value)
    interp = node(mat, "VertexInterpolator", -640, 300)
    link(value, interp)
    return interp


def finish_mask(mat, kind, tex=None):
    weight = visibility(mat, kind)
    if tex:
        mask = node(mat, "Multiply", -300, 260)
        link(tex, mask, "A", "A")
        link(weight, mask, "B")
    elif kind == "Leaf":
        # Replace only the visibility input. Preserve the original leaf cutout.
        mask = M.get_material_property_input_node(mat, mp.MP_OPACITY_MASK)
        assert isinstance(mask, u.MaterialExpressionMultiply)
        assert isinstance(M.get_inputs_for_material_expression(mat, mask)[1], u.MaterialExpressionOneMinus)
        link(weight, mask, "B")
    else:
        mask = weight
    assert M.connect_material_property(mask, "", mp.MP_OPACITY_MASK)
    E.set_metadata_tag(mat, "Handoff", version)
    assert E.save_loaded_asset(mat, False)


def shade_cards(mat, sample):
    # Baked sprays with a common upward normal receive full sun. Restore the
    # darker canopy interiors and the broad tonal range of the source trees.
    brightness = node(mat, "LinearInterpolate", -600, -640, const_a=.19, const_b=.64)
    link(node(mat, "PerInstanceRandom", -840, -650), brightness, "Alpha")
    tint = node(mat, "Multiply", -320, -480)
    link(sample, tint, "A", "RGB")
    link(brightness, tint, "B")
    assert M.connect_material_property(tint, "", mp.MP_BASE_COLOR)


def cards_material():
    task = u.AssetImportTask()
    for key, value in dict(filename=str(art/"atlas.png"), destination_path=folder,
                           automated=True, save=False, factory=u.TextureFactory()).items():
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    tex, = task.get_objects()
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property("alpha_coverage_thresholds", u.Vector4(0,0,0,clip))
    tex.set_editor_property("do_scale_mips_for_alpha_coverage", True)
    assert E.save_loaded_asset(tex, False)
    mat = tools.create_asset("M_Tree_Mid", folder, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("blend_mode", u.BlendMode.BLEND_MASKED)
    mat.set_editor_property("opacity_mask_clip_value", clip)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    mat.set_editor_property("tangent_space_normal", False)
    sample = node(mat, "TextureSample", -900, -380, texture=tex)
    # Use a common upwards normal so the two faces of a card and all crossed
    # planes have the same response as the sun moves across the sky.
    normal = node(mat, "Constant3Vector", -450, 0, constant=u.LinearColor(0,0,1,1))
    assert M.connect_material_property(normal, "", mp.MP_NORMAL)
    shade_cards(mat, sample)
    assert M.connect_material_property(node(mat,"Constant",-450,-160,r=.92), "", mp.MP_ROUGHNESS)
    assert M.connect_material_property(node(mat,"Constant",-450,-240,r=.05), "", mp.MP_SPECULAR)
    finish_mask(mat, "Mid", sample)
    return mat


def create_mesh(path, row, mat):
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = [u.Vector(*p) for p in row["verts"]]
    b.uv0 = [u.Vector2D(*p) for p in row["uv"]]
    b.triangles = [u.IntVector(*p) for p in row["faces"]]
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(b)
    dm.set_per_face_normals()
    opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_collision = False
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    sm, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    assert result == u.GeometryScriptOutcomePins.SUCCESS
    sm.set_material(0, mat)
    assert E.save_loaded_asset(sm, False)
    return sm


spec = json.loads((art / "meshes.json").read_bytes())
assert set(spec) == {"SM_Fred_"+k for k in ("BroadTree","StreetTree","TallWood","MatureShade")}
materials = {k:u.load_asset(base+"/M_Tree_"+k) for k in ("Leaf","Bark","Far")}
if install:
    assert not E.does_asset_exist(folder+"/M_Tree_Mid")
    materials["Mid"] = cards_material()
    for kind in ("Leaf","Bark","Far"):
        mat = materials[kind]
        assert E.get_metadata_tag(mat, "Handoff") == "TreeXY_750m_01"
        mat.modify()
        finish_mask(mat, kind)
else:
    materials["Mid"] = u.load_asset(folder+"/M_Tree_Mid")
for mat in materials.values():
    assert E.get_metadata_tag(mat, "Handoff") == version
    assert M.get_material_property_input_node(mat, mp.MP_OPACITY_MASK)
meshes = {}
for name, row in spec.items():
    path = folder+"/SM_Mid_"+name[8:]
    sm = create_mesh(path, row, materials["Mid"]) if install else u.load_asset(path)
    assert sm.get_num_triangles(0) == len(row["faces"]) and sm.get_material(0) == materials["Mid"]
    meshes[name] = sm
u.log("R8a card assets ready")

def load(name):
    return json.loads((root/"R5a"/(name+".json")).read_bytes())


records = {**load("verified"), **load("verified_far")}
assert len(records) == 3865
expected = {r["actor"] for r in records.values()}
assert len(expected) == 1342
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(level)
descs = {str(d.label):d for d in W.get_actor_descs() if str(d.label).startswith(("R5Tree_","R5Far_"))}
assert set(descs) == expected
W.load_actors([d.guid for d in descs.values()])
actors = {a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
          if a.get_actor_label() in expected}
assert set(actors) == expected
packages = []
counts = dict(near=0, mid=0, far=0, trunks=0)
seen = set()
for i, (label, a) in enumerate(sorted(actors.items())):
    if i % 100 == 0:
        u.log(f"R8a {mode} group {i}")
    spatial = label.startswith("R5Tree_")
    assert a.actor_has_tag("R5Forest") and a.get_editor_property("is_spatially_loaded") == spatial
    assert a.get_actor_enable_collision() == spatial
    assert not a.get_editor_property("hidden")
    if install and spatial:
        a.modify()
        packages.append(a.get_package())
    comps = a.get_components_by_class(u.InstancedStaticMeshComponent)
    by_tag = {str(c.get_editor_property("component_tags")[0]):c for c in comps}
    assert len(comps) == len(by_tag)
    mids = {k for k in by_tag if k.startswith("R8Mid_")}
    for tag, c in by_tag.items():
        if tag.startswith("R8Mid_"):
            continue
        row = records[tag]
        assert tag not in seen and row["actor"] == label and row["source"] == a.get_path_name()
        seen.add(tag)
        assert c.get_instance_count() == row["count"] and c.static_mesh.get_path_name() == row["mesh"]
        assert c.get_editor_property("cast_shadow") == row["shadow"]
        if row["collision"]:
            assert spatial and str(c.get_collision_profile_name()) == "BlockAll" and c.get_editor_property("hidden_in_game")
            counts["trunks"] += row["count"]
            continue
        assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
        counts["near" if spatial else "far"] += row["count"]
        for j, kind in enumerate(("Bark","Leaf") if spatial else ("Far",)):
            assert c.get_material(j) == materials[kind]
        if not spatial:
            continue
        other = records[tag.replace("R5Tree_", "R5Far_", 1)]
        assert row["ids"] == other["ids"] and row["pivot"] == other["pivot"]
        midtag = tag.replace("R5Tree_", "R8Mid_", 1)
        tree = meshes[c.static_mesh.get_name()]
        if install:
            c.modify()
            c.set_cull_distances(near, near+4000)
            transforms = [c.get_instance_transform(j, True) for j in range(row["count"])]
            mid = add(midtag, a, tree, transforms, False, [materials["Mid"]], a.get_actor_location(), True)
            mid.set_cast_shadow(True)
            mid.set_cull_distances(far, far+6000)
        else:
            mids.remove(midtag)
            mid = by_tag[midtag]
            for j in range(row["count"]):
                t, v = c.get_instance_transform(j, True), mid.get_instance_transform(j, True)
                assert (t.translation-v.translation).length() < .1
                assert (t.scale3d-v.scale3d).length() < .0001
                assert t.rotation.rotator().is_near_equal(v.rotation.rotator(), .01)
        assert mid.static_mesh == tree and mid.get_material(0) == materials["Mid"]
        assert mid.get_instance_count() == row["count"] and mid.get_attach_parent() == a.root_component
        assert mid.get_editor_property("cast_shadow") and mid.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
        assert not mid.get_editor_property("hidden_in_game") and mid.is_visible()
        assert mid.get_editor_property("instance_end_cull_distance") == far+6000
        assert c.get_editor_property("instance_end_cull_distance") == near+4000
        counts["mid"] += row["count"]
    assert not mids
assert seen == set(records) and set(counts.values()) == {337813}
if install:
    assert len(packages) == 671 and u.EditorLoadingAndSavingUtils.save_packages(packages,False)
summary = dict(mode=mode, level=level, counts=counts, checked=len(seen), handoffs_cm=[near,far],
               triangles={k:v.get_num_triangles(0) for k,v in meshes.items()},
               source_sha256=hashlib.sha256((root/"R5a/trees/placements.json").read_bytes()).hexdigest(),
               art={k:hashlib.sha256((art/k).read_bytes()).hexdigest() for k in ("atlas.png","meshes.json")})
(here/(mode+".json")).write_text(json.dumps(summary,indent=2))
u.log("R8a checked "+str(summary))
