"""Explicit R16 Day sequence upgrade for UE 5.9 PythonScript commandlets.

FRED_R16_AMBIENT_MODE defaults to inspect. Use apply once on the original
pair, then verify in a fresh process. Never rebuild or rebind either map.
"""
from hashlib import sha256
import math
import os
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parents[3]
BEFORE = ROOT / "Saved/R16/ambient/before"
LEVELS = {
    "/Game/MarketSquare/Daylight/LS_MS_MainDay": "/Game/MarketSquare/L_MarketSquare_Main",
    "/Game/World/Regional/Sky/LS_MS_WPDay": "/Game/World/Regional/L_RegionalStream",
}
# Original Day and Weather package hashes, in that order.
PINS = {
    "/Game/MarketSquare/Daylight/LS_MS_MainDay": (
        "41040c94ddaaceb501360ba31c09c32a74b3ad3679c2dac935d0678efd2873ec",
        "785e38357797318b37cb9309b2418c5c9d65882097609beeebf7f408767431ac"),
    "/Game/World/Regional/Sky/LS_MS_WPDay": (
        "2943d364720e36646a83232b907504f697e01fd4d22050be917c3866dae77a45",
        "e16eabd66bce5ed51f7ecd4c14807d28ca37ae6f7afc068127fd8da1bfe30f16"),
}
# The original packages share all 12 other animated channels.
OTHER_KEYS = "c38f2cc559bdb5b30332e27aa5d9c4506150d86f5ca323f1f61d9256362c3025"


def source(path):
    file = ROOT / "Content" / (path.removeprefix("/Game/") + ".uasset")
    assert file.is_file() and file.resolve() == file, file
    return file


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def curves():
    # Mirror tools/unreal/import_sky.py. Taper the lift below F10 dawn and dusk.
    old, new = [], []
    for t in range(0, 481, 2):
        z = math.sqrt(.75)*math.sin(math.tau*(t/480 + 4/24))
        x = min(1., max(0., (z+.20)/.57))
        day = x*x*(3.-2.*x)
        old.append(.24 + .59*day)
        new.append(old[-1] + .12*max(0., 1. - day/.45)**2)
    return old, new


def checked_keys(u, channel):
    keys = list(channel.get_keys())
    if keys:
        assert len(keys) == 241
        for i, key in enumerate(keys):
            when = key.get_time()
            assert when.frame_number.value == 60*i and when.sub_frame == 0
            assert key.get_interpolation_mode() == u.RichCurveInterpMode.RCIM_LINEAR
    return keys


def inspect_sequence(u, path):
    seq = u.load_asset(path)
    assert isinstance(seq, u.LevelSequence) and seq.get_path_name().split(".")[0] == path
    fps = seq.get_display_rate()
    assert (fps.numerator, fps.denominator) == (30, 1)
    assert (seq.get_playback_start(), seq.get_playback_end()) == (0, 14400)
    sky, = [b for b in seq.get_bindings()
            if b.get_possessed_object_class() == u.SkyLightComponent.static_class()]
    assert sky.get_name() == "SkyLightComponent0" and sky.get_parent().get_name() == "MS_Sky"
    target, = [t for t in sky.get_tracks() if isinstance(t, u.MovieSceneFloatTrack)
               and str(t.get_property_name()) == "Intensity"]
    section, = target.get_sections()
    channel, = section.get_channels_by_type(u.MovieSceneScriptingFloatChannel)
    keys = checked_keys(u, channel)
    assert len(keys) == 241
    old, new = curves()
    def matches(values):
        return all(abs(key.get_value()-value) < 1e-6 for key, value in zip(keys, values))
    assert matches(old) or matches(new), f"Unexpected ambient values in {path}"
    state = "original" if matches(old) else "updated"

    tracks = list(seq.get_tracks()) + [t for b in seq.get_bindings() for t in b.get_tracks()]
    blocks = []
    for track in tracks:
        if track == target:
            continue
        part, = track.get_sections()
        for kind in (u.MovieSceneScriptingDoubleChannel, u.MovieSceneScriptingFloatChannel):
            for other in part.get_channels_by_type(kind):
                animated = checked_keys(u, other)
                if animated:
                    blocks.append(struct.pack("<241d", *(k.get_value() for k in animated)))
    signature = sha256(b"".join(sorted(blocks))).hexdigest()
    assert len(blocks) == 12 and signature == OTHER_KEYS, (path, len(blocks), signature)
    u.log(f"Ambient {path} {state} (241 keys, 12 other curves unchanged)")
    return seq, keys, state


def verify_binding(u, path):
    level = LEVELS[path]
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(level)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().split(".")[0] == level
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    day, = [a for a in actors if a.get_actor_label() == "MS_Day"]
    sky, = [a for a in actors if a.get_actor_label() == "MS_Sky"]
    assert day.get_editor_property("playback_settings").auto_play, level
    seq = day.get_sequence()
    assert seq and seq.get_path_name().split(".")[0] == path, level
    binding, = [b for b in seq.get_bindings()
                if b.get_possessed_object_class() == u.SkyLightComponent.static_class()]
    bound, = seq.locate_bound_objects(binding, world)
    assert bound == sky.light_component and bound.get_path_name().startswith(level + "."), level
    u.log(f"Ambient autoplay {path} targets {bound.get_path_name()}")


def run():
    import unreal as u
    if not __debug__:
        raise RuntimeError("Python assertions required")
    mode = os.environ.get("FRED_R16_AMBIENT_MODE", "inspect")
    assert mode in ("inspect", "apply", "verify")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    jobs = {}
    for path, (original, weather) in PINS.items():
        file = source(path)
        assert digest(source(path[:-3] + "Weather")) == weather, path
        if mode == "apply":
            assert file.stat().st_nlink == 1 and digest(file) == original, file
        seq, keys, state = inspect_sequence(u, path)
        if state == "original":
            assert digest(file) == original, file
        assert mode == "inspect" or state == ("original" if mode == "apply" else "updated")
        jobs[file] = seq, keys, original
    if mode == "apply":
        assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
        old, new = curves()
        for seq, keys, _ in jobs.values():
            for key, before, after in zip(keys, old, new):
                if before != after:
                    key.set_value(after)
        assert all(inspect_sequence(u, path)[2] == "updated" for path in PINS)
        BEFORE.mkdir(parents=True, exist_ok=True)
        assert BEFORE.resolve() == BEFORE
        for file, (_, _, original) in jobs.items():
            backup = BEFORE / file.name
            assert digest(file) == original
            if not backup.exists():
                with backup.open("xb") as out, file.open("rb") as src:
                    shutil.copyfileobj(src, out)
            assert backup.resolve() == backup and digest(backup) == original, backup
        for file, (seq, _, original) in jobs.items():
            assert digest(file) == original and file.stat().st_nlink == 1
            assert u.EditorAssetLibrary.save_loaded_asset(seq, False), file
    if mode == "verify":
        for path in PINS:
            verify_binding(u, path)
    u.log(f"Ambient {mode} passed")


if __name__ == "__main__":
    run()
