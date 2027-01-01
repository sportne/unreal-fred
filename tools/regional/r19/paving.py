"""R19C dry paving study. Run python -B paving.py before apply(unreal).

The 3M street and 3M4 George Street images are original project artwork.
The owner's George reference received 13 Dec 2026 (capture date unknown)
informed 3M4 only. Surface wear and tooling here are artistic estimates.
Keep the original 4 m road UVs, 1.50 x 1.75 m staggered walk and separate
1.50 m seamless ramp. Measurements below are in millimetres.
"""
import json
from pathlib import Path
import runpy
import sys

if __package__:
    from . import finishes, trial
else:
    import finishes, trial

plan = finishes.plan
OUT = trial.OUT / "paving"
KEYS = ("Asphalt", "Slab", "Formed")
MATERIALS = {path: k for path, (k, _) in plan.BINDINGS.items() if k in KEYS}
CAMERAS = dict(GeorgePanels="2835 11261 392 -41 147 0",
               GeorgeAsphalt="2898 11386 388 -36 89 0",
               SlabClose="-268.33 916.79 328.47 -47 72 0")


def targets():
    return [p for k in KEYS for p in plan.textures(k)]


def source(path):
    return OUT / (path.rsplit("/", 1)[1] + ".png")


def manifest():
    files = [p for k in KEYS for p in plan.inputs(k)]
    files.extend([Path(__file__).resolve(), Path(finishes.__file__).resolve(),
                  Path(plan.__file__).resolve(), trial.HERE.parent / "r16/surface.py",
                  trial.ROOT / "tools/phase3l/surfaces.py", trial.ROOT / "tools/phase3m/surfaces.py"])
    return dict(sources={p.relative_to(trial.ROOT).as_posix(): plan.digest(p) for p in files},
                textures={p: plan.digest(source(p)) for p in targets()})


def asphalt(np, s, g):
    # Expose pale fractured faces in clusters with a cooler, less polished
    # matrix. The 3M warped superellipses keep the fragments individually
    # legible. High-pass the clusters to avoid broad marks repeating per lane.
    aggregate = runpy.run_path(str(trial.ROOT / "tools/phase3m/surfaces.py"))["aggregate"]
    chip, mineral = aggregate(g.rng, 167)
    fine = g(7)
    bed = g(32, 24, 6 * g(14), 6 * g(19))
    polished = s.smooth((bed + .35 * fine + .25) * 1.6)
    void = s.smooth((-.62 * fine - .72 * g(14) - .37 * bed - .51) * 3.1) * (1 - chip)
    stone = chip * (.38 + .62 * polished)
    tone = .36 * stone + .44 * mineral + .15 * bed + .07 * fine - .30 * void
    w = np.fft.fftfreq(plan.SIZE) * (2 * np.pi * plan.SIZE / g.w)
    low = np.exp(-.5 * 20**2 * (w[:, None]**2 + w[None, :]**2))
    tone -= np.fft.ifft2(np.fft.fft2(tone) * low).real.astype("f")
    rough = -.15 * stone + .10 * void - .044 * bed
    height = .70 * chip - .92 * void + .49 * bed + .19 * fine
    return tone, rough, height, .067 * mineral + .024 * bed


def concrete(np, s, g, key, rgb):
    # Reuse the shorter R19 strokes and pore control. A steel edging tool
    # leaves a compacted ribbon outside the original joint. Local loss of
    # paste interrupts it. Do not introduce panel cuts on formed returns.
    tone, rough, height = finishes.concrete(np, s, g, key, rgb, False)
    sand = g(13, 10)
    paste = g(77, 53, 9 * g(32), 6 * g(28))
    grit = s.smooth((.53 * paste + .69 * sand + .66 * g(9) - .39) * 2.4)
    face, ribbon, nick, batch = 1., 0., 0., 0.
    if key == "Slab":
        y = s.V * g.h
        row = (y // 1750).astype(int)
        x = (s.U * g.w - 310 - row * 390) % g.w
        batch = np.array([[.067, -.047, .013], [-.043, .028, -.018]], "f")[row, (x // 1500).astype(int)]
        d = np.minimum(abs((x + 750) % 1500 - 750), abs((y + 875) % 1750 - 875))
        shoulder = s.smooth((d - 10) / 12)
        face = s.smooth((d - 43 - 7 * paste - 3 * sand) / 10)
        nick = (1 - face) * shoulder * s.smooth((.56 * sand + .81 * paste - .45) * 3.6)
        ribbon = (1 - face) * shoulder * (1 - nick)
    tone += face * (.09 * paste + .074 * sand - .13 * grit + batch) + .155 * ribbon - .32 * nick
    rough += face * (.037 * paste - .087 * grit) - .092 * ribbon + .083 * nick
    height += face * (.32 * paste + .13 * sand + .19 * grit) - .45 * ribbon - 1.23 * nick
    return tone, rough, height, face * (.032 * paste + .4 * batch - .057 * grit) - .043 * nick


def revise(np, s, key, original):
    color, normal = original
    tile = plan.TILES[key]
    g = s.Grain(tile._replace(seed=tile.seed + 315))
    rgb = ((color[:, :, :3] + .055) / 1.055) ** 2.4
    tone, rough, height, warmth = (asphalt(np, s, g) if key == "Asphalt"
                                   else concrete(np, s, g, key, rgb))
    # Neutral mean per channel keeps the distant appearance and swatches.
    hue = np.array([1., .04, -1.], "f")
    new = rgb * np.clip(1 + tone[:, :, None] + warmth[:, :, None] * hue, .46, 1.64)
    new = np.minimum(new, .99)
    new *= rgb.mean((0, 1), dtype=float) / new.mean((0, 1), dtype=float)
    alpha = np.clip(color[:, :, 3] * tile.gain + rough - rough.mean(), .53, .984) / tile.gain
    n = normal * 2 - 1
    for axis, slope in enumerate(s.slopes(height, tile)):
        n[:, :, axis] += slope * n[:, :, 2]
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.dstack((1.055 * new**(1 / 2.4) - .055, alpha)), .5 + .5 * n


def check(np, key, original, final):
    color, normal = final
    assert color.shape == (1024, 1024, 4) and normal.shape == (1024, 1024, 3)
    n = 2 * normal - 1
    assert abs(np.linalg.norm(n, axis=2) - 1).max() < .007 and n[:, :, 2].min() > .45
    for axis in (0, 1):
        old = 2 * original[1][:, :, axis] - 1
        assert (old * n[:, :, axis]).mean() > .8 * (old * old).mean()
    for data in final:
        for t in (data, data.transpose(1, 0, 2)):
            assert (abs(t[0] - t[-1]).mean(0) < 1.09 * abs(np.diff(t, axis=0)).mean(1).max(0)).all()
    rough = color[:, :, 3] * plan.TILES[key].gain
    assert rough.min() > .52 and rough.max() < .99
    assert abs(rough.mean() - (.81 if key == "Asphalt" else .815)) < .005
    old, new = [((c[:, :, :3] + .055) / 1.055) ** 2.4 for c in (original[0], color)]
    np.testing.assert_allclose(old.mean((0, 1), dtype=float), new.mean((0, 1), dtype=float), atol=.0001)
    y = new @ np.array([.213, .715, .072], "f")
    if key == "Slab":
        for j, offset in enumerate((310, 700)):
            row = y[j*512+40:j*512+472].mean(0)
            for i in range(3):
                center = int((offset + 1500*i) * 1024 / 4500)
                assert row[center] < .15 and row[center + 15] > .38
    if key == "Formed":
        assert min(y.mean(0).min(), y.mean(1).min()) > .37
    if key == "Asphalt":
        for w in (8, 32):
            def contrast(a):
                return a.reshape(1024//w, w, 1024//w, w).mean((1, 3)).std() / a.mean()
            before, after = contrast(old[:, :, 0]), contrast(y)
            print("Asphalt", w, "texel linear contrast", before, "->", after)
            assert before < after < .14 if w == 8 else after < .04
    print(key, "mean roughness", rough.mean(), "normal XY RMS", np.sqrt((n[:, :, :2]**2).sum(2).mean()))


def prepare():
    assert __debug__ and OUT.resolve() == OUT
    sys.path.append(str(trial.ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image
    sys.path.insert(0, str(trial.HERE.parent / "r16"))
    try:
        import surface
    finally:
        sys.path.pop(0)
    OUT.mkdir(parents=True, exist_ok=True)
    for key in KEYS:
        original = surface.finish(key)
        final = []
        for path, a in zip(plan.textures(key), revise(np, surface, key, original)):
            assert np.isfinite(a).all() and a.min() >= 0 and a.max() <= 1, (path, a.min(), a.max())
            Image.fromarray(np.rint(a * 255).astype("uint8")).save(source(path))
            with Image.open(source(path)) as im:
                final.append(np.asarray(im, dtype="f") / 255)
        check(np, key, original, final)
    (OUT / "manifest.json").write_text(json.dumps(manifest(), indent=2) + "\n")


def apply(u, verify=False):
    """Update only the study's existing texture assets. No material writes."""
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not (__debug__ and project == trial.SANDBOX and "-run=pythonscript" in flags):
        raise RuntimeError("Paving requires the isolated R19 study commandlet")
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    report = json.loads((OUT / "manifest.json").read_bytes())
    assert OUT.resolve() == OUT and report == manifest()

    def package(obj):
        return obj.get_path_name().split(".")[0]

    def bindings(path):
        mat = u.load_asset(path)
        assert isinstance(mat, u.MaterialInstanceConstant) and package(mat) == path
        return tuple(package(m.get_material_instance_texture_parameter_value(mat, k))
                     for k in ("Field", "Relief"))

    for path, key in MATERIALS.items():
        assert bindings(path) == plan.textures(key), path
    # The starting textures belong to R16. Refuse accidental hard links
    # and missing packages before touching any asset in the study.
    for path in targets():
        file = project / "Content" / (path[6:] + ".uasset")
        assert file.resolve() == file and file.stat().st_nlink == 1 and source(path).resolve() == source(path)
        tex = u.load_asset(path)
        assert isinstance(tex, u.Texture2D) and package(tex) == path
        assert e.get_metadata_tag(tex, "R16Surface"), path

    assets = {}
    for path, digest in report["textures"].items():
        normal = path.endswith("_N")
        tc = u.TextureCompressionSettings
        settings = dict(compression_settings=tc.TC_NORMALMAP if normal else tc.TC_BC7,
                        srgb=not normal, flip_green_channel=False, compression_no_alpha=False,
                        virtual_texture_streaming=False, never_stream=False,
                        address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP)
        tex = u.load_asset(path)
        if not verify and e.get_metadata_tag(tex, "R19Paving") != digest:
            task = u.AssetImportTask()
            for k, v in dict(filename=str(source(path)), destination_path=plan.DEST, automated=True,
                             replace_existing=True, save=False, factory=u.TextureFactory()).items():
                task.set_editor_property(k, v)
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            tex, = task.get_objects()
            assert isinstance(tex, u.Texture2D) and package(tex) == path
            for k, v in settings.items():
                tex.set_editor_property(k, v)
            e.set_metadata_tag(tex, "R16Surface", digest)
            e.set_metadata_tag(tex, "R19Paving", digest)
            assert e.save_loaded_asset(tex, False), path
        assert all(e.get_metadata_tag(tex, tag) == digest for tag in ("R16Surface", "R19Paving")), path
        for k, v in settings.items():
            assert tex.get_editor_property(k) == v, (path, k)
        assets[path] = tex
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    for path, tex in assets.items():
        assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (1024, 1024), path
    report["materials"] = {}
    for path, key in MATERIALS.items():
        assert bindings(path) == plan.textures(key), path
        report["materials"][path] = bindings(path)
    (OUT / ("verify.json" if verify else "apply.json")).write_text(json.dumps(report, indent=2) + "\n")
    u.log("R19 paving checked six shared textures and three material bindings")
    return report


if __name__ == "__main__":
    prepare()
