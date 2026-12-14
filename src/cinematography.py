"""Bian River Song | camera department, Blender 4.5 LTS.
One connected set; cameras are world-space transforms, not rendered cards.
Timeline cuts are bound to distinct cameras, without interpolating between cuts.
All optics and shot positions are art-direction hypotheses, not measured history.
"""
import math
import bpy
from mathutils import Vector

FPS, END = 24, 1440
OWN = "BRS Cine | "
# name, first, last, focal length in mm, aperture, camera start/end,
# optical target start/end, extra camera offset at the middle of the move.
SHOTS = (
    ("01 Country track", 1, 216, 32, 8.0,
     (-108.4, -31.5, 12.4), (-88.5, -22.4, 8.4),
     (-87.8, -24.5, 1.8), (-64.5, -9.9, 1.8), (0.1, 0.8, -0.18)),
    ("02 Moored cargo", 217, 456, 40, 6.3,
     (-47.0, -3.75, 2.05), (-35.8, -3.12, 1.70),
     (-37.5, 3.4, 1.52), (-25.2, 4.4, 1.55), (0, 0.2, 0.12)),
    ("03 Under the rainbow", 457, 744, 29, 8.0,
     (-31.3, -1.98, 2.65), (-15.2, -0.82, 3.24),
     (0.0, 0.1, 3.7), (0.4, 0.75, 3.50), (0.0, 0.45, -0.14)),
    ("04 Deck and market", 745, 936, 32, 8.0,
     (16.9, 8.2, 10.7), (13.3, -1.3, 10.2),
     (-1.0, 0.1, 4.55), (-1.6, -7.0, 3.7), (0.38, 0.0, 0.28)),
    ("05 Market before the gate", 937, 1200, 34, 6.3,
     (31.25, -25.5, 2.48), (41.9, -24.62, 2.56),
     (38.15, -19.1, 2.32), (48.0, -18.95, 2.73), (0.0, -0.3, -0.05)),
    ("06 Inside the walls", 1201, 1440, 32, 8.0,
     (85.7, -34.1, 18.8), (105.5, -47.7, 28.9),
     (55.9, -22.3, 6.4), (46.5, -12.4, 3.8), (0.25, -1.10, 0.48)),
)

# Additional uncut diagnostic angles; no geometry changes are needed to use them.
INSPECTION = (
    ("QA 01 | reverse span", (23.3, 3.6, 4.0), (0, 0, 3.25), 32),
    ("QA 02 | bank section", (3.6, -27, 15.0), (0, 1, 2), 30),
    ("QA 03 | market reverse", (83.0, -24, 2.6), (58, -24, 4.1), 34),
    ("QA 04 | river plan", (10, -29, 130), (10, -14, 0), 23),
)

def _group(parent, name):
    col = bpy.data.collections.new(OWN + name)
    parent.children.link(col)
    return col

def _object(col, label, data):
    ob = bpy.data.objects.new(label, data)
    col.objects.link(ob)
    return ob

def _camera(col, label, lens, fstop=8.0, use_dof=True):
    cam = bpy.data.cameras.new(label)
    cam.lens = lens
    cam.sensor_fit = 'HORIZONTAL'
    cam.sensor_width = 36.0
    cam.clip_start, cam.clip_end = 0.08, 1400.0
    cam.display_size = 0.7
    cam.dof.use_dof = use_dof
    cam.dof.aperture_fstop = fstop
    cam.dof.aperture_blades = 9
    ob = _object(col, label, cam)
    ob.rotation_mode = 'QUATERNION'
    return ob

def _place(cam, eye, target, prev=None):
    ray = Vector(target) - Vector(eye)
    q = ray.to_track_quat('-Z', 'Y')
    if prev is not None and prev.dot(q) < 0:
        q.negate()
    cam.location = eye
    cam.rotation_quaternion = q
    cam.data.dof.focus_distance = ray.length
    return q

def _smooth_camera(scene, col, shot):
    label, first, last, lens, fstop, a, b, c, d, bow = shot
    cam = _camera(col, label, lens, fstop)
    cam["shot_begin"] = first
    cam["shot_end"] = last
    # Ten evenly spaced keys preserve a shallow dolly arc. Add handles outside
    # each cut so shutter sampling and velocity are defined at both ends.
    a, b, c, d, bow = (Vector(x) for x in (a,b,c,d,bow))
    q = None
    for i in range(-1, 12):
        f = first + round((last-first)*i/10)
        t = (f-first)/(last-first)
        # A mild variable speed, rather than stopping at every camera cut.
        s = t - 0.045*math.sin(2*math.pi*t)
        p = a.lerp(b,s) + bow * (4.0*s*(1.0-s))
        target = c.lerp(d,s)
        q = _place(cam,p,target,q)
        cam.keyframe_insert(data_path='location',frame=f)
        cam.keyframe_insert(data_path='rotation_quaternion',frame=f)
        cam.data.dof.keyframe_insert(data_path='focus_distance',frame=f)
    marker = scene.timeline_markers.new(OWN+label, frame=first)
    marker.camera = cam
    return cam

def _sky(scene, lights):
    world = bpy.data.worlds.new(OWN+"spring atmosphere")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    def node(typ, x, y):
        n = tree.nodes.new(typ)
        n.location = x,y
        return n
    # An analytic sky dome with a single, separately sampled soft key.
    # With the solar disc disabled there is no second, conflicting shadow.
    sky = node('ShaderNodeTexSky', -560, 60)
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(31.0)
    sky.sun_rotation = math.radians(149.0)
    sky.altitude = 75.0
    sky.air_density = 1.12
    sky.dust_density = 2.65
    sky.ozone_density = 1.08
    sky.label = "Filtered spring daylight"
    bg = node('ShaderNodeBackground', -220, 60)
    bg.inputs['Strength'].default_value = 0.135
    out = node('ShaderNodeOutputWorld', 35, 60)
    tree.links.new(sky.outputs[0], bg.inputs['Color'])
    tree.links.new(bg.outputs[0], out.inputs['Surface'])
    sun = bpy.data.lights.new(OWN+"morning key", 'SUN')
    sun.energy = 3.15
    sun.angle = math.radians(1.25)
    sun.color = (1.0,0.84,0.66)
    sun.use_shadow = True
    ob = _object(lights, OWN+"morning key", sun)
    # Nishita rotation starts along +Y and rotates towards +X.
    a, h = sky.sun_rotation, sky.sun_elevation
    v = Vector((math.sin(a)*math.cos(h),math.cos(a)*math.cos(h),math.sin(h)))
    ob.location = v * 75.0
    ob.rotation_euler = (-v).to_track_quat('-Z','Y').to_euler()
    return world

def _atmosphere(scene, world):
    # World-space depth haze, not a plate or painted perspective. Uses a
    # distance pass, so all cameras have consistent, inexpensive extinction.
    view = scene.view_layers[0]
    view.use_pass_mist = True
    world.mist_settings.start = 10.0
    world.mist_settings.depth = 120.0
    world.mist_settings.falloff = 'QUADRATIC'
    scene.use_nodes = True
    tree = scene.node_tree
    result = next((n for n in tree.nodes if n.type == 'COMPOSITE'), None)
    if not result:
        result = tree.nodes.new('CompositorNodeComposite')
    source = next((n for n in tree.nodes if n.type == 'R_LAYERS'), None)
    if not source:
        source = tree.nodes.new('CompositorNodeRLayers')
    # Preserve any upstream color correction authored by another department.
    previous = result.inputs[0].links[0].from_socket if result.inputs[0].links else source.outputs['Image']
    if 'Mist' not in source.outputs:
        return
    source.location = (-720, 100)
    gain = tree.nodes.new('CompositorNodeMath')
    gain.name = OWN+"haze strength"
    gain.operation = 'MULTIPLY'
    gain.inputs[1].default_value = 0.44
    gain.location = (-455,-115)
    tree.links.new(source.outputs['Mist'],gain.inputs[0])
    mix = tree.nodes.new('CompositorNodeMixRGB')
    mix.name = OWN+"distance haze"
    mix.blend_type = 'MIX'
    mix.inputs[2].default_value = (0.55,0.625,0.70,1.0)
    mix.location = (-175,140)
    result.location = (70,140)
    tree.links.new(gain.outputs[0],mix.inputs[0])
    tree.links.new(previous,mix.inputs[1])
    tree.links.new(mix.outputs[0],result.inputs[0])

def build():
    scene = bpy.context.scene
    existing = bpy.data.collections.get(OWN+"cameras")
    if existing and scene.collection.children.get(existing.name) is not None:
        raise RuntimeError("Camera rig already exists. Build once into a clean scene.")
    scene.frame_start, scene.frame_end = 1, END
    r = scene.render
    r.fps, r.fps_base = FPS, 1.0
    r.resolution_x, r.resolution_y, r.resolution_percentage = 2048, 1080, 100
    r.pixel_aspect_x, r.pixel_aspect_y = 1.0,1.0
    r.film_transparent = False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=15
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.5
    r.engine='BLENDER_EEVEE_NEXT'
    e=scene.eevee
    if hasattr(e, 'taa_render_samples'):
        e.taa_render_samples = 32
    if hasattr(e, 'use_raytracing'):
        e.use_raytracing = True
    if hasattr(e, 'ray_tracing_method'):
        e.ray_tracing_method = 'SCREEN'
    # These defaults are dormant unless the caller selects Cycles.
    if hasattr(scene,'cycles'):
        c = scene.cycles
        c.samples, c.max_bounces, c.diffuse_bounces = 48, 6, 2
        c.glossy_bounces, c.transmission_bounces = 3, 4
        c.use_denoising = True
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.035
    cm = scene.view_settings
    cm.view_transform = 'AgX'
    try:
        cm.look = 'AgX - Medium High Contrast'
    except (TypeError, ValueError):
        pass
    cm.exposure, cm.gamma = -0.05, 1.0
    cams = _group(scene.collection,"cameras")
    qa = _group(cams, "reverse-angle inspection")
    lighting = _group(scene.collection, "lighting")
    world = _sky(scene,lighting)
    _atmosphere(scene,world)
    cut = [_smooth_camera(scene,cams,s) for s in SHOTS]
    for label, pos, target, lens in INSPECTION:
        _place(_camera(qa,label,lens,use_dof=False),pos,target)
    scene.camera = cut[0]
    scene.frame_set(1)
    scene["BRS_shot_guide"] = "1 / 217 / 457 / 745 / 937 / 1201. Four unbound QA cameras; choose a camera AFTER setting the frame."
    return cut
