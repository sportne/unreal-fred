"""Install both surface corrections from the original Regional meshes in one pass.

Use a UE PythonScript commandlet with -AllowCommandletRendering and
FRED_LINK_SURFACE=read before editing. Run race.py and rocky.py on desktop
Python, then this file to stage their deltas. Review install/surfaces.json
under Saved/R16Connections. Use FRED_LINK_SURFACE=apply and verify in two
fresh rendering commandlets. Never reapply over installed corrections.

For the US 1 marking infill alone use lines_read, race_paint.py, this file
with --lines, then lines_apply and lines_verify. Its receipts are in lines/.

If interrupted, close UE and keep the original input and inventory. With an
intact saved.json retry verify. After a partial save compare the owner's
hash and surface_backup files to inventory.json and rule out later edits.
Restore only the changed meshes listed in surfaces.json from those verified
copies. Recheck original package hashes before retiring the failed backup and
retrying apply. Leave the actors, shared road and traffic receipts alone.
"""
from collections import defaultdict
import json
import math
import os
from pathlib import Path
from struct import Struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ue_patch import ROOT, digest, read

OUT = ROOT / "Saved/R16Connections/install"
TAG = "R16_Links"
SOURCES = {
    "X95Y94": "CityBlocks/SM_X95Y94_Surface00_64ae37a1a5ab",
    "X95Y94_Apron": "CityBlocks/SM_X95Y94_Apron00_8121895c25e5",
    "X101Y103": "CityBlocks/SM_X101Y103_Surface00_9b128c6457a9",
    "X102Y103": "CityBlocks/SM_X102Y103_Surface00_e18234ef8215",
    "C315": "Traffic/SM_Curb_C315",
    "C320": "Traffic/SM_Curb_C320",
}
SITES = {"race": ((-1211.89, 1349.64), (-1225.01, 1365.84), 20.),
         "rocky": ((515.15, -809.39), (425.55, -852.56), 20.),
         "lines": ((-1229.93, 1356.34), (-1220.09, 1375.35), 5.)}
OWNERS = {"race": {"X95Y94"}, "rocky": {"C315", "X101Y103", "X102Y103"}}
EXTRA_SLOTS = {
    "C315": ["/Game/MarketSquare/Exteriors_3L1/MI_3L_Sod", "/Game/MarketSquare/StreetLife/M_MS_Cobble",
             "/Game/MarketSquare/StreetLife/M_MS_Stone", "/Game/Streetscape/M_Fred_SignIron"],
    "X95Y94": ["/Game/RegionalGround/MI_Ground_C320", "/Game/MarketSquare/Streets/MI_3M_Curb",
               "/Game/MarketSquare/Streets/MI_3M_Gutter"],
}
FINISH = "Finish_X95Y95"
PAINT = ["/Game/MarketSquare/Streets/3M2/MI_3M_Stripe", "/Game/World/Regional/StreetFinish/MI_R16_Center"]


def paint_only():
    global OUT, SOURCES, OWNERS, EXTRA_SLOTS
    OUT = OUT.parent/"lines"
    SOURCES = {FINISH: "StreetFinish/SM_Finish_X95Y95_0b1d4f631ef5"}
    OWNERS = {"lines": {FINISH}}
    EXTRA_SLOTS = {}


def sha(file):
    return digest(file.read_bytes())


def delta(key, pin):
    """Validate every replacement and preserve the raw rows outside both cuts."""
    area, = [site for site, keys in OWNERS.items() if key in keys]
    folder = OUT.parent / area / "output"
    src, dst = OUT/"input"/key, folder/key
    before, after = read(src.parent, key), read(folder, key)
    assert before["asset"] == pin["mesh"] == "/Game/World/Regional/"+SOURCES[key]
    assert before["package_sha256"] == pin["package_sha256"]
    assert before["labels"] == pin["settings"]["materials"]
    assert before["uv_count"] == pin["settings"]["channels"]
    assert before["rendered"] == before["count"]
    assert after["input_count"] == before["count"] and after["input_sha256"] == before["sha256"]
    for name in ("asset", "package_sha256", "uv_count", "origin_cm"):
        assert before[name] == after[name], (key, name)
    labels = after["labels"]
    assert labels == before["labels"] + EXTRA_SLOTS.get(key, []) and len(set(labels)) == len(labels)
    base, extra = (p.with_suffix(".bin").read_bytes() for p in (src, dst))
    fmt = Struct("<i" + "f" * (18 + 6*before["uv_count"]))
    for raw, meta in ((base, before), (extra, after)):
        assert digest(raw) == meta["sha256"] and len(raw) == fmt.size*meta["count"] > 0
    indices = dst.with_suffix(".drop").read_bytes()
    assert digest(indices) == after["drop_sha256"]
    drop = {i for i, in Struct("<i").iter_unpack(indices)}
    assert len(indices) == 4*len(drop) == 4*after["drop_count"]
    assert all(0 <= i < before["count"] for i in drop)

    a, b, radius = SITES[area]
    dx, dy = b[0]-a[0], b[1]-a[1]
    x0, y0, z0 = before["origin_cm"]

    def check(face):
        slot, *values = face
        assert 0 <= slot < len(labels) and all(map(math.isfinite, values))
        assert len({tuple(values[i:i+3]) for i in (0, 3, 6)}) == 3
        for i in (0, 3, 6):
            x = (x0 + values[i])/100 - a[0]
            y = -(y0 + values[i+1])/100 - a[1]
            t = min(1., max(0., (x*dx+y*dy)/(dx*dx+dy*dy)))
            assert math.hypot(x-t*dx, y-t*dy) < radius, (key, x, y)
            assert -10 < (z0 + values[i+2])/100 < 20
        return slot, values

    if key in ("C315", "X95Y94", FINISH):
        assert not drop
    if key == FINISH:
        assert before["package_sha256"] == "43c1d904fc8522df068d4fc22667fd9ee0d49634aabd0bb9ed583e0d83bc4bc6"
        assert labels == PAINT and pin["owner"]["profile"] == "NoCollision"
    for i in drop:
        check(fmt.unpack_from(base, i*fmt.size))
    added = defaultdict(list)
    for face in fmt.iter_unpack(extra):
        slot, values = check(face)
        added[slot].append(values)
    assert set(range(len(before["labels"]), len(labels))) <= added.keys()
    if key == "C315":
        assert len(added[len(labels)-1]) == 140  # two posts and three rails
    wanted = [base[i:i+fmt.size] for i in range(0, len(base), fmt.size) if i//fmt.size not in drop]
    wanted.extend(extra[i:i+fmt.size] for i in range(0, len(extra), fmt.size))
    if key == FINISH:
        assert len(wanted) == len(set(wanted)), "Repeated paint"
    summary = dict(input=before["sha256"], labels=labels, dropped=len(drop), added=after["count"],
                   count=len(wanted), stamp=digest(b"".join(wanted)), origin_cm=before["origin_cm"])
    return summary, drop, added, wanted


def plan():
    pins = read(OUT, "inventory")
    assert pins.keys() == SOURCES.keys()
    changes = {}
    for area, allowed in OWNERS.items():
        keys = {f.stem for f in (OUT.parent/area/"output").glob("*.drop")}
        assert keys == allowed, keys
        for key in sorted(keys):
            changes[key] = delta(key, pins[key])[0]
    slots = PAINT if FINISH in changes else [m for group in EXTRA_SLOTS.values() for m in group]
    materials = {slot: sha(ROOT/"Content"/(slot[6:]+".uasset")) for slot in slots}
    return dict(inventory=sha(OUT/"inventory.json"), materials=materials, changes=changes)


def stage():
    assert not (OUT/"surface_backup").exists() and not (OUT/"saved.json").exists()
    manifest = plan()
    (OUT/"surfaces.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def scene():
    names = {k: ("Street" + k if k == FINISH else
                 "CityBlocks_" + k.split("_")[0] if k.startswith("X") else
                 "SM_WP_" + k + "_terrain_block") for k in SOURCES}
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    wp = u.WorldPartitionBlueprintLibrary
    descs = [d for d in wp.get_actor_descs() if str(d.label) in names.values()]
    assert {str(d.label) for d in descs} == set(names.values()), [str(d.label) for d in descs]
    wp.load_actors([d.guid for d in descs])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    for key, path in SOURCES.items():
        label = names[key]
        desc, = [d for d in descs if str(d.label) == label]
        a, = [a for a in actors if a.get_actor_label() == label]
        assert str(desc.actor_package) == a.get_package().get_name()
        assert str(desc.actor_package).startswith(LEVEL.replace("/Game/", "/Game/__ExternalActors__/") + "/")
        asset = "/Game/World/Regional/" + path
        c, = [c for c in a.get_components_by_class(u.StaticMeshComponent)
              if c.static_mesh and c.static_mesh.get_path_name().split(".")[0] == asset]
        assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        yield key, a, c, dict(asset=asset, origin_cm=list(c.get_world_location().to_tuple()))


def survey():
    assert not (OUT/"inventory.json").exists()
    owners = {}
    for key, a, c, spec in scene():
        owners[key] = (a, c)
        curb.export(key, spec, c.static_mesh, OUT)
    curb.inventory({}, owners, OUT)


def revise(key, sm, pin, change, drop, additions):
    """Check the exact live order before using indices from the desktop cut."""
    dm = curb.read(sm)
    channels = pin["settings"]["channels"]
    assert digest(curb.triangles(dm, channels)) == change["input"], key
    curb.revise(dm, drop, additions, channels)
    assert dm.get_triangle_count() == change["count"]
    sections = curb.section_info(sm)
    sm.modify()
    slots = list(sm.get_editor_property("static_materials"))
    for path in change["labels"][len(slots):]:
        assert package(path).is_file()
        material = u.load_asset(path)
        assert isinstance(material, u.MaterialInterface) and material.get_path_name().split(".")[0] == path
        name = f"S{len(slots)}_{material.get_name()}"
        slot = u.StaticMaterial()
        slot.set_editor_property("material_interface", material)
        slot.set_editor_property("material_slot_name", u.Name(name))
        slots.append(slot)
        sections["slots"].append(name)
        sections["collision"].append(True)
    if len(slots) > len(pin["settings"]["materials"]):
        sm.set_editor_property("static_materials", slots)
    curb.write(sm, dm, pin["settings"]["build"])
    E.set_metadata_tag(sm, TAG, change["stamp"])
    return sections


def process(apply):
    approved = read(OUT, "surfaces")
    assert approved == plan()
    pins = read(OUT, "inventory")
    backup = OUT/"surface_backup"
    if apply:
        assert not backup.exists() and not (OUT/"saved.json").exists()
        saved = {}
    else:
        saved = read(OUT, "saved")
        assert saved.keys() == approved["changes"].keys()
    pending = {}
    for key, actor, c, spec in scene():
        sm = c.static_mesh
        pin = pins[key]
        assert spec["asset"] == pin["mesh"] and curb.identity(actor, c) == pin["owner"]
        owner = pin["owner"]["actor"]
        assert sha(package(owner)) == pin["actor_sha256"]
        assert list(map(str, E.find_package_referencers_for_asset(pin["mesh"], False))) == [owner] == pin["refs"]
        file = package(pin["mesh"])
        assert file.stat().st_nlink == 1
        if apply or key not in approved["changes"]:
            assert sha(file) == pin["package_sha256"] and curb.settings(sm) == pin["settings"]
            assert not E.get_metadata_tag(sm, TAG)
        if key not in approved["changes"]:
            continue
        assert c.is_visible() and not c.get_editor_property("hidden_in_game")
        change, drop, additions, wanted = delta(key, pin)
        assert change == approved["changes"][key] and change["origin_cm"] == spec["origin_cm"]
        if apply:
            sections = revise(key, sm, pin, change, drop, additions)
            pending[key] = file, sm
            saved[key] = dict(sections=sections, stamp=change["stamp"])
        else:
            assert sha(backup/file.name) == pin["package_sha256"]
            assert sha(file) == saved[key]["sha"] != pin["package_sha256"]
            assert saved[key]["stamp"] == change["stamp"]
            sections = saved[key]["sections"]
        assert E.get_metadata_tag(sm, TAG) == change["stamp"]
        assert curb.settings(sm) == dict(pin["settings"], materials=change["labels"]), key
        assert curb.section_info(sm) == sections and not curb.EDITOR.has_vertex_colors(sm), key
        assert sm.get_num_triangles(0) == change["count"], key
        assert curb.identity(actor, c) == pin["owner"], key
        for render in (False, True):
            curb.check_faces(sm, wanted, pin["settings"]["channels"], render)
        u.log(f"R16 links checked source and render {key} {change['count']} faces")
    if apply:
        assert pending.keys() == approved["changes"].keys()
        backup.mkdir()
        for key, (file, _) in pending.items():
            with (backup/file.name).open("xb") as stream:
                stream.write(file.read_bytes())
            assert sha(backup/file.name) == pins[key]["package_sha256"]
        for key, (file, sm) in pending.items():
            assert sha(file) == pins[key]["package_sha256"] and E.save_loaded_asset(sm, False)
            saved[key]["sha"] = sha(file)
            assert saved[key]["sha"] != pins[key]["package_sha256"]
        (OUT/"saved.json").write_text(json.dumps(saved, indent=2))
    assert all(sha(package(p["owner"]["actor"])) == p["actor_sha256"] for p in pins.values())
    u.log(f"R16 links {'saved' if apply else 'verified'} {sorted(saved)}")


if __name__ == "__main__":
    if not __debug__ or OUT != OUT.resolve():
        raise RuntimeError("Use assertions and local staging")
    mode = os.environ.get("FRED_LINK_SURFACE")
    if (mode and mode.startswith("lines_")) or (mode is None and sys.argv[1:] == ["--lines"]):
        paint_only()
        assert OUT == OUT.resolve()
        if mode:
            mode = mode.removeprefix("lines_")
    if mode is None:
        assert sys.argv[1:] in ([], ["--lines"])
        print(json.dumps(stage(), indent=2))
    else:
        import ue_curb as curb
        from ue_curb import u, E, LEVEL, package
        flags = u.SystemLibrary.get_command_line().lower().split()
        assert "-run=pythonscript" in flags and "-allowcommandletrendering" in flags and "-nullrhi" not in flags
        assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
        assert mode in ("read", "apply", "verify")
        if mode == "read":
            survey()
        else:
            process(mode == "apply")
