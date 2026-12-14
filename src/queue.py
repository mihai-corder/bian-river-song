"""Launch approved jobs locally; fail visibly and preserve completed frames."""
from pathlib import Path
import argparse,json,subprocess,sys,time,os,re,shutil
ROOT=Path(__file__).resolve().parent.parent
R=ROOT/'renders';py=Path(sys.executable)

def write(d):
    f=R/'queue_status.json';s=f.with_suffix('.new')
    s.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf8')
    s.replace(f)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--revision',default='v05')
    p.add_argument('--samples',type=int,default=32)
    p.add_argument('--engine',choices=['cycles','eevee'],default='cycles')
    p.add_argument('--adaptive',default='0.047')
    a=p.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',a.revision):raise ValueError('Invalid revision.')
    R.mkdir(exist_ok=True)
    (ROOT/'review').mkdir(exist_ok=True)
    frame_suffix='frames_'+a.revision
    frame_dir=R/frame_suffix
    blend=ROOT/('BianRiverSong_'+a.revision+'.blend')
    exe=os.environ.get('BLENDER_BIN') or shutil.which('blender')
    lock=R/'queue.lock'
    if not blend.is_file() or not exe:raise RuntimeError('Build this revision first and set BLENDER_BIN or put Blender on PATH.')
    if shutil.disk_usage(R).free<9*(1024**3):raise RuntimeError('At least 9 GiB of free disk required.')
    f=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(f,str(os.getpid()).encode());os.close(f)
    job={'revision':a.revision,'output_directory':str(frame_dir),'queue_pid':os.getpid(),'status':'starting','started_epoch':time.time()}
    def status(v,**kw):
        job.update(status=v,updated_epoch=time.time(),**kw);write(job)
    def call(args,log):
        with log.open('ab') as fp:
            return subprocess.run([str(x) for x in args],cwd=ROOT,stdout=fp,stderr=subprocess.STDOUT).returncode
    try:
        status('rendering')
        args=[exe,'-b',blend,'-t','10','--python-exit-code','1','--python',ROOT/'src/render.py','--','--engine',a.engine,'--samples',str(a.samples),'--adaptive',a.adaptive,'--folder','renders/'+frame_suffix]
        for n in range(2):
            code=call(args,R/('render_'+a.revision+'.log'))
            if code==0:break
            if n==0:time.sleep(8)
        if code!=0:raise RuntimeError('Blender returned exit code '+str(code)+'. See render log.')
        if (ROOT/'PAUSE_RENDER').exists():status('paused');return 0
        meta=json.loads((frame_dir/'progress.json').read_text(encoding='utf8'))
        if meta['status']!='complete' or meta['frames_done']!=1440:raise RuntimeError('Did not render 1440 complete frames.')
        status('encoding')
        import imageio_ffmpeg
        ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        audio=R/'BianRiver_Ambience_48k.wav'
        sound=call([py,ROOT/'src/ambience.py',audio],R/'encode.log')==0
        if not sound:raise RuntimeError('Ambience generation failed. Check renders/encode.log.')
        temp=R/'BianRiverSong_2K_60s.encoding.mp4'
        final=R/'BianRiverSong_2K_60s.mp4'
        args=[ffmpeg,'-hide_banner','-loglevel','warning','-y','-framerate','24','-start_number','1','-i',frame_dir/'%04d.png']
        if sound:args+=['-i',audio,'-c:a','aac','-b:a','192k']
        args+=['-c:v','libx264','-threads','8','-preset','medium','-crf','17','-pix_fmt','yuv420p','-frames:v','1440','-movflags','+faststart','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709',temp]
        if call(args,R/'encode.log')!=0:raise RuntimeError('Encoding failed. Check encode.log.')
        status('verifying')
        out=subprocess.run([ffmpeg,'-hide_banner','-nostats','-v','info','-i',str(temp),'-map','0:v:0','-f','null','-','-progress','pipe:1'],text=True,capture_output=True)
        summary=re.findall(r'^frame=(\d+)',out.stdout,re.M)
        info=re.search(r'Duration:\s*(\d+:\d+:\d+\.\d+)',out.stderr)
        if out.returncode or not summary or int(summary[-1])!=1440 or not re.search(r'\b2048x1080\b',out.stderr) or not info or info.group(1)!='00:01:00.00':
            raise RuntimeError('Post-encode validation failed. Inspect review/encode_verify.txt.')
        (ROOT/'review'/'encode_verify.txt').write_text(out.stderr+'\n'+out.stdout,encoding='utf8')
        temp.replace(final)
        status('complete',file=str(final),bytes=final.stat().st_size,decoded_frames=1440,width=2048,height=1080,fps=24,duration_sec=60,has_ambient_audio=sound)
        return 0
    except Exception as e:
        status('failed',error=str(e))
        print(repr(e),file=sys.stderr)
        return 1
    finally:
        lock.unlink(missing_ok=True)
if __name__=='__main__':sys.exit(main())
