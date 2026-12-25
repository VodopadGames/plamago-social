"""Original score for reel 23: soft pad + music box, and chimes that follow the star. usage: music.py out.wav"""
import sys, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile
from scipy.interpolate import splprep, splev
SR,D=48000,11.0; N=int(SR*D); rng=np.random.default_rng(5)
ss=lambda x:(lambda c:c*c*(3-2*c))(np.clip(x,0,1))
hz=lambda m:440*2**((m-69)/12)
dry=np.zeros((N+SR*6,2)); 
def put(w,t,g,pan=0.):
    i=int(t*SR); a=(pan+1)*np.pi/4; w=w[:len(dry)-i]
    dry[i:i+len(w),0]+=w*g*np.cos(a); dry[i:i+len(w),1]+=w*g*np.sin(a)
def tone(f,parts,L):
    t=np.arange(int(L*SR))/SR; w=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/d) for r,a,d in parts if f*r<18000)
    return w*np.minimum(t/.004,1)*np.minimum((L-t)/.05,1)
box=lambda m:tone(hz(m),[(1,1,1.1),(2,.28,.6),(4,.16,.28),(6.7,.04,.09)],3.5)
chime=lambda m:tone(hz(m),[(1,1,.75),(2.76,.32,.3),(5.4,.12,.12)],2.4)
def pad(ms,t0,t1):
    a,r=.9,1.3; L=t1-t0+r; t=np.arange(int(L*SR))/SR; env=ss(t/a)*ss((L-t)/r)
    for k,m in enumerate(ms):
        for det,pan in((-.05,-.6),(.05,.6)):
            f=hz(m+det); w=sum(np.sin(2*np.pi*f*h*t+rng.uniform(0,6))/h**2.1 for h in range(1,6))
            put(w*env*(1+.08*np.sin(2*np.pi*.35*t+k)),t0,.05,pan)
# harmony (D major)
for ms,a,b in [((38,50,57,64,66),0,2.1),((43,50,57,59,66),2.0,4.1),((38,50,57,62,66),4.0,5.6),((35,47,54,62,66),5.5,7.1),((43,50,55,59,66),7.0,8.1),((45,52,57,61,64),8.0,9.1),((38,50,57,62,66),9.0,9.8)]: pad(ms,a,b)
# music box: melody and quiet accompaniment
for t,m,g in [(4.0,81,.30),(4.75,83,.22),(5.0,81,.26),(5.5,78,.28),(6.0,81,.22),(6.5,86,.27),(7.0,83,.29),(7.5,79,.22),(8.0,81,.27),(8.5,76,.22),(9.0,78,.24),(9.02,74,.26),(9.3,81,.15),(9.6,86,.13)]: put(box(m),t,g*.8,.1)
for t,m in [(4.25,62),(4.5,66),(5.25,69),(5.75,59),(6.25,66),(6.75,62),(7.25,55),(7.75,62),(8.25,57),(8.75,64),(9.15,62)]: put(box(m),t,.12,-.25)
# chimes along the star's path (same path and timing as make.py)
P=np.array([[868,640],[858,600],[838,560],[806,535],[760,518],[708,505],[640,494],[570,485],[515,478],[484,469],[515,455],[570,443],[630,430],[680,419],[702,410],[680,399],[620,390],[565,382],[538,374],[565,362],[610,351],[643,341],[655,332],[640,321],[610,309],[588,298],[592,287],[606,277],[610,258],[610,236]],float)
q=np.array(splev(np.linspace(0,1,4000),splprep(P.T,s=0,k=2)[0])).T
L=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; L/=L[-1]
T0,T1=.15,4.0; prog=lambda t:.35*np.clip((t-T0)/(T1-T0),0,1)+.65*ss((t-T0)/(T1-T0))
sc=[o*12+n for o in range(6,9) for n in(2,4,6,9,11)]; sc=[m for m in sc if 78<=m<=105]
t=T0+.05; k=0
while t<T1-.1:
    p=prog(t); x=np.interp(p,L,q[:,0]); y=np.interp(p,L,q[:,1]); h=(640-y)/(640-236)
    i=int(np.clip(round(h*(len(sc)-3))+[0,2,1,2][k%4]-1,0,len(sc)-1))
    put(chime(sc[i]),t,(.14+.05*(k%4==0))*(.7+.3*h),(x-470)/470*.8); t+=.125+rng.uniform(-.012,.012); k+=1
for j,m in enumerate((86,90,93,98)): put(chime(m),T1-.05+j*.045,.16,-.3+.2*j)   # the star lands
# hall reverb
n=int(2.8*SR); e=np.exp(-np.arange(n)/SR/.75)[:,None]; ir=rng.normal(0,1,(n,2))*e
ir=sosfilt(butter(2,[250,6500],'band',fs=SR,output='sos'),ir,axis=0); ir[:int(.018*SR)]=0; ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(dry[:,c],ir[:,c]) for c in(0,1)],1)[:N]
mix=dry[:N]+.42*wet; mix=sosfilt(butter(2,45,'high',fs=SR,output='sos'),mix,axis=0)
tt=np.arange(N)/SR; mix*=(ss(tt/.08)*ss((D-tt)/1.3))[:,None]
mix*=.62/np.abs(mix).max(); wavfile.write(sys.argv[1],SR,(mix*32767).astype(np.int16))
