"""Deterministic, deliberately understated stereo Foley bed. No sourced voices/music."""
import sys, pathlib, wave
import numpy as np
from scipy.signal import butter,sosfilt
F=48000;N=F*60
R=np.random.default_rng(20261214)
def band(lo,hi):
    raw=R.normal(0,1,N)
    filtered=sosfilt(butter(3,[lo,hi],btype='bandpass',fs=F,output='sos'),raw)
    return filtered.astype(np.float32)/max(.001,filtered.std())
t=np.linspace(0,60,N,endpoint=False,dtype='float32')
lift=lambda a,b: np.clip((t-a)/(b-a),0,1)
fad=np.minimum(lift(0,1.7),1-lift(58.5,60.))
wind=band(38,520)*(.013+.008*np.sin(t*.62)**2)+band(240,1800)*.0038
w_flow=(.22+.77*(lift(7,14)-lift(33,49)))
water=band(140,1250)*w_flow*(.011+.006*np.sin(t*2.8+.37*np.sin(t*2.1))**2)
left=(wind+water+band(260,2700)*w_flow*.0075)
right=(wind+water+band(220,2450)*w_flow*.0075)
def shift_creak(dst,at,sgn):
    dur=.5;n=int(F*dur);tt=np.arange(n,dtype='float32')/F
    ph=0.19*np.sin(tt*38)+140*tt-110*tt**2
    y=.013*np.sin(2*np.pi*ph)*np.sin(np.pi*tt/dur)**2
    i=int(at*F);dst[i:i+n]+=y*(1. if sgn else .45)
for at,side in [(12.2,True),(17.65,False),(28.1,True),(31.4,False)]:
    shift_creak(left,at,side);shift_creak(right,at,not side)
v=np.stack([left*fad,right*fad],axis=1)
# Flat -12 dBFS headroom for safe listening and easy replacement.
v=np.clip(v*32767,-32767,32767).astype('<i2')
p=pathlib.Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True)
with wave.open(str(p),'wb') as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(F);w.writeframes(v.tobytes())
