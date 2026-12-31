"""R15A/D/D2/D3. Add generated distance levels to one existing visual building batch.

apply(sm) returns a JSON receipt, verify(sm, receipt) checks it on reload.
Neither function saves the mesh, changes any component or touches a solid.
"""
import math
import re
import struct


NEAR_CM = 9000
MIN_FACES = 1280
SINGLE = (("far", .30, NEAR_CM),)
TWO_STEP = (("medium", .36, 5500), ("far", .14, 23000))
PROMOTIONS = {"D2": "D", "D3": "D2"}
PROFILES = {"A": SINGLE, "AB": SINGLE, "D": TWO_STEP, "BD": TWO_STEP,
            **dict.fromkeys(PROMOTIONS, TWO_STEP)}
PLAYER_PROJECTION = 1.33333  # UE 5.9 PlayerCameraManager, MaintainYFOV, 90°
PLAYER_GUARD_CM = {"D2": 3000, "D3": 7500}
D3_BAND_CM = 2000


def screen_size(radius_cm, margin_cm=NEAR_CM):
    """Size for a notional horizontal 90° camera with a 16:9 projection.

    UE SceneManagement.cpp compares projected diameter using the larger
    projection scale. MaintainYFOV may use the player's 4:3 reference
    aspect even on a 16:9 viewport. LODDistanceFactor also depends on FOV.
    The margin is a design input. At 90° with a 4:3 reference and unit LOD
    scale, the actual switch is at 0.75 * (radius + margin) from the center.
    UE 5.9's native 2.0 LOD0 screen size allows thresholds above 1.0.
    """
    if not math.isfinite(radius_cm) or radius_cm <= 0:
        raise ValueError("Invalid mesh bounding sphere")
    return (16 / 9) * radius_cm / (radius_cm + margin_cm)


def levels(radius_cm, variant, rendered_radius_cm=None):
    """Keep D's thresholds unless the default camera needs more room.

    D2 and D3 use the loaded mesh's union sphere for their walking guards.
    Keep the original source radius for D's two reference thresholds.
    """
    result = [(1., 2.)] + [(fraction, screen_size(radius_cm, cm))
                          for _, fraction, cm in PROFILES[variant]]
    if variant in PROMOTIONS:
        r = radius_cm if rendered_radius_cm is None else rendered_radius_cm
        assert math.isfinite(r) and r > 0
        # One extra centimetre covers float rounding of the screen size.
        cap = PLAYER_PROJECTION * r / (r + PLAYER_GUARD_CM[variant] + 1)
        medium = min(result[1][1], cap)
        # UE enforces a minimum gap of .0001 between consecutive levels.
        far = min(result[2][1], medium - .000101)
        if variant == "D3":
            # Retain D's far switch where the middle level lasts at least
            # 20 m. Reserve a rounding centimetre for this second edge too.
            first = PLAYER_PROJECTION * r / medium
            far = min(far, PLAYER_PROJECTION * r / (first + D3_BAND_CM + 1))
        assert 2 > medium > far > 0
        result[1:] = [(result[1][0], medium), (result[2][0], far)]
    return result


def _near(sm, editor):
    count = sm.get_num_triangles(0)  # wait for the actual render mesh first
    b = sm.get_bounds()
    settings = editor.get_lod_build_settings(sm, 0)
    assert count > 0 and sm.get_editor_property("lod_for_collision") == 0
    assert settings.get_editor_property("use_full_precision_u_vs")
    assert not settings.get_editor_property("generate_lightmap_u_vs")
    assert not settings.get_editor_property("remove_degenerates")
    assert editor.get_lod_reduction_settings(sm, 0).get_editor_property("percent_triangles") == 1.0
    slots = sm.get_editor_property("static_materials")
    assert len(slots) == sm.get_num_sections(0) > 0
    return dict(path=sm.get_path_name(), triangles=count, sections=len(slots),
                materials=[sm.get_material(i).get_path_name() for i in range(len(slots))],
                origin=list(b.origin.to_tuple()), extent=list(b.box_extent.to_tuple()),
                radius=b.sphere_radius)


def _read(sm, editor, source, variant):
    near = _near(sm, editor)
    # UE 5.9 StaticMeshBuilder unions every LOD's bounds. A far vertex
    # slightly outside the old AABB can expand the shared component box.
    for key in ("path", "triangles", "sections", "materials"):
        assert near[key] == source[key], (key, near[key], source[key])
    for key in ("origin", "extent"):
        assert math.dist(near[key], source[key]) <= 50, (key, near[key], source[key])
    # The vertex farthest from the centre may change even for an identical
    # box. Check that the resulting sphere stays inside the box's diagonal.
    assert 0 < near["radius"] <= math.hypot(*near["extent"]) + 0.1, near["radius"]
    assert near["radius"] + math.dist(near["origin"], source["origin"]) + .1 >= source["radius"]
    profile = PROFILES[variant]
    result = dict(near=near)
    if near["triangles"] < MIN_FACES:
        assert editor.get_lod_count(sm) == 1
        result.update({name: None for name, _, _ in profile})
        return result
    assert editor.get_lod_count(sm) == 1 + len(profile), near["path"]
    assert not sm.is_lod_screen_size_auto_computed()
    sizes = list(editor.get_lod_screen_sizes(sm))
    expected = levels(source["radius"], variant, near["radius"])
    assert math.dist(sizes, [size for _, size in expected]) < 1e-6, sizes
    if variant in PROMOTIONS:
        diameter = PLAYER_PROJECTION * near["radius"]
        first = diameter / sizes[1]
        assert first >= near["radius"] + PLAYER_GUARD_CM[variant]
        if variant == "D3":
            assert diameter / sizes[2] >= first + D3_BAND_CM
    for i, (name, fraction, _) in enumerate(profile, 1):
        reduction = editor.get_lod_reduction_settings(sm, i)
        assert reduction.get_editor_property("base_lod_model") == 0, (near["path"], i)
        assert abs(reduction.get_editor_property("percent_triangles") - fraction) < 1e-6
        triangles, sections = sm.get_num_triangles(i), sm.get_num_sections(i)
        goal = near["triangles"] * fraction
        assert math.floor(goal) - 8 <= triangles <= math.ceil(goal) + 1, (near["path"], i, triangles, goal)
        assert 0 < sections <= near["sections"]
        result[name] = dict(triangles=triangles, sections=sections, screen_size=sizes[i])
    return result


def begin(sm, variant="A"):
    """Queue a native build. Never replace an existing authored or generated level."""
    import unreal as u
    if variant in PROMOTIONS:
        raise ValueError(f"{variant} requires a verified {PROMOTIONS[variant]} mesh and receipt")
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    assert __debug__ and editor.get_lod_count(sm) == 1, sm.get_path_name()
    before = _near(sm, editor)
    if before["triangles"] >= MIN_FACES:
        options = u.StaticMeshReductionOptions()
        options.set_editor_property("auto_compute_lod_screen_size", False)
        settings = []
        for fraction, size in levels(before["radius"], variant):
            row = u.StaticMeshReductionSettings()
            row.set_editor_property("percent_triangles", fraction)
            row.set_editor_property("screen_size", size)
            settings.append(row)
        options.set_editor_property("reduction_settings", settings)
        assert editor.set_lods(sm, options) == len(settings)
    return before


def finish(sm, before, variant="A"):
    import unreal as u
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    if before["triangles"] >= MIN_FACES:
        sizes = [size for _, size in levels(before["radius"], variant)]
        assert sm.get_num_triangles(len(sizes) - 1) > 0
        assert editor.set_lod_screen_sizes(sm, sizes)
    return dict(source=before, **_read(sm, editor, before, variant))


def apply(sm, variant="A"):
    return finish(sm, begin(sm, variant), variant)


def verify(sm, receipt, variant="A"):
    import unreal as u
    assert __debug__
    source = receipt["source"]
    result = _read(sm, u.get_default_object(u.StaticMeshEditorSubsystem), source, variant)
    assert dict(source=source, **result) == receipt, sm.get_path_name()


def guarded_result(previous, variant="D2"):
    """Expected receipt after promotion. Only screen sizes may change."""
    assert variant in PROMOTIONS
    if previous["medium"] is None:
        assert previous["far"] is None and previous["near"]["triangles"] < MIN_FACES
        return previous
    expected = dict(previous)
    sizes = levels(previous["source"]["radius"], variant, previous["near"]["radius"])
    for name, (_, size) in zip(("medium", "far"), sizes[1:], strict=True):
        stored, = struct.unpack("f", struct.pack("f", size))
        expected[name] = dict(previous[name], screen_size=stored)
    return expected


def promote(sm, previous, variant="D2"):
    """Promote in place without calling set_lods or requesting a mesh build."""
    import unreal as u
    verify(sm, previous, PROMOTIONS[variant])
    expected = guarded_result(previous, variant)
    if expected != previous:
        editor = u.get_default_object(u.StaticMeshEditorSubsystem)
        sizes = [2., expected["medium"]["screen_size"], expected["far"]["screen_size"]]
        assert editor.set_lod_screen_sizes(sm, sizes)
    verify(sm, expected, variant)
    return expected


CITY_ROOT = "/Game/World/Regional/CityBlocks/"


def _city_sections(sm, editor, level, slots):
    """One section per used slot. Reduced meshes may omit source slots."""
    triangles = sm.get_num_triangles(level)
    count = sm.get_num_sections(level)
    assert 0 < count <= min(triangles, slots)
    indices = [editor.get_lod_material_slot(sm, level, i) for i in range(count)]
    if level == 0:
        assert indices == list(range(slots)), indices
    else:
        assert len(set(indices)) == count and all(0 <= i < slots for i in indices), indices


def add_city_levels(sm, profile="D3"):
    """Prepare one fresh CityBlocks BuildingNN mesh after tagging, before save.

    Builds both reductions from LOD0 once. The import owns the save. On
    failure discard the unsaved import. For reload use verify(sm, result, "D3").
    A visual part under MIN_FACES stays at one level.
    """
    import unreal as u
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if profile != "D3" or not isinstance(sm, u.StaticMesh):
        raise ValueError("Expected a fresh D3 CityBlocks static mesh")
    name = sm.get_name()
    match = re.fullmatch(r"SM_[A-Za-z0-9_-]+_Building[0-9]{2}_([0-9a-f]{12})", name)
    if not match or sm.get_path_name() != CITY_ROOT + name + "." + name:
        raise ValueError(f"Not a CityBlocks building part: {sm.get_path_name()}")
    tag = u.EditorAssetLibrary.get_metadata_tag(sm, "CityBlocks")
    if not re.fullmatch("[0-9a-f]{64}", tag) or not tag.startswith(match[1]):
        raise ValueError(f"Missing or stale CityBlocks signature: {name}")
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    if editor.get_lod_count(sm) != 1:
        raise ValueError(f"Expected only source LOD0: {name}")
    body = sm.get_editor_property("body_setup")
    if body and (body.get_editor_property("double_sided_geometry") or
                 body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE):
        raise ValueError(f"Unexpected solid building part: {name}")
    slots = len(sm.get_editor_property("static_materials"))
    _city_sections(sm, editor, 0, slots)
    # D and D3 share the same reduction settings. The new union sphere
    # becomes available only once the last render mesh has finished.
    before = begin(sm, "D")
    if before["triangles"] >= MIN_FACES:
        assert sm.get_num_triangles(2) > 0
        steps = levels(before["radius"], profile, sm.get_bounds().sphere_radius)
        assert editor.set_lod_screen_sizes(sm, [size for _, size in steps])
    result = dict(source=before, **_read(sm, editor, before, profile))
    for i in range(editor.get_lod_count(sm)):
        _city_sections(sm, editor, i, slots)
    return result


def check_city_levels(sm, bounds):
    """Recheck a fresh import in the next rendered sample process.

    The caller independently checks the source slots, vertex samples and tag.
    The sphere of the reduced asset may have a slightly different center.
    """
    import unreal as u
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    source = _near(sm, editor)
    assert set(bounds) == {"origin", "extent", "radius"}
    source.update(bounds)
    _read(sm, editor, source, "D3")
    for i in range(editor.get_lod_count(sm)):
        _city_sections(sm, editor, i, source["sections"])
