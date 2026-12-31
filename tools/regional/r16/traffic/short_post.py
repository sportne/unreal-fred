"""Short, cable-free pedestrian support for the R16 Traffic cells only.

Run FRED_SHORT_POST=install then verify in separate UE PythonScript commandlets
with -AllowCommandletRendering. The published 4A post, its Blender source,
the original pack plan and installation receipt are read-only. The requested
4 m variant is an estimate for independent supports, not a CG01 observation.
"""
from collections import Counter
from hashlib import sha256
from math import hypot, isclose, sqrt
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R16Traffic"
ORIGINAL = "/Game/Streetscape/SM_Fred_PedestrianPost"
VARIANT = "/Game/World/Regional/Traffic/SM_PedestrianPost4m"
OBJECT = VARIANT + "." + VARIANT.split("/")[-1]
SOURCE_SHA = "132c0b5f589c2ca3b8cc21ee83d831064d8b3a3671378d6ce915c9704a20b88b"
TAG = "R16_PedestrianPost4m"
HEIGHT = 400.
US1 = {
    "US1_353778e_0": "P_353834e_0_0", "US1_353778e_1": "P_626135e_0_1",
    "US1_353552s_0": "P_353717s_0_0", "US1_353552s_1": "P_626133s_0_1",
}


def profile(top):
    # S01 radii in centimetres. Same 40-sided loft and bevel sequence as
    # tools/phase4a/signal_posts.py. The taper loses 6 mm per vertical metre.
    r = 12.5 - .006 * top
    return {round(top-dz, 1): radius for dz, radius in (
        (3.1, r+.006*3.1), (4.3, r-.2), (3.9, r+.9), (1.6, r+1.),
        (1., r+.6), (.5, .74*r), (0., .32*r))}


def remodel(rows):
    """Reuse the authored triangulation, seams, shoulder, bolts and footing."""
    old, new = profile(735.), profile(HEIGHT)
    remove, replacement = set(), []
    clamps = 0
    for index, (slot, *values) in enumerate(rows):
        zs = values[2:9:3]
        if max(zs) <= 13.001:
            continue
        remove.add(index)
        if min(zs) > 578 and max(zs) < 586:
            clamps += 1
            continue
        assert slot == 0 and max(zs) > 730
        for k in range(3):
            i = 3*k
            x, y, z = values[i:i+3]
            r = hypot(x, y)
            if z < 14:
                assert abs(z-11.9) < .001 and abs(r-(12.5-.006*z)) < .001
                continue
            height = round(z, 1)
            assert abs(r-old[height]) < .001 and abs(z-height) < .001
            top = round(height - (735.-HEIGHT), 1)
            factor = new[top] / r
            values[i:i+3] = x*factor, y*factor, top
            # The two shallow annuli at the crown have a longer radial run.
            # Keep hard edges and smooth splits, correcting the normal slope.
            nx, ny, nz = values[i+9:i+12]
            if height >= 734 and nz > .90:
                run = .6 if height == 734 else 0.
                scale = (.26*old[735.]/.32 + run) / (.26*new[HEIGHT]/.32 + run)
                norm = sqrt((nx*scale)**2 + (ny*scale)**2 + nz*nz)
                values[i+9:i+12] = nx*scale/norm, ny*scale/norm, nz/norm
        replacement.append(values)
    assert clamps == 424 and len(replacement) == 594
    return remove, {0: replacement}


def targets(plan, layout):
    """Only bare CG posts carrying walk brackets. No sign or mast seats."""
    placements = plan["placements"]
    posts = {k: r for k, r in placements.items() if r["mesh"] == ORIGINAL}
    assert posts.keys() == {k for k, p in layout["poles"].items() if p["kind"] == "pedestrian"}
    assert not any(r["host"] in posts for r in layout["plates"])
    groups, covered, mounts = {}, [], Counter()
    for key, post in posts.items():
        assert post["scale"] == [1, 1, 1]
        x, y, z = post["xyz_cm"]
        east, north, grade = layout["poles"][key]["xyz"]
        assert max(abs(x-100*east), abs(y+100*north), abs(z-100*(grade-10))) < .001
        seats = [r for r in placements.values() if r["mesh"] == "/Game/Streetscape/SM_Fred_WalkBracket"
                 and r["xyz_cm"][:2] == [x, y]]
        heights = []
        for seat in seats:
            h = seat["xyz_cm"][2] - z
            assert isclose(h, round(h), abs_tol=.001)
            radius = 12.5 - .006*h
            assert all(abs((12.5-.006*272)*s - radius) < .001 for s in seat["scale"][:2])
            heights.append(round(h))
        assert sorted(heights) in ([272], [272, 344]), key
        mounts.update(heights)
    for cell, spec in plan["cells"].items():
        for tag, group in spec["groups"].items():
            if group["mesh"] == ORIGINAL:
                assert tag == "PedestrianPost_" + cell and group["ids"]
                groups["Traffic_" + cell] = (tag, spec)
                covered.extend(group["ids"])
    assert Counter(covered) == Counter(posts.keys()) and len(posts) == 44 and len(groups) == 17
    extension = {k for k in placements if k.startswith("US1_")}
    if extension:
        assert extension == {name + suffix for name in US1 for suffix in ("_Bracket", "_Walk")}
        for name, host in US1.items():
            bracket = placements[name + "_Bracket"]
            xyz = posts[host]["xyz_cm"]
            assert bracket["xyz_cm"][:2] == xyz[:2]
            assert abs(bracket["xyz_cm"][2] - xyz[2] - 344.) < .001
    assert mounts == {272: 44, 344: 12 if extension else 8}
    return groups


def checked(create=False):
    """Return the proven variant. Pass create=True only during installation."""
    import unreal as u
    import ue_curb as mesh

    assert __debug__ and "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    source_file = mesh.package(ORIGINAL)
    assert sha256(source_file.read_bytes()).hexdigest() == SOURCE_SHA
    source = u.load_asset(ORIGINAL)
    assert source.get_num_triangles(0) == 2884 and not mesh.EDITOR.has_vertex_colors(source)
    settings = mesh.settings(source)
    assert settings["materials"] == ["/Game/Streetscape/M_Fred_Signal" + name
                                     for name in ("Graphite", "Gunmetal", "Footing")]
    channels = settings["channels"]
    dm, fmt = mesh.read(source), mesh.row(channels)
    data = mesh.triangles(dm, channels)
    drop, add = remodel(fmt.iter_unpack(data))
    wanted = [bytes(data[i:i+fmt.size]) for i in range(0, len(data), fmt.size) if i//fmt.size not in drop]
    wanted.extend(fmt.pack(0, *r) for r in add[0])
    assert len(wanted) == 2460
    signature = sha256(b"".join(wanted)).hexdigest()
    assets = u.EditorAssetLibrary
    new = create and not assets.does_asset_exist(VARIANT)
    if new:
        assert not mesh.package(VARIANT).exists()
        mesh.revise(dm, drop, add, channels)
        sm = assets.duplicate_asset(ORIGINAL, VARIANT)
        assert sm and sm.get_path_name() == OBJECT
        assets.remove_metadata_tag(sm, "Fred_Streetscape_Source")
        mesh.write(sm, dm, settings["build"])
        assets.set_metadata_tag(sm, TAG, signature)
    else:
        sm = u.load_asset(VARIANT)
    assert sm and sm.get_path_name() == OBJECT and str(assets.get_metadata_tag(sm, TAG)) == signature
    assert sm.get_num_triangles(0) == len(wanted) and mesh.settings(sm) == settings
    assert mesh.section_info(sm) == mesh.section_info(source)
    mesh.check_faces(sm, wanted, channels)
    mesh.check_faces(sm, wanted, channels, True)
    if new:
        assert assets.save_loaded_asset(sm, False)
    assert sha256(source_file.read_bytes()).hexdigest() == SOURCE_SHA
    return sm


def commandlet():
    """Audit each full cell before and after the one mesh substitution."""
    import unreal as u
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(HERE), str(HERE.parents[1] / "baseline")]
    import ue_curb as mesh
    os.environ["FRED_BLOCKS_MODE"] = "verify"
    import ue_blocks as b
    b.TAG = b.dt.TAG = "Traffic"
    b.d.DEST = VARIANT.rsplit("/", 1)[0]
    b.OUT = b.d.OUT = OUT / "pack"
    mode = os.environ["FRED_SHORT_POST"]
    assert __debug__ and mode in ("install", "verify")
    install = mode == "install"
    original = (b.OUT / "inputs.json").read_bytes()
    recorded = (b.OUT / "install.json").read_bytes()
    plan, receipt = json.loads(original), json.loads(recorded)
    assert sha256(original).hexdigest() == receipt["input_sha"] and plan["stock"][ORIGINAL] == SOURCE_SHA
    targets_by_cell = targets(plan, json.loads((OUT / "layout.json").read_bytes()))
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(mesh.LEVEL)
    desc = [d for d in b.W.get_actor_descs() if str(d.label) in targets_by_cell]
    assert len(desc) == len(targets_by_cell)
    b.W.load_actors([d.guid for d in desc])
    actors = {a.get_actor_label(): a for a in b.A.get_all_level_actors() if a.get_actor_label() in targets_by_cell}
    assert actors.keys() == targets_by_cell.keys()
    old = u.load_asset(ORIGINAL)
    cache = {ORIGINAL: old}
    edits, save = [], []

    def validate(label, support):
        actor = actors[label]
        tag, spec = targets_by_cell[label]
        row = receipt["actors"][label]
        assert actor.get_package().get_name() == row["package"]
        expected = dict(row["groups"])
        assert expected[tag]["mesh"] in (old.get_path_name(), OBJECT)
        expected[tag] = dict(expected[tag], mesh=support.get_path_name())
        cache[ORIGINAL] = support
        for name, group in spec["groups"].items():
            key = group["mesh"]
            if key not in cache:
                cache[key] = u.load_asset(expected[name]["mesh"])
        report = {"assets": {}}
        _, observed = b.cell(actor, label, spec, plan, cache, report, [])
        assert observed["groups"] == expected

    for desc_row in desc:
        label = str(desc_row.label)
        tag, _ = targets_by_cell[label]
        a = actors[label]
        assert desc_row.is_spatially_loaded and str(desc_row.actor_package) == a.get_package().get_name()
        assert str(desc_row.actor_package).startswith(b.d.ACTORS)
        all_parts = a.get_components_by_class(u.StaticMeshComponent)
        c, = [c for c in all_parts if c.component_has_tag(tag)]
        assert [p for p in all_parts if p.static_mesh and p.static_mesh.get_path_name().split(".")[0]
                in (ORIGINAL, VARIANT)] == [c]
        validate(label, c.static_mesh)
        if c.static_mesh == old:
            assert install, label
            edits.append((label, a, c))
        else:
            assert c.static_mesh.get_path_name() == OBJECT
    variant = checked(install)
    for label, a, c in edits:
        path = mesh.package(a.get_package().get_name())
        assert path.stat().st_nlink == 1
        before = OUT / "short_post" / "before" / path.relative_to(ROOT / "Content")
        assert before.resolve() == before
        before.parent.mkdir(parents=True, exist_ok=True)
        if not before.exists():
            with before.open("xb") as stream:
                stream.write(path.read_bytes())
        assert before.read_bytes() == path.read_bytes()
        a.modify()
        c.modify()
        assert c.set_static_mesh(variant)
        save.append(a.get_package())
    for label in actors:
        validate(label, variant)
    if save:
        assert install and u.EditorLoadingAndSavingUtils.save_packages(save, False)
    assert (b.OUT / "install.json").read_bytes() == recorded
    assert (b.OUT / "inputs.json").read_bytes() == original
    assert sha256(mesh.package(ORIGINAL).read_bytes()).hexdigest() == SOURCE_SHA
    brackets = sum(p["mesh"] == "/Game/Streetscape/SM_Fred_WalkBracket" for p in plan["placements"].values())
    u.log(f"R16 short post {mode}: 44 posts, {brackets} brackets, {len(actors)} cells, {len(save)} saved")


if __name__ == "__main__":
    commandlet()
