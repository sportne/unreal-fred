"""Apply or verify MarketStreets in both game maps. See square.md."""

from pathlib import Path
import json
import os
import runpy
import shutil
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "baseline")]
import square as plan
from square import MAIN, CITY, OWNER, ROOT, OUT, SOURCE, TAG, cloth

# Reuse the checked mesh and component helpers only. Never call the historical
# downtown installer or invoke its ISM material migration.
os.environ.update(FRED_DOWNTOWN_MODE="verify", FRED_DOWNTOWN_PROJECT=str(ROOT / "Fredericksburg.uproject"))
import ue_downtown as dt

MODE = os.environ["FRED_R16_SQUARE_MODE"]
APPLY = MODE == "apply"
CROWN = runpy.run_path(str(SOURCE / "crown.py"))
PLACE = CROWN["place"]
L, A, ED = PLACE["L"], PLACE["A"], PLACE["ED"]
S = u.StaticMeshComponent
E = u.EditorAssetLibrary
RETAINED = "9ab4c9e04c3b8a9f6b1d5f8908ce52959d1327c440d40ab103010ce38262e8da"


def write(name, record):
    f = OUT / (name + ".json")
    assert f.resolve() == f and (not f.exists() or f.stat().st_nlink == 1)
    f.write_text(json.dumps(record, sort_keys=True, indent=2, allow_nan=False), encoding="utf8")


def banner_meshes():
    assert plan.signed(cloth.PALETTE, plan.PINS[cloth.PALETTE], plan.sha(plan.file(cloth.PALETTE)))
    material = u.load_asset(cloth.PALETTE)
    assert isinstance(material, u.Material)
    report = {}
    for name in cloth.FABRICS:
        data, digest = cloth.fabric(name)
        package = f"{cloth.DEST}/SM_AlleyBanner_{name}"
        path = plan.file(package)
        if APPLY and not E.does_asset_exist(package):
            assert not path.exists(), path
            sm = dt.make(package, data, [material], False)
            E.set_metadata_tag(sm, TAG, digest)
            assert E.save_loaded_asset(sm, False)
        sm = u.load_asset(package)
        assert sm and E.get_metadata_tag(sm, TAG) == digest, package
        assert sm.get_num_sections(0) == 1 and sm.get_material(0) == material
        assert sm.get_num_triangles(0) == len(data[1])
        if not APPLY:
            dt.readback(sm, data)
        report[package] = dict(mesh=digest, package=plan.sha(path), triangles=len(data[1]))
    return report


def load(level):
    assert L.load_level(level)
    if level == CITY:
        descs = dt.W.get_actor_descs()
        owner, = [d for d in descs if str(d.label) == "M_Junction"]
        assert not owner.is_spatially_loaded and str(owner.actor_package) == OWNER
        forbidden = set(plan.read("installed")["actors"])
        assert all(str(d.label) not in forbidden for d in descs)
        # The neighboring blocks carry additional lamps, bins and crossings.
        dt.W.load_actors([d.guid for d in descs if str(d.label).startswith((
            "CityBlocks_X99Y99", "CityBlocks_X99Y100", "CityBlocks_X100Y99",
            "CityBlocks_X100Y100", "SM_Keep_C1_", "M_", "MS", "L_Site",
            "StreetFinish_X99Y99", "StreetFinish_X99Y100", "StreetFinish_X100Y99",
            "StreetFinish_X100Y100"))])
    live = A.get_all_level_actors()
    actors = {a.get_actor_label(): a for a in live}
    assert len(live) == len(actors)
    for key, actor in actors.items():
        if key.startswith(("M_", "MSI_", "L_Site", "BP_922_", "L_Alley")) or actor.actor_has_tag(PLACE["MARK"]):
            for c in actor.get_components_by_class(S):
                if c.static_mesh:
                    c.static_mesh.get_num_triangles(0)
    return actors


def source():
    ledger = plan.read("installed")
    assert plan.sha(PLACE["MAP_FILE"]) == ledger["map_sha256"] == plan.CROWN
    plan.published(PLACE["pub"]["packages"]())
    actors = load(PLACE["MAP"])
    assert len(actors) == 699
    assert {k for k, a in actors.items() if a.actor_has_tag(PLACE["MARK"])} == ledger["actors"].keys()
    rows = CROWN["turn"](PLACE["rows"]("character", match_package=plan.signed))
    specs, ground = PLACE["specs"](rows, "character", signed_visuals=True, match_package=plan.signed)
    assert {k: PLACE["fingerprint"](s) for k, s in specs.items()} == ledger["actors"]
    assert len(PLACE["collision"](rows)) == 71
    # Store paths, never references to objects from another world.
    placements = {}
    for key, spec in specs.items():
        PLACE["verify"](actors[key], key, spec)
        asset, loc, rot, scale, solid, hidden, _ = spec
        assert solid == hidden
        placements[key] = dict(mesh=asset.get_path_name().split(".")[0], hidden=hidden,
                               xyz_cm=loc.to_tuple(), rotation=[rot.pitch, rot.yaw, rot.roll],
                               scale=scale.to_tuple())
    for key, host, path in plan.banners(rows):
        placements[key] = dict(placements[host], mesh=path)
    assert len(placements) == 297
    assert max(abs(item["delta_mm"]) for item in ground.values()) < .1
    write("source", dict(ground=ground, placements=placements))
    return rows, placements


def retained(actors):
    data = {}
    for key, actor in actors.items():
        if not key.startswith(("MSG_", "MSI_", "M_", "L_", "BP_922_", "BP_OldTownHall_")):
            continue
        components = {}
        for c in actor.get_components_by_class(S):
            if not c.static_mesh or (key == "M_Junction" and c != actor.root_component):
                continue
            t = c.get_world_transform()
            components[c.get_name()] = dict(asset=c.static_mesh.get_path_name(), location=t.translation.to_tuple(),
                rotation=t.rotation.rotator().to_tuple(), scale=t.scale3d.to_tuple(),
                materials=[m.get_path_name() if m else None for m in c.get_materials()],
                profile=str(c.get_collision_profile_name()), visible=c.is_visible(),
                hide=c.get_editor_property("hidden_in_game"))
        data[key] = dict(components=components)
    digest = plan.retained(data)
    if digest != RETAINED:
        write("retained_drift", data)
        raise RuntimeError(f"Original fixtures or block changed: {digest}")


def check_grounds(rows, walker):
    # Before adding blockers, trace from just above each recorded surface.
    # Afterwards compare the signed ground components, since a trace starting
    # inside a post can hit that post before hitting the ground it stands on.
    for row in rows:
        point = row["position"][:2]
        expected = row["ground_z"]
        actual, support = PLACE["env"]["pavement"](*point, [walker], expected)
        assert support in ("M_Junction", "M_Sidewalk", "M_Ground"), (row["id"], support)
        assert abs(actual - expected) < .0001, (row["id"], expected, actual)


def check_collision(rows, owner):
    point = PLACE["point"]
    radii = {}
    for row in rows:
        for key, radius, height, x, y, z in PLACE["proxies"](row):
            end = point(x, y, z + height/2)
            start = point(x + radius + .2, y, z + height/2)
            h = u.SystemLibrary.line_trace_single(ED.get_editor_world(), start, end,
                u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE)
            assert h, key
            hit = h.to_dict()
            assert hit["hit_actor"] == owner and hit["hit_component"].component_has_tag(TAG + key), key
            measured = (hit["impact_point"] - end).length()
            assert abs(measured - radius*100) < 1, (key, measured)
            radii[key] = measured
    assert len(radii) == 71
    return radii


def check_duplicates(actors, placements, owner):
    targets = {}
    for row in placements.values():
        if not row["hidden"]:
            targets.setdefault(row["mesh"], []).append(u.Vector(*row["xyz_cm"]))
    for key, actor in actors.items():
        assert key not in placements and not actor.actor_has_tag(PLACE["MARK"]), key
        if actor == owner:
            continue
        for c in actor.get_components_by_class(S):
            assert not any(str(t).startswith(TAG) for t in c.get_editor_property("component_tags"))
            if not c.static_mesh:
                continue
            points = targets.get(c.static_mesh.get_path_name().split(".")[0])
            if not points:
                continue
            if isinstance(c, dt.ISM):
                locations = (c.get_instance_transform(i, True).translation for i in range(c.get_instance_count()))
            else:
                locations = [c.get_world_transform().translation]
            for pos in locations:
                assert all((pos - p).length() > 1 for p in points), (key, c.get_name(), pos)


def install(level, rows, placements):
    actors = load(level)
    owner = actors["M_Junction"]
    package = OWNER if level == CITY else MAIN
    assert owner.get_package().get_name() == package
    assert owner.get_actor_enable_collision() and owner.get_actor_location() == u.Vector(0, 0, 0)
    assert owner.root_component.get_editor_property("mobility") == u.ComponentMobility.STATIC
    retained(actors)
    check_duplicates(actors, placements, owner)
    before = owner.get_components_by_class(S)
    file = plan.file(package)
    create = plan.needs_install(package, len(before), plan.sha(file), APPLY)
    if create:
        check_grounds(rows, actors["MS_Walker"])
        owner.modify()
    distances = plan.ranges(rows)
    # One child per reviewed ID preserves independently adjustable transforms,
    # stock material slots and the ability to trace a specific walking proxy.
    meshes = {r["mesh"]: u.load_asset(r["mesh"]) for r in placements.values()}
    assert all(isinstance(sm, u.StaticMesh) for sm in meshes.values())
    for sm in meshes.values():
        sm.get_num_triangles(0)
    data = dict(meshes={r["mesh"]: dict(hidden=r["hidden"]) for r in placements.values()},
                placements=placements)
    for key, row in placements.items():
        group = dict(ids=[key], mesh=row["mesh"], shadow=not row["hidden"],
                     distance=distances[key] if level == CITY else 0)
        dt.component(owner, TAG + key, group, meshes[row["mesh"]], data, create, {})
    assert len(owner.get_components_by_class(S)) == 298
    retained(actors)
    sky = dt.sky(actors) if level == CITY else runpy.run_path(str(ROOT/"tools/unreal/import_main.py"))["verify"]()
    radii = check_collision(rows, owner)
    if create:
        assert plan.sha(file) == plan.PINS[package]
        if level == CITY:
            assert u.EditorLoadingAndSavingUtils.save_packages([owner.get_package()], False)
        else:
            assert L.save_current_level()
        assert plan.sha(file) != plan.PINS[package]
    u.log(f"Square16 {level} {len(placements)} components, {len(radii)} collisions, saved={create}")
    return dict(saved=create, package=package, sha=plan.sha(file), sky=sky, retained=RETAINED, radii=radii)


def backup():
    for package in (MAIN, OWNER):
        src = plan.file(package)
        assert src.stat().st_nlink == 1
        if plan.sha(src) == plan.PINS[package]:
            dst = OUT / "before" / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            assert dst.resolve() == dst
            if not dst.exists():
                shutil.copy2(src, dst)
            assert plan.sha(dst) == plan.PINS[package]


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert MODE in ("apply", "verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    OUT.mkdir(parents=True, exist_ok=True)
    assert OUT.resolve() == OUT
    rows, placements = source()
    if APPLY:
        backup()
    report = dict(source=plan.CROWN, placements=plan.digest(placements), assets=banner_meshes())
    for level in (MAIN, CITY):
        report[level] = install(level, rows, placements)
    assert plan.sha(PLACE["MAP_FILE"]) == plan.CROWN
    plan.published(PLACE["pub"]["packages"]())
    write(MODE, report)
    u.log(f"Square16 {MODE} complete")


if __name__ == "__main__":
    main()
