"""Blender headless loop: actual frames, atomic output, restartable render."""
import bpy, sys, argparse, json, time, pathlib, os, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def select_optix(s):
    addon=bpy.context.preferences.addons.get('cycles')
    if addon is None:raise RuntimeError('Cycles add-on not available')
    p=addon.preferences
    for backend in ['OPTIX','CUDA']:
        try:
            p.compute_device_type=backend
            p.refresh_devices()
            ds=[d for d in p.devices if d.type==backend]
            if ds:
                for d in p.devices:d.use=d.type==backend
                s.cycles.device='GPU'
                return backend+', '+', '.join(d.name for d in ds)
        except Exception:continue
    s.cycles.device='CPU'
    return 'CPU'

def jsonwrite(path,d):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    for n in range(5):
        try:tmp.replace(path);return
        except PermissionError:time.sleep(.10)
    raise RuntimeError('Could not replace render progress record.')

def ok_png(path,w,h):
    try:
        if path.stat().st_size<128:return False
        with path.open('rb') as f:
            header=f.read(24)
            if not header.startswith(b'\x89PNG\r\n\x1a\n') or struct.unpack('>II',header[16:24])!=(w,h):return False
            f.seek(-12,2);return f.read(12)[4:8]==b'IEND'
    except (OSError,struct.error):return False

def apply_camera(scene,frame):
    candidates=[m for m in scene.timeline_markers if m.camera and m.frame<=frame]
    if candidates:scene.camera=max(candidates,key=lambda m:m.frame).camera

def main():
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument('--engine',choices=['cycles','eevee'],default='cycles')
    p.add_argument('--samples',type=int,default=32);p.add_argument('--percent',type=int,default=100)
    p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=1440)
    p.add_argument('--list',default='')
    p.add_argument('--folder',default='renders/frames')
    p.add_argument('--camera',default='')
    p.add_argument('--review',action='store_true')
    p.add_argument('--adaptive',type=float,default=.047)
    a=p.parse_args(argv)
    d=(ROOT/a.folder).resolve()
    if ROOT.resolve() not in d.parents:raise RuntimeError('Render folder is outside project.')
    d.mkdir(parents=True,exist_ok=True)
    s=bpy.context.scene
    s.render.engine='CYCLES' if a.engine=='cycles' else 'BLENDER_EEVEE_NEXT'
    gpu=select_optix(s) if a.engine=='cycles' else 'Eevee'
    s.render.resolution_percentage=max(15,min(100,a.percent))
    s.render.use_file_extension=True
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=14
    s.render.use_persistent_data=True
    if a.engine=='cycles':
        s.cycles.samples=a.samples
        s.cycles.use_adaptive_sampling=True
        s.cycles.adaptive_threshold=a.adaptive
        s.cycles.adaptive_min_samples=min(12,max(6,a.samples//3))
        s.cycles.use_denoising=True
        try:
            s.cycles.denoiser='OPTIX' if gpu.startswith('OPTIX') else 'OPENIMAGEDENOISE'
        except (ValueError,TypeError):pass
        s.cycles.max_bounces=min(s.cycles.max_bounces,8)
    else:
        s.eevee.taa_render_samples=a.samples
    frames=[int(v) for v in a.list.split(',') if v.strip()] if a.list else list(range(a.start,a.end+1))
    if not frames or any(not 1<=f<=1440 for f in frames):raise ValueError('Frames must be in 1–1440.')
    w=int(s.render.resolution_x*s.render.resolution_percentage/100)
    h=int(s.render.resolution_y*s.render.resolution_percentage/100)
    mode={'scene':s.get('scene_revision','unknown'),'width':w,'height':h,'engine':a.engine,'device':gpu,'samples':a.samples,'adaptive':a.adaptive,'camera':a.camera or None}
    settings=d/'settings.json'
    if settings.is_file() and json.loads(settings.read_text(encoding='utf-8'))!=mode:
        raise RuntimeError('This folder contains images for different settings. Choose another output folder.')
    jsonwrite(settings,mode)
    progress=d/'progress.json'
    started=time.time();dur=[]
    remain=[f for f in frames if not ok_png(d/('%04d.png'%f),w,h)]
    before=len(frames)-len(remain)
    def status(state,completed,last=None,msg=None):
        med=sorted(dur)[len(dur)//2] if dur else None
        jsonwrite(progress,{**mode,'status':state,'frames_done':completed,'frames_total':len(frames),'last_frame':last,'recent_seconds_per_frame':round(med,2) if med else None,'estimated_seconds_remaining':round((len(frames)-completed)*med) if med else None,'worker_pid':os.getpid(),'elapsed_sec':round(time.time()-started,1),'error':msg,'updated_epoch':time.time()})
    status('running',before)
    try:
        for j,f in enumerate(remain):
            if (ROOT/'PAUSE_RENDER').exists() and not a.review:
                status('paused',before+j);return
            t=time.monotonic()
            s.frame_set(f)
            apply_camera(s,f)
            if a.camera:s.camera=bpy.data.objects[a.camera]
            if not s.camera:raise RuntimeError('Frame has no valid camera.')
            tmp=d/('%04d.in_progress.png'%f);final=d/('%04d.png'%f)
            s.render.filepath=str(tmp)
            bpy.ops.render.render(write_still=True)
            if not ok_png(tmp,w,h):raise RuntimeError('Blender did not write a complete expected PNG: '+str(f))
            tmp.replace(final)
            elapsed=time.monotonic()-t
            if j or len(remain)==1:dur.append(elapsed)
            dur=dur[-15:]
            print('FRAME %04d %s %.2fs'%(f,s.camera.name,elapsed),flush=True)
            status('running',before+j+1,f)
        status('complete',len(frames),frames[-1])
    except BaseException as e:
        status('failed',sum(ok_png(d/('%04d.png'%f),w,h) for f in frames),None,repr(e))
        raise

if __name__=='__main__':main()
