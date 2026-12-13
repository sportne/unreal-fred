"""Open and check the playable Market Square level, or build it once from 3M4.

Run in UE 5.9 with Play stopped and a clean editor. A normal checkout uses
the existing map, sky assets and sequences directly. For an initial build,
provide L_MarketSquare_3M4. If the shared sky materials are absent, first
run python tools/phase3n/clouds.py with NumPy and Pillow outside the editor.
The original sky test level and its map-specific sequences are never read.
"""
from pathlib import Path
import runpy

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
SKY = runpy.run_path(str(ROOT / 'tools/unreal/import_sky.py'))
ground_collision = runpy.run_path(str(ROOT / 'tools/unreal/ground_collision.py'))['ground_collision']
TEMPLATE = '/Game/MarketSquare/Streets/L_MarketSquare_3M4'
LEVEL = '/Game/MarketSquare/L_MarketSquare_Main'
FOLDER = '/Game/MarketSquare/Daylight'
SKY_ASSETS = [SKY['BASE'] + '/' + name for name in
              ('M_MS_Sky', 'MPC_MS_Sky', 'T_MS_Clouds')]
SEQUENCES = {name: FOLDER + '/LS_MS_Main' + name for name in ('Day', 'Weather')}
ASSETS = u.EditorAssetLibrary
LEVELS = SKY['LEVELS']
ED = SKY['ED']
ACTORS = SKY['ACTORS']


def clean():
    io = u.EditorLoadingAndSavingUtils
    if (LEVELS.is_in_play_in_editor() or ED.get_game_world() or
            io.get_dirty_map_packages() or io.get_dirty_content_packages()):
        raise RuntimeError('Stop Play and save or discard pending edits first.')


def materials():
    present = [ASSETS.does_asset_exist(path) for path in SKY_ASSETS]
    if all(present):
        mat, mpc, tex = map(u.load_asset, SKY_ASSETS)
        assert mat and mpc and tex
    else:
        assert not any(present), 'Restore the missing shared Sky packages before rebuilding'
        assert SKY['SOURCE'].is_file(), 'Run python tools/phase3n/clouds.py first'
        tex, mpc = SKY['field'](), SKY['controls']()
        mat = SKY['shader'](SKY['create']('M_MS_Sky', u.Material, u.MaterialFactoryNew),
                            tex, mpc)
    return mat, mpc


def verify():
    check_level()
    ground_collision()
    return LEVEL


def check_level():
    assert ED.get_editor_world().get_path_name().split('.')[0] == LEVEL
    actors = {a.get_actor_label(): a for a in ACTORS.get_all_level_actors()}
    assert not {'MS_Atmosphere', 'MS_Haze'}.intersection(actors)
    assert actors['MS_SkyDome'].static_mesh_component.get_material(0) == u.load_asset(SKY_ASSETS[0])
    settings = actors['MS_SkyExposure'].get_editor_property('settings')
    assert settings.get_editor_property('auto_exposure_method') == u.AutoExposureMethod.AEM_MANUAL
    for name, path in SEQUENCES.items():
        actor = actors['MS_' + name]
        playback = actor.get_editor_property('playback_settings')
        seq = actor.get_sequence()
        assert seq and seq == u.load_asset(path) and playback.auto_play, name
        assert seq.get_playback_end() == SKY['FPS'] * SKY[name.upper()], name
    for name in ('Road', 'Sidewalk', 'Junction', 'Ground', 'Garden'):
        actor = actors['M_' + name if name != 'Garden' else 'L_Site_Garden']
        mesh = actor.static_mesh_component.static_mesh
        assert mesh.get_path_name().split('.')[0] == '/Game/MarketSquare/Streets/3M4/SM_3M_' + name
    return LEVEL


def run():
    if not __debug__:
        raise RuntimeError('Enable Python assertions for sky and map generation')
    clean()
    if ASSETS.does_asset_exist(LEVEL):
        if ED.get_editor_world().get_path_name().split('.')[0] != LEVEL:
            assert LEVELS.load_level(LEVEL, u.LevelEditorUnsavedChangesPolicy.FAIL)
        clean()
        check_level()
        if ground_collision(migrate=True):
            assert LEVELS.save_current_level()
            clean()
        return verify()
    assert ASSETS.does_asset_exist(TEMPLATE), 'Restore or rebuild the streets template first'
    assert not any(map(ASSETS.does_asset_exist, SEQUENCES.values())), 'Existing main sequences'
    mat, mpc = materials()
    clean()
    assert LEVELS.new_level_from_template(LEVEL, TEMPLATE)
    assert ED.get_editor_world().get_path_name().split('.')[0] == LEVEL
    sun, sky = SKY['setup'](mat)
    # Possessables include level paths. Bind both cycles to the new lights.
    SKY['cycle'](mpc, sun, sky, FOLDER, 'Main')
    SKY['weather'](mpc, sun, FOLDER, 'Main')
    ACTORS.select_nothing()
    verify()
    assert LEVELS.save_current_level()
    clean()
    return LEVEL


if __name__ == '__main__':
    run()
