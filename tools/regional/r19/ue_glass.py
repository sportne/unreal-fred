"""R19E daylight reflection trial in the isolated R12 palette copy."""
from hashlib import sha256
from pathlib import Path
import sys

if __package__ and "." in __package__:
    from ..r16 import light_plan as r16
    from ..r16.light_hashes import POST
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r16"))
    try:
        import light_plan as r16
        from light_hashes import POST
    finally:
        sys.path.pop(0)

STUDY = Path(__file__).resolve().parents[3] / "Saved/R19/Study"


def targets():
    """The trial runner restores this one shared master after captures."""
    return [r16.PALETTE]


# R16's red channel encodes a fictitious opposite street. Give sunlit walls
# more contrast against its dim trees and windows, with a ceiling on sky gain.
# Keep the 16 cm blind parallax, the original Fresnel term on the combined
# reflection and the dusk lights. All intensities are artistic estimates.
GAIN = """
float sunlight = smoothstep(.08, .56, Solar.z) * (1. - .45 * storm);
float street = clamp(image.r - .095, 0., .40);
outside += skyHue * (sunlight * street * (.53 + .57 * edge * edge));
"""


def shader():
    original = r16.glass("palette")
    anchor = "return outside * fresnel"
    assert original.count(anchor) == 1
    return original.replace(anchor, GAIN + anchor)


def apply():
    import unreal as u

    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Glass study requires the isolated rendering commandlet")
    path, = targets()
    file = STUDY / "Content" / (path.removeprefix("/Game/") + ".uasset")
    assert file.resolve() == file and file.stat().st_nlink == 1
    assert sha256(file.read_bytes()).hexdigest() == POST[path], "Restore R16 glass first"
    m = u.MaterialEditingLibrary
    mat = u.load_asset(path)
    assert isinstance(mat, u.Material) and mat.get_path_name().split(".")[0] == path
    prop = u.MaterialProperty.MP_EMISSIVE_COLOR
    node = m.get_material_property_input_node(mat, prop)
    assert isinstance(node, u.MaterialExpressionCustom)
    assert node.get_editor_property("description") == "R16Lighting_palette"
    assert node.get_editor_property("code").replace("\r\n", "\n") == r16.glass("palette")
    node.set_editor_property("code", shader())
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert m.get_material_property_input_node(mat, prop) == node
    assert node.get_editor_property("code").replace("\r\n", "\n") == shader()
    assert u.EditorAssetLibrary.save_loaded_asset(mat, False)
    u.log("R19 glass " + path)
