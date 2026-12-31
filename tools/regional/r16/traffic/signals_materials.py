"""Author the R16 transient display assets. Call prepare(apply) in a commandlet.

The 4A signal shells, masks and all published materials remain unchanged.
Geometry is in UE centimetres. Local +Y faces the viewer. UV1.x carries
the brightness of the edge of each diode and concentric lens ridge.
"""
from ast import Assign, literal_eval, parse
from hashlib import sha256
from math import cos, pi, sin
from pathlib import Path
from struct import iter_unpack, pack

ROOT = Path(__file__).resolve().parents[4]
DEST = "/Game/World/Regional/Traffic/Displays"
TAG = "R16Display"
MAT = DEST + "/M_Signal"


def symbols():
    # Use the project artwork directly, without importing Blender in UE.
    tree = parse((ROOT / "tools/phase4a/walk.py").read_text(encoding="utf8"))
    return {n.targets[0].id: literal_eval(n.value) for n in tree.body
            if isinstance(n, Assign) and getattr(n.targets[0], "id", "") in ("WALK", "HAND")}


def geometry(name):
    raw = bytearray()

    def emit(a, b, c):
        for x, y, z, gain in (a, b, c):
            raw.extend(pack("<8f", x, y, z, x / 32, z / 32, gain, 0, 0))

    def lamp(x, z, profile, count):
        # Each cap winds clockwise from the +Y side in Unreal.
        last = None
        for radius, depth, gain in profile:
            ring = [(x + radius * cos(i * 2*pi/count), depth,
                     z + radius * sin(i * 2*pi/count), gain) for i in range(count)]
            for i in range(count):
                if last is None:
                    emit((x, depth, z, gain), ring[i-1], ring[i])
                else:
                    emit(last[i-1], ring[i-1], ring[i])
                    emit(last[i-1], ring[i], last[i])
            last = ring

    if name == "Lens":
        # Prismatic face of the WP01 insert. Origin is the dark lens center.
        lamp(0, 0, [(3.2, 1.7, 1), (6.2, 1.6, .96), (6.5, 1.65, .52),
                    (8.4, 1.5, 1), (8.7, 1.55, .55), (10.8, 1.3, .95),
                    (11.1, 1.35, .53), (12.7, 1.1, .96), (13, 1.15, .43),
                    (14, .8, .83), (14.6, .6, .59), (14.9, .3, .24)], 48)
    elif name in ("Hand", "Walk"):
        # Front of the old LEDs is at 11.4 cm. Clear it by 1.5 mm.
        for j, row in enumerate(symbols()[name.upper()]):
            for i, pixel in enumerate(row):
                if pixel == "#":
                    lamp((i - 7)*1.46, (9.5 - j)*1.46, [(.66, 11.65, 1), (.72, 11.55, .44)], 8)
    elif name == "Bar":
        for x in range(6):
            for z in (-.5, .5):
                lamp(x - 2.5, z, [(.48, 0, 1)], 8)
    else:
        raise ValueError(name)
    return (list(iter_unpack("<8f", raw)), [0] * (len(raw) // 96)), sha256(raw).hexdigest()


def prepare(apply):
    """Create missing packages only. On verification check actual rendered data."""
    import os
    import sys
    import unreal as u
    if not __debug__:
        raise RuntimeError("Enable assertions before authoring displays")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    os.environ.setdefault("FRED_DOWNTOWN_MODE", "verify")
    os.environ.setdefault("FRED_DOWNTOWN_PROJECT", str(ROOT / "Fredericksburg.uproject"))
    sys.path.append(str(ROOT / "tools/regional/baseline"))
    import ue_downtown as dt
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    opaque = u.MaterialShadingModel.MSM_UNLIT
    emission = u.MaterialProperty.MP_EMISSIVE_COLOR
    if apply and not e.does_asset_exist(MAT):
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_Signal", DEST, u.Material, u.MaterialFactoryNew())
        mat.set_editor_property("used_with_instanced_static_meshes", True)
        mat.set_editor_property("shading_model", opaque)
        color = m.create_material_expression(mat, u.MaterialExpressionVectorParameter, -520, -120)
        color.set_editor_property("parameter_name", "Radiance")
        color.set_editor_property("default_value", u.LinearColor(3, 3, 3, 1))
        uv = m.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -780, 160)
        uv.set_editor_property("coordinate_index", 1)
        gain = m.create_material_expression(mat, u.MaterialExpressionComponentMask, -530, 160)
        for channel in "rgba":
            gain.set_editor_property(channel, channel == "r")
        mult = m.create_material_expression(mat, u.MaterialExpressionMultiply, -260, 0)
        assert m.connect_material_expressions(uv, "", gain, "")
        assert m.connect_material_expressions(color, "", mult, "A")
        assert m.connect_material_expressions(gain, "", mult, "B")
        assert m.connect_material_property(mult, "", emission)
        errors = m.recompile_material(mat)
        assert not errors, errors
        e.set_metadata_tag(mat, TAG, "Radiance*UV1.r")
        assert e.save_loaded_asset(mat, False)
    mat = u.load_asset(MAT)
    assert mat and mat.get_editor_property("used_with_instanced_static_meshes")
    assert mat.get_editor_property("shading_model") == opaque
    assert e.get_metadata_tag(mat, TAG) == "Radiance*UV1.r"
    source = m.get_material_property_input_node(mat, emission)
    assert isinstance(source, u.MaterialExpressionMultiply)
    color, gain = m.get_inputs_for_material_expression(mat, source)
    assert isinstance(color, u.MaterialExpressionVectorParameter)
    assert str(color.get_editor_property("parameter_name")) == "Radiance"
    assert isinstance(gain, u.MaterialExpressionComponentMask)
    assert all(gain.get_editor_property(k) == (k == "r") for k in "rgba")
    uv, = m.get_inputs_for_material_expression(mat, gain)
    assert isinstance(uv, u.MaterialExpressionTextureCoordinate) and uv.get_editor_property("coordinate_index") == 1
    report = {}
    for name in ("Lens", "Hand", "Walk", "Bar"):
        path = DEST + "/SM_Signal" + name
        data, digest = geometry(name)
        if apply and not e.does_asset_exist(path):
            sm = dt.make(path, data, [mat], False)
            e.set_metadata_tag(sm, TAG, digest)
            assert e.save_loaded_asset(sm, False)
        sm = u.load_asset(path)
        assert sm and e.get_metadata_tag(sm, TAG) == digest, path
        assert sm.get_num_sections(0) == 1 and sm.get_material(0) == mat
        assert sm.get_num_triangles(0) == len(data[1])
        if not apply:
            dt.readback(sm, data)
        report[path] = digest
    return report
