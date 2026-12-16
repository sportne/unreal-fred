"""Capture the same recorded street-level views from copies of each saved level."""
from pathlib import Path
from types import SimpleNamespace
import asyncio
import json
import math
import runpy
import struct
import zlib
import unreal as u

env = runpy.run_path(str(Path(__file__).with_name('level.py')))
wp, ED, IO, A, L, OUT = [env[k] for k in ('wp','ED','IO','A','L','OUT')]
C3, TEST = env['TEMPLATE'], env['MAP']
# Street-frame eye, aim and pitch per the phase4handoff pilot, then perimeter additions.
VIEWS = dict(
    MS01=(6.5,7,7,55,0), MS02=(7,41.4,81,41.2,6), MS03=(51,41.4,81,40.7,6),
    MS04=(77.6,24,91,23,2), MS05=(91,21,42,41.2,-6), MS06=(93,6,4,6,-4),
    GeorgeAlley=(48.75,121,48.75,83,-2), CarolineAlley=(-2,41.25,28,41.25,4),
    Caroline=(2,91,8,34,1), PrincessAnne=(99,76,92,25,-1),
    George=(12,118,60,114,2), William=(8,1,64,7,3),
    WilliamCaroline=(-4,-4,13,11,3), WilliamAnne=(106,-4,89,13,-1),
    GeorgeAnne=(105,126,89,111,2), GeorgeCaroline=(-4,124,14,110,3))
DETAILS = dict(
    Bank=(23,-3.8,28,6.5,9), Pair=(26.65,-2.2,26.65,6.5,10),
    Lamp=(29.3,4.6,28.1,6.33,28), Base=(28.8,5.25,28.1,6.33,-46),
    ArmWilliam=(14,1,6.86,5,24), ArmAnne=(104,4,94.5,7.44,21),
    ArmGeorge=(89,123,93.48,115,23), BroadTree=(32.8,-5.8,32.8,6.7,12),
    BroadCaroline=(-4,92,6.2,92,13), BroadAnne=(105,55,93.7,54.3,14))
STREET = dict(
    CGwalk=(7.95,112.9,6.4,94,3), CGmast=(2.1,106.5,5.91,107.2,15),
    Caroline922=(-3.4,31,9,30.5,8), Hall=(103,46,90.8,41,8),
    HallWalk=(92,60,93,30,1), WilliamWalk=(7.9,2,50,7,5),
    WellGeorge=(60,113.3,58.5,114.1,-47),
    WellGeorgeLow=(59.9,113.1,58.5,114.1,-16,.31),
    WellGeorgeStep=(59.82,113.04,58.5,114.1,-16,.31),
    WellBankLow=(24.05,7.74,25.3,6.65,-9,.32),
    WellBankStep=(24.13,7.8,25.3,6.65,-9,.32),
    WellWide=(31.2,7.75,32.8,6.7,-36),
    GeorgeSun=(74,117,46,113,3), WilliamMast=(26.65,3.8,28.1,6.33,15))
FINAL = dict(
    CrownStreet=(4.95,3.95,7.07,5.94,20), CrownWalk=(8.41,7.92,7.08,5.94,25),
    WilliamBlade=(7.46,4.1,7.43,5.74,33), CarolineBlade=(5.05,6.34,6.86,6.36,28),
    Grip=(7.73,6.57,6.96,5.83,42), Hydrant=(4.52,101.15,5.98,101.8,-33),
    HydrantSide=(6.96,102.74,5.98,101.8,-41),
    PostCaroline=(4.35,63.2,5.9,60.55,-4), PostAnne=(97.05,27.55,94.05,27.55,-5),
    WilliamWest=(67.1,2.77,71.05,6.65,12))


def record(views):
    cams = {}
    heights = env['elevations']([v[:2] for v in views.values()])
    for (name,(a,b,c,d,pitch,*eye)),(floor,surface) in zip(views.items(), heights):
        x,y = wp.xy(a,b)
        z = floor+(eye[0] if eye else 1.68)
        tx,ty = wp.xy(c,d)
        cams[name] = [[x,y,z],[tx,ty,z+math.dist([x,y],[tx,ty])*math.tan(math.radians(pitch))],78]
    return cams


def check_png(path):
    """Validate chunks and remove any unused render-target buffer after IEND."""
    data = path.read_bytes()
    assert data.startswith(b'\x89PNG\r\n\x1a\n')
    pos = 8
    while True:
        size,kind = struct.unpack_from('>I4s',data,pos)
        end = pos + size + 8
        assert zlib.crc32(data[pos+4:end]) == struct.unpack_from('>I',data,end)[0],path
        pos = end+4
        if kind==b'IEND':
            break
    if pos<len(data):
        path.write_bytes(data[:pos])


async def capture(ctx, cams, dest, stage):
    world = ED.get_editor_world()
    camera = wp.core.spawn(ctx, 'StreetCamera', u.SceneCapture2D)
    A.select_nothing()
    cam = camera.capture_component2d
    cam.set_editor_property('capture_every_frame',False)
    cam.set_editor_property('capture_on_movement',False)
    cam.set_editor_property('capture_source',u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt = u.RenderingLibrary
    # Calibrated against the player viewport at Crown and the Caroline hydrant.
    # The sRGB variant adds another transfer curve to final LDR color.
    target = rt.create_render_target2d(world,1600,1000,u.TextureRenderTargetFormat.RTF_RGBA8)
    target.set_editor_property('target_gamma',2.2)
    cam.set_editor_property('texture_target',target)
    try:
        for name,(origin,aim,fov) in cams.items():
            eye = wp.pos(*origin)
            rot = u.MathLibrary.find_look_at_rotation(eye,wp.pos(*aim))
            camera.set_actor_location_and_rotation(eye,rot,False,True)
            cam.set_editor_property('fov_angle',fov)
            cam.capture_scene()
            await asyncio.sleep(.08)
            cam.capture_scene()
            rt.export_render_target(world,target,str(dest),stage+'_'+name+'.png')
            check_png(dest/(stage+'_'+name+'.png'))
    finally:
        cam.set_editor_property('texture_target',None)
        rt.release_render_target2d(target)


async def render(stage,views=VIEWS,group='standard',trial=False,fill=False,*,comparison=None):
    assert stage in ('before','after')
    source = C3 if stage == 'before' else TEST
    env['clean']()
    origin, camera = wp.package(), ED.get_level_viewport_camera_info()
    assert origin in (C3,TEST)
    path = OUT / (group+'_cameras.json')
    if comparison:
        assert not trial and not fill and origin==TEST
        source = TEST
        path = comparison/'cameras.json'
    if stage == 'before':
        assert source==origin or L.load_level(source)
        snapshot = record(views)
        if comparison and path.exists():
            assert snapshot==json.loads(path.read_bytes())
        else:
            path.write_text(json.dumps(snapshot,indent=2))
    cams = json.loads(path.read_bytes())
    assert set(cams)==set(views)
    dest = (comparison or OUT/group)/stage
    dest.mkdir(exist_ok=True,parents=True)
    env['clean']()
    assert IO.new_map_from_template(source,False)
    tmp = wp.package()
    assert tmp.startswith('/Temp/Untitled')
    ctx = SimpleNamespace(world=tmp,actors={},meshes={},records={},stages=[stage])
    try:
        if trial and stage=='after':
            place = runpy.run_path(str(Path(__file__).with_name('place.py')))
            rows = place['rows']()
            specs,checks = place['specs'](rows)
            for name,spec in specs.items():
                actor = place['assign'](None,name,spec)
                place['verify'](actor,name,spec)
            (dest/'trial.json').write_text(json.dumps(dict(checks=checks,rows=rows,
                radii_cm=place['collision'](rows)),indent=2))
            A.select_nothing()
        if fill:
            light = wp.core.spawn(ctx,'ReviewFill',u.DirectionalLight,wp.V(-150000,-20000,14000),
                                  u.Rotator(pitch=-25,yaw=50)).light_component
            light.set_mobility(u.ComponentMobility.MOVABLE)
            light.set_atmosphere_sun_light(False)
            light.set_cast_shadows(False)
            light.set_intensity(3.)
            A.select_nothing()
        wp.actors()['MS_Sky'].light_component.recapture_sky()
        await asyncio.sleep(1.5)
        await capture(ctx,cams,dest,stage)
    finally:
        for a in ctx.actors.values():
            assert A.destroy_actor(a)
        assert wp.package()==tmp and not IO.get_dirty_content_packages()
        assert all(p.get_path_name()==tmp for p in IO.get_dirty_map_packages())
        assert L.load_level(origin,u.LevelEditorUnsavedChangesPolicy.DISCARD)
        if camera:
            ED.set_level_viewport_camera_info(*camera)
    env['clean']()
    return len(cams)
