"""R19 study only. Quiet lap boards, painted sill edges and dry nosing wear.

Estimated appearance from the project swatches and R12C Lee Avenue transfer.
Call prepare() offline, then apply(unreal) in the adopted R19 study. No mesh,
paint texture, lighting, emission or original parent edits.
"""

import json
import runpy
import sys
from hashlib import sha256

if __package__:
    from . import fronts, trial
else:
    import fronts
    import trial

base, walls = fronts.base, fronts.walls
OUT = trial.OUT / "trim"
DEST = "/Game/R19Pilot/Trim"
PARENT = DEST + "/M_R19_QuietLap_ISM"
FILE = OUT / "T_R19_QuietLap_C.png"
LAP = DEST + "/" + FILE.stem
FLAG = "used_with_instanced_static_meshes"
BRUSH = .40  # relative to the rejected strong study
TAG = "R19Fronts"


def sources():
    return {k: fronts.digest(walls.source(k)) for k in (*walls.WOOD, "siding_N")}


def prepare():
    sys.path.append(str(trial.ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image

    assert OUT.resolve() == OUT
    OUT.mkdir(exist_ok=True, parents=True)
    for path in (FILE, OUT / "manifest.json"):
        assert path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1)
    fields = runpy.run_path(str(trial.ROOT / "tools/phase3l/surfaces.py"))
    shades, signals = {}, []
    for key in walls.WOOD:
        with Image.open(walls.source(key)) as im:
            rgb = np.asarray(im, dtype="f") / 255
        assert rgb.shape == (512, 512, 3)
        linear = ((rgb + .055) / 1.055) ** 2.4
        mean = linear.mean((0, 1), dtype=float)
        shades[key] = mean.tolist()
        signals.append(linear[:, :, 1] / mean[1])

    # Keep the 160 mm lip, original swatch signal and DirectX grooves.
    # Reduce both the brush color and reflected streaks about neutral.
    phase = (np.arange(512)[:, None] * 12 / 512) % 1
    seam = 1 - .21 * np.exp(-12 * phase) + .048 * np.exp(24 * (phase - 1))
    brush, dry = walls.siding(np, fields)
    lap = np.mean(signals, axis=0) * (seam + 1.65 * BRUSH * brush)
    srgb = 1.055 * (.5 * lap / lap.mean()) ** (1 / 2.4) - .055
    # Leave room for the brightest tint even after 8-bit rounding.
    peak = np.max(list(shades.values()))
    limit = 1.055 * (.5 / peak) ** (1 / 2.4) - .055
    srgb = np.minimum(srgb, np.floor(limit * 255) / 255)
    alpha = .5 + BRUSH * (dry - dry.mean())
    tile = np.dstack((srgb, srgb, srgb, alpha))
    assert np.isfinite(tile).all() and tile.min() > 0 and tile.max() < 1
    pixels = np.rint(255 * tile).astype("uint8")
    factor = 2 * ((pixels[:, :, 0] / 255 + .055) / 1.055) ** 2.4
    assert abs(factor.mean() - 1) < .001
    rows = np.ceil(np.arange(12) * 512 / 12).astype(int)
    assert np.all((factor[rows - 1] - factor[rows]).mean(1) > .25)
    assert all(max(tint) * factor.max() < 1 for tint in shades.values())
    Image.fromarray(pixels).save(FILE)
    report = {"sources": sources(), "shades": shades, "texture": fronts.digest(FILE), "gain": BRUSH}
    (OUT / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


# In urban_openings, the 67 mm sill face runs down from v=1.0. A
# threshold ends at 1.036, and the jamb/head fronts mostly stay below 1.
# Shape the lower drip edge and lift its exposed lip. Break the deposit
# with the existing offline grain. Fade out before the profile aliases.
SILL = """
if (joinery) {
    float below = Panel.y - 1.;
    float front = (1. - smoothstep(.05,.2,abs(Face.z))) *
                  (1. - smoothstep(.65,.80,abs(Panel.x)));
    float visible = front * (1. - smoothstep(2.,3.6,lod));
    float drip = smoothstep(.038,.063,below) * (1. - smoothstep(.064,.072,below));
    float stain = visible * drip * saturate(.64 - 4.*tone + 3.*dry);
    float rim = visible * (1. - smoothstep(.001,.005,abs(below-.005)));
    float3 timber = Paint.rgb * (1. + .48*tone + .09*rim - float3(.21,.24,.27)*stain);
    return float4(timber, Finish + dry + .085*stain - .065*rim);
}
"""
# On the R12 step boxes, UV0 maps across the full width of each nose.
# Sheltered ends collect fine dirt where the polished strip wears away.
ENDS = """
    float margin = 1. - smoothstep(.012,.135,min(Panel.x,1.-Panel.x));
    float dirt = margin * saturate(.68 - 4.*tone + 2.*dry) * (1. - .86*polished);
    float3 stone = Paint.rgb * (1. + 1.9*tone + .24*polished - float3(.21,.20,.17)*dirt);
    return float4(stone, min(.97,.76 + dry - .17*polished + .085*dirt));
"""
PORCH = fronts.PORCH.replace(
    "if (joinery) return float4(Paint.rgb * (1. + .48 * tone), Finish + dry);", SILL.strip()
).replace(
    "    return float4(Paint.rgb * (1. + 1.9*tone + .24*polished), .76 + dry - .17*polished);",
    ENDS.rstrip(),
)


def guard(u):
    assert base.STUDY == trial.SANDBOX and OUT.resolve() == OUT
    fronts.guard(u, [*base.SIDING, fronts.PALETTE])
    dest = trial.SANDBOX / "Content" / DEST[6:]
    assert dest.resolve() == dest
    report = json.loads((OUT / "manifest.json").read_bytes())
    assert report["sources"] == sources() and report["texture"] == fronts.digest(FILE)
    assert report["gain"] == BRUSH and set(report["shades"]) == set(walls.WOOD)
    return report


def palette(u, expected):
    m, p = u.MaterialEditingLibrary, u.MaterialProperty
    mat = u.load_asset(fronts.PALETTE)
    assert base.package(mat) == fronts.PALETTE
    source = m.get_material_property_input_node
    masks = [source(mat, pin) for pin in (p.MP_BASE_COLOR, p.MP_ROUGHNESS)]
    node, = m.get_inputs_for_material_expression(mat, masks[0])
    assert list(m.get_inputs_for_material_expression(mat, masks[1])) == [node]
    assert node.get_editor_property("description") == TAG
    assert node.get_editor_property("code").replace("\r\n", "\n") == expected
    assert u.EditorAssetLibrary.get_metadata_tag(mat, TAG) == sha256(expected.encode()).hexdigest()
    emission = source(mat, p.MP_EMISSIVE_COLOR)
    return mat, node, emission.get_editor_property("code")


def check(u):
    report = guard(u)
    m = u.MaterialEditingLibrary
    parent, image = u.load_asset(PARENT), u.load_asset(LAP)
    assert base.package(parent) == PARENT and parent.get_editor_property(FLAG)
    # On a cold load UE can report the placeholder size until compilation finishes.
    u.SystemLibrary.execute_console_command(parent, "Editor.AsyncTextureCompilationFinishAll")
    size = image.blueprint_get_size_x(), image.blueprint_get_size_y()
    assert size == (512, 512), size
    assert image.get_editor_property("srgb") and not image.get_editor_property("compression_no_alpha")
    assert u.EditorAssetLibrary.get_metadata_tag(image, TAG) == report["texture"]
    for path, key in base.SIDING.items():
        mi = u.load_asset(path)
        assert base.package(mi) == path and mi.get_editor_property("parent") == parent
        tint = u.LinearColor(*report["shades"][key], 1)
        assert m.get_material_instance_vector_parameter_value(mi, "Tint") == tint
        assert abs(m.get_material_instance_scalar_parameter_value(mi, "Rough") - .84) < .0001
        assert m.get_material_instance_texture_parameter_value(mi, "Field") == image
        assert m.get_material_instance_texture_parameter_value(mi, "Relief") == u.load_asset(base.GROOVES)
    palette(u, PORCH)
    u.log("R19 trim checked six siding instances, shared ISM parent and palette")


def apply(u):
    report = guard(u)
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    assert not any(e.does_asset_exist(path) for path in (PARENT, LAP))
    mat, node, emission = palette(u, fronts.PORCH)
    grooves = u.load_asset(base.GROOVES)
    assert base.package(grooves) == base.GROOVES
    targets = []
    for path, key in base.SIDING.items():
        mi = u.load_asset(path)
        assert base.package(mi) == path and base.package(mi.get_editor_property("parent")) == base.WOOD
        swatch = ("/Game/Elm/" if key == "sage" else "/Game/Germania/") + key
        assert base.package(m.get_material_instance_texture_parameter_value(mi, "Image")) == swatch
        assert m.get_material_instance_texture_parameter_value(mi, "Normal") == grooves
        assert abs(m.get_material_instance_scalar_parameter_value(mi, "Rough") - .84) < .0001
        targets.append((mi, u.LinearColor(*report["shades"][key], 1)))

    # Import just the neutral siding tile. Duplicate the finish before
    # enabling instancing so the original Market Square master stays intact.
    task = fronts.props(u.AssetImportTask(), filename=str(FILE), destination_path=DEST,
                        automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    image, = task.get_objects()
    assert base.package(image) == LAP
    fronts.props(image, compression_settings=u.TextureCompressionSettings.TC_BC7,
                 srgb=True, compression_no_alpha=False, virtual_texture_streaming=False,
                 never_stream=False, address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP)
    e.set_metadata_tag(image, TAG, report["texture"])
    assert e.save_loaded_asset(image, False)
    u.SystemLibrary.execute_console_command(mat, "Editor.AsyncTextureCompilationFinishAll")
    parent = e.duplicate_asset(base.FINISH, PARENT)
    assert base.package(parent) == PARENT
    parent.set_editor_property(FLAG, True)
    errors = m.recompile_material(parent)
    assert not errors and parent.get_editor_property(FLAG), errors
    assert e.save_loaded_asset(parent, False)
    for mi, tint in targets:
        m.clear_all_material_instance_parameters(mi)
        m.set_material_instance_parent(mi, parent)
        assert m.set_material_instance_vector_parameter_value(mi, "Tint", tint)
        assert m.set_material_instance_scalar_parameter_value(mi, "Rough", .84)
        assert m.set_material_instance_texture_parameter_value(mi, "Field", image)
        assert m.set_material_instance_texture_parameter_value(mi, "Relief", grooves)
        m.update_material_instance(mi)
        assert e.save_loaded_asset(mi, False)

    node.set_editor_property("code", PORCH)
    errors = m.recompile_material(mat)
    assert not errors, errors
    e.set_metadata_tag(mat, TAG, sha256(PORCH.encode()).hexdigest())
    assert palette(u, PORCH)[2] == emission
    assert e.save_loaded_asset(mat, False)
    check(u)


if __name__ == "__main__":
    print(prepare()["texture"])
