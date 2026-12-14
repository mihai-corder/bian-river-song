import sys, os, argparse, time, pathlib, json, importlib, traceback
import bpy
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))

def minimal_cameras():
    scene=bpy.context.scene
    world=bpy.data.worlds.new('Overcast spring light | calibration')
    world.use_nodes=True;scene.world=world
    nodes=world.node_tree.nodes;links=world.node_tree.links
    sky=nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA'
    sky.sun_elevation=.52;sky.sun_rotation=2.4;sky.sun_size=.022
    links.new(sky.outputs['Color'],nodes.get('Background').inputs['Color'])
    nodes.get('Background').inputs['Strength'].default_value=.32
    scene.view_settings.view_transform='AgX'
    bpy.ops.object.camera_add(location=(-32,-20,8.3))
    camera=bpy.context.object
    camera.name='Calibration view | along river'
    camera.rotation_euler=(Vector((2,1,2.3))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=36;camera.data.clip_end=500
    scene.camera=camera

def main():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    p=argparse.ArgumentParser();p.add_argument('--partial',action='store_true')
    p.add_argument('--revision',default='v05');p.add_argument('--engine',choices=['CYCLES','BLENDER_EEVEE_NEXT'],default='CYCLES')
    p.add_argument('--still',type=int);p.add_argument('--percent',type=int,default=50)
    p.add_argument('--samples',type=int,default=32)
    p.add_argument('--only',nargs='*',default=None)
    a=p.parse_args(argv)
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+',a.revision): raise ValueError('Invalid revision')
    (ROOT/'review').mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old=bpy.context.scene
    old.name='RISE OF THE BIAN | 汴河春晓'
    old.unit_settings.system='METRIC'
    old.unit_settings.scale_length=1
    modules=a.only if a.only is not None else ['landscape','architecture','river_assets','set_dressing','rural_detail','final_details','cinematography']
    have=[]
    for n in modules:
        module=ROOT/'src'/(n+'.py')
        if not module.is_file():
            if a.partial:
                print('PARTIAL: missing',n);continue
            raise RuntimeError('Required scene module missing: '+n)
        t=time.time()
        importlib.import_module(n).build()
        print('MODULE',n,round(time.time()-t,2),'seconds;',len(bpy.data.objects),'objects',flush=True)
        have.append(n)
    if 'cinematography' not in have:minimal_cameras()
    s=bpy.context.scene
    s.render.engine=a.engine
    s.render.resolution_x=2048;s.render.resolution_y=1080;s.render.resolution_percentage=100
    s.render.pixel_aspect_x=1.;s.render.pixel_aspect_y=1.
    s.render.fps=24;s.render.fps_base=1.
    s.frame_start=1;s.frame_end=1440
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.film_transparent=False
    s.render.filepath='//renders/frames/'
    s.render.use_file_extension=True
    s.cycles.samples=max(24,a.samples)
    s.cycles.use_denoising=True
    s.cycles.adaptive_threshold=.055
    s.cycles.max_bounces=7
    s.cycles.diffuse_bounces=3
    s.cycles.glossy_bounces=4
    s.cycles.transmission_bounces=4
    s.cycles.volume_bounces=1
    s.render.use_persistent_data=True
    s['design_note']="Inspired reconstruction of the Beijing Palace Museum's Northern Song version; visible evidence and hypothesized geometry are tracked separately."
    s['modules']=','.join(have)
    s['scene_revision']=a.revision
    s.frame_set(560 if len(s.timeline_markers) else 1)
    if s.camera:
        bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':
                ar.spaces.active.region_3d.view_perspective='CAMERA'
                ar.spaces.active.overlay.show_overlays=False
    tx=bpy.data.texts.new('ABOUT | 汴河春晓')
    tx.write('BIAN RIVER / 汴河春晓\n\nFull 3D reconstruction of selected locations from Zhang Zeduan’s Qingming scroll. See README.md and docs for uncertainty, iteration and render instructions. Geometry lives in named collections; the timeline cameras are editable and not a single-view compositing trick.')
    out=ROOT/('BianRiverSong_'+a.revision+'.blend')
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    inv={'blend':out.name,'revision':a.revision,'modules':have,'objects':len(bpy.data.objects),'meshes':len(bpy.data.meshes),'polygons':sum(len(m.polygons) for m in bpy.data.meshes),'materials':len(bpy.data.materials),'cameras':[c.name for c in bpy.data.objects if c.type=='CAMERA'],'markers':[(m.frame,m.camera.name if m.camera else None) for m in s.timeline_markers], 'engine':a.engine,'width':2048,'height':1080,'fps':24,'range':[1,1440]}
    (ROOT/'review'/('inventory_'+a.revision+'.json')).write_text(json.dumps(inv,indent=2,ensure_ascii=False),encoding='utf8')
    if a.still is not None:
        s.frame_set(a.still)
        s.render.resolution_percentage=a.percent
        s.cycles.samples=a.samples
        s.render.filepath=str(ROOT/'review'/('frame_%s_%04d.png'%(a.revision,a.still)))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':main()
