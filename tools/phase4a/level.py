"""UE 5.9. Make the MarketStreets test level once, or inspect the existing one."""
from pathlib import Path
import json
import math
import runpy
import unreal as u

HERE = Path(__file__).resolve().parent
guard = runpy.run_path(str(HERE / 'guard.py'))
ROOT, OUT, check = (guard[k] for k in ('ROOT', 'OUT', 'check'))
APIS = runpy.run_path(str(HERE.parent / 'phase4handoff/ue_c3.py'))
wp = APIS['wp']
A, ED, L, IO = wp.A, wp.ED, wp.L, wp.IO
TEMPLATE = '/Game/World/C3/L_Fredericksburg'
BASE = '/Game/World/MarketStreets'
MAP = BASE + '/L_MarketStreets'
MARK = 'Fred_MarketStreets'
wp.BASE, wp.MAP = BASE, MAP


def clean():
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    assert not ED.get_game_world() and not L.is_in_play_in_editor()
    assert not IO.get_dirty_content_packages() and not IO.get_dirty_map_packages()
    assert not A.get_selected_level_actors(), 'Deselect actors before running'


def original():
    """Capture properties expected to remain identical across level copies."""
    result = {}
    for name, a in wp.actors().items():
        if a.actor_has_tag(MARK):
            continue
        state = dict(cls=a.get_class().get_name(), folder=str(a.get_folder_path()),
                     tags=list(map(str,a.tags)), collision=a.get_actor_enable_collision())
        if name not in ('MS_Day','MS_Weather'):
            state['transform'] = [round(v, 5) for key in (
                a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
            ) for v in key.to_tuple()]
        if isinstance(a, u.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            state.update(wp.component(a), mesh=sm.get_path_name() if sm else None)
        result[name] = state
    return result


def audit():
    assert wp.package() == MAP
    live = wp.actors()
    assert 'MS_Walker' in live
    for cls,n in [(u.SkyLight,1),(u.DirectionalLight,1),(u.LevelSequenceActor,2)]:
        assert sum(isinstance(a,cls) for a in live.values()) == n
    out = dict(map=MAP, sequences=wp.sequences(), actors=len(live))
    prior = OUT / 'c3_actors.json'
    if prior.exists():
        before = json.loads(prior.read_bytes())
        now = original()
        changed = [k for k in before if before[k] != now.get(k)]
        assert not changed, changed[:12]
        out['retained'] = len(before)
    return out


def seed():
    clean()
    check()
    assert wp.package() == TEMPLATE
    assert not wp.E.does_asset_exist(MAP)
    assert not (ROOT / 'Content/World/MarketStreets').exists()
    (OUT / 'c3_actors.json').write_text(json.dumps(original(), indent=2))
    assert L.new_level_from_template(MAP, TEMPLATE) and wp.package() == MAP
    live = wp.actors()
    sky = runpy.run_path(str(HERE.parent / 'unreal/import_sky.py'))
    mpc = u.load_asset(sky['BASE'] + '/MPC_MS_Sky')
    for key in ('Day', 'Weather'):
        assert A.destroy_actor(live['MS_'+key])
    sky['cycle'](mpc, live['MS_Sun'], live['MS_Sky'], BASE+'/Sky', 'WP')
    sky['weather'](mpc, live['MS_Sun'], BASE+'/Sky', 'WP')
    A.select_nothing()
    audit()
    assert L.save_current_level()
    clean()
    assert L.load_level(TEMPLATE) and L.load_level(MAP)
    clean()
    result = dict(audit(), protected=check())
    (OUT / 'seed.json').write_text(json.dumps(result, indent=2))
    return result


def point(a,b,z):
    return wp.pos(*wp.xy(a,b),z)


def pavement(a,b,ignore,guess=None):
    above, below = (40,-5) if guess is None else (guess+.35,guess-.35)
    h = u.SystemLibrary.line_trace_single(ED.get_editor_world(), point(a,b,above), point(a,b,below),
        u.TraceTypeQuery.ECC_VISIBILITY, False, ignore, u.DrawDebugTrace.NONE)
    assert h, (a,b,guess)
    props = h.to_dict()
    return props['impact_point'].z / 100 + 10, props['hit_actor'].get_actor_label()


def elevations(queries):
    assert wp.package() in (TEMPLATE, MAP) or wp.package().startswith('/Temp/Untitled')
    live = wp.actors()
    ignore = [live['MS_Walker']] + [a for a in live.values() if a.actor_has_tag(MARK)]
    return [pavement(*q[:2],ignore,*q[2:]) for q in queries]
