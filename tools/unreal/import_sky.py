"""Shared Market Square sky materials and map-specific lighting sequences.

The two sequence actors can be played, paused or scrubbed independently.
No camera tracks or input overrides. Running this file directly delegates
to import_main.py, which checks a built map or assembles it from 3M4.
"""
import hashlib
import math
from pathlib import Path
import runpy

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
SOURCE = ROOT / 'Saved/phase3n/T_MS_Clouds.png'
BASE = '/Game/MarketSquare/Sky'
ED = u.get_editor_subsystem(u.UnrealEditorSubsystem)
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
LEVELS = u.get_editor_subsystem(u.LevelEditorSubsystem)
ASSETS = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()
MEL = u.MaterialEditingLibrary
FPS = 30
DAY = 480
WEATHER = 180
LINEAR = u.MovieSceneKeyInterpolation.LINEAR

# No sphere UV seam. Camera-relative cloud plane flattens toward the horizon.
# Packed RGB gives density/relief and a stationary stereographic star field.
SHADER = """
float3 v = -Eye;
float h = saturate(v.z);
float2 uv = v.xy * (.18/(h+.12));
float2 wind = Seconds * float2(.00145,.00054);
float2 bank = Texture2DSample(Field, FieldSampler, uv - wind).rg;
float fine = Texture2DSample(Field, FieldSampler, uv*2.33 - wind*1.85).r;
float stars = Texture2DSample(Field, FieldSampler, v.xy*1.32/(1+h)).b;
float density = lerp(bank.r,fine,.16);
float cover = saturate(Coverage);
float storm = smoothstep(.57,1.,cover);
float threshold = .52 + (.5-cover)*.92;
float cloud = smoothstep(threshold-.085, threshold+.085, density);
cloud = lerp(cloud,1.,storm*.94)*smoothstep(.005,.115,h);

float3 sun = normalize(Solar.xyz);
float alignment = dot(v,sun);
float day = smoothstep(-.17,.23,sun.z);
float twilight = saturate(1.-abs(sun.z-.035)*4.3);
float towards = saturate(alignment*.5+.5);
float glow = twilight*(.13+.87*towards*towards);
float horizon = 1./(1.+h*5.);
float3 zenith = lerp(float3(.004,.009,.029),float3(.038,.199,.50),day);
float3 low = lerp(float3(.038,.061,.115),float3(.85,1.08,1.30),day);
float3 sky = lerp(zenith,low,horizon*horizon*1.15);
sky += glow * horizon * float3(1.88,.45,.085);
float3 white = lerp(float3(.027,.041,.075),float3(1.44,1.53,1.64),day);
white = lerp(white, float3(1.42,.52,.27),glow*.9);
float relief = saturate(.20+bank.g*.92-density*.32+fine*.14);
float3 paint = white * lerp(float3(.26,.34,.51),float3(1.15,1.11,1.04),relief);
paint = lerp(paint, white*(.19+.23*relief+.08*(1.-density)),storm);
paint = lerp(paint,sky,horizon*horizon*.81);
sky = lerp(sky,white*.33,storm*.77);

float fade = smoothstep(0.,.08,h);
float solar = max(0.,1.-alignment);
float lunar = max(0.,1.+alignment);
float3 disk = lerp(float3(1.,.37,.115),float3(1.,.91,.69),smoothstep(0.,.23,sun.z));
sky += fade*(1.-day)*max(0.,stars-.024)*.85;
sky += fade*disk*(8.*(1.-smoothstep(.000092,.00014,solar))+.83/(1.+110.*solar));
sky += fade*(1.-day)*float3(.65,.82,1.)*(1.35*(1.-smoothstep(.00022,.00029,lunar))+.08/(1.+95.*lunar));
return lerp(sky, paint, cloud);
"""


def set_props(obj, **kw):
    for key, value in kw.items():
        obj.set_editor_property(key, value)
    return obj


def create(name, cls, factory, folder=BASE):
    asset = TOOLS.create_asset(name, folder, cls, factory())
    assert asset, name
    return asset


def save(asset):
    assert ASSETS.save_loaded_asset(asset, False)
    return asset


def field():
    task = set_props(u.AssetImportTask(), filename=str(SOURCE), destination_path=BASE,
                     automated=True, save=False)
    TOOLS.import_asset_tasks([task])
    tex, = task.get_objects()
    assert tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
    set_props(tex, compression_settings=u.TextureCompressionSettings.TC_BC7, srgb=False)
    ASSETS.set_metadata_tag(tex, 'SourceSHA256', hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    return save(tex)


def daylight(seconds):
    # Stylized east to west arc at a 60 degree noon altitude, starting at 10am.
    t = math.tau * (seconds / DAY + 4/24)
    x, y, z = math.cos(t), .5*math.sin(t), math.sqrt(.75)*math.sin(t)
    pitch = -math.degrees(math.asin(z))
    yaw = 180 + math.degrees(math.atan2(y, x)) + (360 if math.pi < t < 3*math.pi else 0)
    return u.LinearColor(x, y, z, 1), pitch, yaw


def controls():
    mpc = create('MPC_MS_Sky', u.MaterialParameterCollection, u.MaterialParameterCollectionFactoryNew)
    cloud = set_props(u.CollectionScalarParameter(), parameter_name='Coverage', default_value=.5)
    sun = set_props(u.CollectionVectorParameter(), parameter_name='Solar', default_value=daylight(0)[0])
    set_props(mpc, scalar_parameters=[cloud], vector_parameters=[sun])
    return save(mpc)


def shader(mat, tex, mpc):
    MEL.delete_all_material_expressions(mat)
    set_props(mat, shading_model=u.MaterialShadingModel.MSM_UNLIT, is_sky=True, two_sided=True)
    def node(kind, x, y, **props):
        expr = MEL.create_material_expression(mat, getattr(u, 'MaterialExpression'+kind), x, y)
        return set_props(expr, **props)
    nodes = dict(
        Eye=node('CameraVectorWS', -800, -440),
        Seconds=node('Time', -800, -310),
        Field=node('TextureObject', -800, -160, texture=tex,
                   sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
        Coverage=node('CollectionParameter', -800, 120, collection=mpc, parameter_name='Coverage'),
        Solar=node('CollectionParameter', -800, 300, collection=mpc, parameter_name='Solar'))
    custom = node('Custom', -390, -100, code=SHADER, description='Painted Cirrus',
                  output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                  inputs=[set_props(u.CustomInput(), input_name=k) for k in nodes])
    for key, expr in nodes.items():
        assert MEL.connect_material_expressions(expr, '', custom, key), key
    assert MEL.connect_material_property(custom, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    return save(mat)


def spawn(name, cls, location=u.Vector()):
    a = ACTORS.spawn_actor_from_class(cls, location)
    a.set_actor_label(name)
    a.set_folder_path('Sky')
    return a


def setup(mat):
    by_name = {a.get_actor_label(): a for a in ACTORS.get_all_level_actors()}
    sun, sky = by_name['MS_Sun'], by_name['MS_Sky']
    assert ACTORS.destroy_actor(by_name['MS_Atmosphere'])
    assert ACTORS.destroy_actor(by_name['MS_Haze'])
    dome = spawn('MS_SkyDome', u.StaticMeshActor, u.Vector(-1500,7300,700))
    mesh = dome.static_mesh_component
    mesh.set_static_mesh(u.load_asset('/Engine/EngineSky/SM_SkySphere'))
    mesh.set_material(0, mat)
    mesh.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    mesh.set_cast_shadow(False)
    set_props(mesh, can_ever_affect_navigation=False)
    dome.set_actor_enable_collision(False)
    dome.set_actor_scale3d(u.Vector(1000,1000,1000))
    _, pitch, yaw = daylight(0)
    sun.set_actor_rotation(u.Rotator(pitch=pitch,yaw=yaw), False)
    light = sun.light_component
    light.set_atmosphere_sun_light(False)
    set_props(light, use_temperature=True, temperature=5700.)
    light.set_intensity(5.)
    fill = sky.light_component
    # An initial midnight capture would otherwise leave subsequent daylight dark.
    set_props(fill, real_time_capture=False, source_type=u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,
              cubemap=u.load_asset('/Engine/EngineResources/GrayLightTextureCube'))
    fill.set_intensity(.83)
    fill.recapture_sky()
    volume = spawn('MS_SkyExposure', u.PostProcessVolume)
    settings = volume.get_editor_property('settings')
    for k, v in dict(auto_exposure_min_brightness=1., auto_exposure_max_brightness=1.,
                     auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
                     auto_exposure_apply_physical_camera_exposure=False,
                     auto_exposure_bias=0.).items():
        settings.set_editor_property('override_'+k, True)
        settings.set_editor_property(k,v)
    set_props(volume, unbound=True, settings=settings)
    return sun, sky


def sequence(name, seconds, mpc, folder):
    seq = create('LS_MS_'+name, u.LevelSequence, u.LevelSequenceFactoryNew, folder)
    seq.set_display_rate(u.FrameRate(FPS,1))
    seq.set_playback_start(0)
    seq.set_playback_end(seconds*FPS)
    track = seq.add_track(u.MovieSceneMaterialParameterCollectionTrack)
    set_props(track,mpc=mpc)
    section = track.add_section()
    section.set_range(0, seconds*FPS)
    rate = seq.get_tick_resolution()
    return seq, section, rate.numerator // rate.denominator


def player(name, seq):
    save(seq)
    actor = spawn('MS_'+name, u.LevelSequenceActor)
    actor.set_sequence(seq)
    settings = actor.get_editor_property('playback_settings')
    set_props(settings, auto_play=True, loop_count=u.MovieSceneSequenceLoopCount(-1))
    set_props(actor, playback_settings=settings)
    return actor


def channels(seq, binding, cls, prop=None, kind=u.MovieSceneScriptingFloatChannel):
    track = binding.add_track(cls)
    if prop:
        track.set_property_name_and_path(prop,prop)
    section = track.add_section()
    section.set_range(0, seq.get_playback_end())
    return section.get_channels_by_type(kind)


def cycle(mpc, sun, sky, folder, prefix):
    seq, section, hz = sequence(prefix+'Day',DAY,mpc,folder)
    xform = channels(seq, seq.add_possessable(sun), u.MovieScene3DTransformTrack,
                     kind=u.MovieSceneScriptingDoubleChannel)
    pos = sun.get_actor_location()
    for ch, value in zip(xform, (pos.x,pos.y,pos.z,0,0,0,1,1,1)):
        ch.set_default(value)
    direct = seq.add_possessable(sun.light_component)
    ambient = seq.add_possessable(sky.light_component)
    power, = channels(seq,direct,u.MovieSceneFloatTrack,'Intensity')
    temp, = channels(seq,direct,u.MovieSceneFloatTrack,'Temperature')
    fill, = channels(seq,ambient,u.MovieSceneFloatTrack,'Intensity')
    tint = channels(seq,ambient,u.MovieSceneColorTrack,'LightColor')

    def ramp(x):
        s = min(1.,max(0.,x))
        return s*s*(3.-2.*s)

    # Both the disc and shadow direction derive from one arc.
    for t in range(0,DAY+1,2):
        vector, pitch, yaw = daylight(t)
        section.add_color_parameter_key('Solar',u.FrameNumber(t*hz),vector,LINEAR)
        s = vector.b
        light = ramp(s/.42)
        day = ramp((s+.20)/.57)
        for channel, value in zip([xform[4], xform[5], power, temp, fill, *tint],
                                  [pitch, yaw, 5.*light, 2400+3300*light, .24+.59*day,
                                   .39+.61*day, .60+.40*day, 1., 1.]):
            channel.add_key(u.FrameNumber(t*FPS),value,interpolation=LINEAR)
    return player('Day',seq)


def weather(mpc, sun, folder, prefix):
    seq, section, hz = sequence(prefix+'Weather',WEATHER,mpc,folder)
    tint = channels(seq,seq.add_possessable(sun.light_component),u.MovieSceneColorTrack,'LightColor')
    # The sequence fades direct light as the overcast closes in.
    for t, cover, transmission in [(0,.5,1.),(20,.5,1.),(46,1.,.035),(68,1.,.035),
                                   (90,.5,1.),(122,0.,1.),(145,0.,1.),(WEATHER,.5,1.)]:
        section.add_scalar_parameter_key('Coverage',u.FrameNumber(t*hz),cover,LINEAR)
        for channel, value in zip(tint,[transmission]*3+[1.]):
            channel.add_key(u.FrameNumber(t*FPS),value,interpolation=LINEAR)
    return player('Weather',seq)


def run():
    return runpy.run_path(str(ROOT / 'tools/unreal/import_main.py'))['run']()


if __name__ == '__main__':
    run()
