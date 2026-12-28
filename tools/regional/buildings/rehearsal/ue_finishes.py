"""M8 finishes on M7's fixed-UV Light meshes. Run only in the M9 copy."""

from functools import cache

import unreal as u
from rehearsal import stage, ue_weld
from runtime import ue_palette
from wolfe import ue_assets as assets

M, E = assets.M, assets.E
# Original Blender paint estimates in storefronts/studio_scene.py and urban/render_urban.py.
PAINT = {
    "cherry": "7f392f",
    "harbor_blue": "22547c",
    "membrane": "d7d6c6",
    "umber": "745344",
    "rut": "352721",
    "frost": "d1e1e6",
    # Guided walls without imported relief maps use the flat M7 palette.
    # Siding sRGB from phase4b/residential/finishes.py.
    "blue": "7694a7",
    "sand": "d7b984",
    "burgundy": "844537",
    # Mix the same kit's brick (#974e3f) in linear space with the Blender
    # tints in render_urban (50%) and studio_scene (78%), then encode sRGB.
    "old_brick": "8c503c",
    "limewash": "e4d5c1",
}
SOLID = ("pine", "teal", "oxblood", "trim", "dark", "moss", "zinc")
# Germania and Elm panel instances expect per-instance UVs. Use their original
# swatches with the fixed-UV relief master on these single-component houses.
RELIEF = {
    "mist": "Germania/mist",
    "taupe": "Germania/taupe",
    "navy": "Germania/navy",
    "sage": "Elm/sage",
}


@cache
def finish(key, install):
    if key in SOLID:
        mi = u.load_asset("/Game/Germania/MI_" + key)
        assert mi and mi.get_editor_property("parent") == u.load_asset("/Game/Germania/M_Color")
        return mi
    if key in RELIEF:
        parent = u.load_asset("/Game/Germania/M_Relief")
        image = RELIEF[key]
    else:
        return assets.finish(key, install)
    normal = "Germania/siding_N"
    textures = {"Image": u.load_asset("/Game/" + image), "Normal": u.load_asset("/Game/" + normal)}
    assert parent and all(textures.values())
    sig = assets.digest([parent.get_path_name(), image, normal, 0.84])
    name = "MI_" + key + "_" + sig[:12]
    path = stage.DEST + "/" + name
    if install and not E.does_asset_exist(path):
        mi = u.AssetToolsHelpers.get_asset_tools().create_asset(
            name, stage.DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
        )
        M.set_material_instance_parent(mi, parent)
        for param, texture in textures.items():
            assert M.set_material_instance_texture_parameter_value(mi, param, texture)
        assert M.set_material_instance_scalar_parameter_value(mi, "Rough", 0.84)
        E.set_metadata_tag(mi, assets.TAG, sig)
        assert E.save_loaded_asset(mi, False)
    mi = u.load_asset(path)
    assert (
        mi and mi.get_editor_property("parent") == parent and E.get_metadata_tag(mi, assets.TAG) == sig
    )
    for param, texture in textures.items():
        assert M.get_material_instance_texture_parameter_value(mi, param) == texture
    assert abs(M.get_material_instance_scalar_parameter_value(mi, "Rough") - 0.84) < 1e-6
    return mi


class Finishes:
    """Supply extra named finishes to the M7 encoder and its independent readback."""

    def __getattr__(self, name):
        return getattr(assets, name)

    finish = staticmethod(finish)

    @staticmethod
    def check_welds(sm, expected, actual):
        count, cm, uv = ue_weld.compare(expected, actual, production=stage.PRODUCTION)
        u.log(f"M9 {sm.get_name()} welded faces={count} max_cm={cm:.9g} max_uv={uv:.9g}")


def configure(keys, install):
    assets.DEST = stage.DEST
    assets.TAG = "Rehearsal9"
    assets.PAINT.update(PAINT)
    ue_palette.palette.SOLIDS += SOLID
    ue_palette.palette.RELIEF += tuple(RELIEF)
    # Stock and generated MIs provide comparison pigments for M7.verify.
    for key in sorted(keys):
        finish(key, install)
    return Finishes()
