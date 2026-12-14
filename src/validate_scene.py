"""Audit the actual saved project rather than the generator's working state."""
import bpy,sys,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent.parent
s=bpy.context.scene
expected=[1,217,457,745,937,1201]
cut=sorted(m.frame for m in s.timeline_markers if m.camera)
obs=list(bpy.data.objects)
checks={
"duration_60":s.frame_start==1 and s.frame_end==1440 and s.render.fps==24 and s.render.fps_base==1,
"dci2k":(s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(2048,1080,100),
"six_real_timeline_cameras":cut==expected and len({m.camera.name for m in s.timeline_markers if m.camera})==6,
"alternate_camera":len([o for o in obs if o.type=='CAMERA'])>=7,
"no_external_linked_scene_assets":not bool(bpy.data.libraries),
"ground_and_water":sum(o.type=='MESH' and ('bank relief' in o.name or '3D water surface' in o.name) for o in obs)>=3,
"native_editable_geometry":len(bpy.data.meshes)>90 and sum(len(m.polygons) for m in bpy.data.meshes)>250000,
"no_unpacked_fonts":not any(f.filepath and f.filepath!='<builtin>' and not f.packed_file and f.users>0 for f in bpy.data.fonts),
}
dates={}
for f in [1,108,216,217,336,456,457,600,744,745,840,936,937,1068,1200,1201,1320,1440]:
    s.frame_set(f)
    m=max([m for m in s.timeline_markers if m.camera and m.frame<=f],key=lambda m:m.frame)
    dates[f]={'shot':m.camera.name,'position':[round(c,4) for c in m.camera.matrix_world.translation]}
checks['all_six_cameras_move']=all(dates[a]['position']!=dates[b]['position'] for a,b in zip(expected,[216,456,744,936,1200,1440]))
report={"project":Path(bpy.data.filepath).name,"checks":checks,
        "named_cameras":[o.name for o in obs if o.type=='CAMERA'],"sampled_camera_positions":dates,
        "objects":len(obs),"vertices":sum(len(m.vertices) for m in bpy.data.meshes),
        "faces":sum(len(m.polygons) for m in bpy.data.meshes),
        "meshes":len(bpy.data.meshes),"materials":len(bpy.data.materials),
        "collections":len(bpy.data.collections)}
rev=s.get('scene_revision','unknown')
(R/'review').mkdir(exist_ok=True)
out=R/'review'/('validated_'+rev+'.json')
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(checks,ensure_ascii=False,indent=2),flush=True)
if not all(checks.values()):raise RuntimeError('Scene audit has failed checks: '+str([k for k,v in checks.items() if not v]))
