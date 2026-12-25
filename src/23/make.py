"""Animates card.png: the star draws the zigzag, then logo and text fade in.
usage: make.py out.mp4 | make.py --stills dir t1,t2,..."""
import sys, subprocess, os
import cv2, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__))
W,H,FPS,DUR=1080,1920,30,11.0
src=cv2.cvtColor(cv2.imread(HERE+"/card.png"),cv2.COLOR_BGR2RGB)
S=W/src.shape[1]
O=cv2.resize(src,(W,H),interpolation=cv2.INTER_LANCZOS4)
rng=np.random.default_rng(7)
ss=lambda x:(lambda c:c*c*(3-2*c))(np.clip(x,0,1))
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)

# --- zigzag path, from the tail up to the star (source pixels)
P=np.array([[868,640],[858,600],[838,560],[806,535],[760,518],[708,505],[640,494],[570,485],[515,478],[484,469],[515,455],[570,443],[630,430],[680,419],[702,410],[680,399],[620,390],[565,382],[538,374],[565,362],[610,351],[643,341],[655,332],[640,321],[610,309],[588,298],[592,287],[606,277],[610,258],[610,236]],float)*S
tck,_=splprep(P.T,s=0,k=2)
q=np.array(splev(np.linspace(0,1,4000),tck)).T
L=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; L/=L[-1]
path=lambda p:np.array([np.interp(p,L,q[:,0]),np.interp(p,L,q[:,1])])
STAR=np.array([610,236])*S
sel=L<0.985
y0,y1,x0,x1=int(150*S),int(700*S),int(400*S),W
d,i=cKDTree(q[sel]).query(np.c_[xx[y0:y1,x0:x1].ravel(),yy[y0:y1,x0:x1].ravel()],workers=-1)
dist=np.full((H,W),1e3,np.float32); par=np.zeros((H,W),np.float32)
dist[y0:y1,x0:x1]=d.reshape(y1-y0,x1-x0); par[y0:y1,x0:x1]=L[sel][i].reshape(y1-y0,x1-x0)
Mz=1-ss((dist-40*S)/(22*S))
rs=np.hypot(xx-STAR[0],yy-STAR[1])/S
ray=np.exp(-((yy-STAR[1])/S/9)**2)*(1-ss((np.abs(xx-STAR[0])/S-150)/50))
ray2=np.exp(-((xx-STAR[0])/S/9)**2)*(1-ss((np.abs(yy-STAR[1])/S-95)/25))*(yy<STAR[1]+40*S)
Ms=np.maximum.reduce([1-ss((rs-70)/50),ray,ray2])

# --- text blocks (source pixels), feathered
def rect(a,b,c,e,f=6):
    X,Y=xx/S,yy/S
    return ss((X-a)/f)*ss((c-X)/f)*ss((Y-b)/f)*ss((e-Y)/f)
logo=np.maximum(rect(140,508,308,682,14),rect(322,546,816,682,10))
word=((O.min(2)>120)&(yy>562*S)&(xx<812*S)&(yy<680*S)).astype(np.uint8)
Mz=Mz*(1-cv2.GaussianBlur(cv2.dilate(word,np.ones((9,9))).astype(np.float32),(0,0),2))
lines=rect(70,680,912,912,12)*(1-rect(425,890,520,980,4))
# split the two script lines by letter, since the "С" hangs into the second line
ink=((Of0:=O.astype(int))[...,0]>150)&(lines>.5)&(yy<893*S)
_,lb,stt,cen=cv2.connectedComponentsWithStats(ink.astype(np.uint8))
top=np.zeros((H,W),np.uint8); bot=np.zeros((H,W),np.uint8)
for a in range(1,len(stt)):
    if stt[a,4]>60: (top if cen[a][1]<776*S else bot)[lb==a]=1
near=cv2.distanceTransform(1-top,cv2.DIST_L2,5)<cv2.distanceTransform(1-bot,cv2.DIST_L2,5)
near=cv2.GaussianBlur(near.astype(np.float32),(0,0),1.5)
l1=lines*near; l2=lines*(1-near)
div=rect(165,893,780,972,8); wish=rect(200,962,748,1075,10)
Mt=np.maximum.reduce([logo,lines,div,wish])
def solid(m,n=400):
    _,l_,s_,_=cv2.connectedComponentsWithStats((m&(Mt>.3)).astype(np.uint8)); return np.isin(l_,[a for a in range(1,len(s_)) if s_[a,4]>n])
def grow(m,px):
    return cv2.dilate((m&(Mt>.3)).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(px*S)+1,)*2)).astype(np.float32)
Oi=O.astype(int); orange=(Oi[...,0]-Oi[...,2]>90)&(yy<680*S)&(xx<300*S)
Mt=np.maximum.reduce([grow(orange,40),grow(solid((Oi.max(2)>140)&(yy<685*S)),15),grow((Oi[...,0]>105)&(Oi[...,0]>Oi[...,2]+8)&(yy>=685*S)&(yy<965*S),24),grow((Oi[...,0]>120)&(yy>=965*S),12)])

# --- clean plate: smooth sky across everything removed
M=np.maximum.reduce([Mz,Ms,Mt]); k=6
# painted snowflakes: small spots brighter than the sky around them -> removed, so that all snow falls
half=cv2.resize(O,(W//2,H//2),interpolation=cv2.INTER_AREA)
med=cv2.resize(cv2.medianBlur(half,75),(W,H)).astype(np.float32)
dev=cv2.GaussianBlur(O.astype(np.float32),(0,0),1)-med
free=M<.6
big=((np.abs(dev).max(2)>26)&free).astype(np.uint8)
_,lb2,st2,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(big,cv2.MORPH_CLOSE,np.ones((5,5))))
struct=np.isin(lb2,[a for a in range(1,len(st2)) if st2[a,4]>5200])
struct|=(med[...,0]>med[...,2]*.8)
struct=cv2.dilate(struct.astype(np.uint8),np.ones((7,7)))>0
cand=((dev.mean(2)>5)&free&~struct&(yy<1130*S)).astype(np.uint8)
_,lb3,st3,_=cv2.connectedComponentsWithStats(cand)
ok=np.isin(lb3,[a for a in range(1,len(st3)) if 3<st3[a,4]<5200])
Mf=cv2.dilate(ok.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))).astype(np.float32)
Mf[struct]=0
M=np.maximum(M,Mf)
sm=cv2.medianBlur(O,31); sm=cv2.medianBlur(sm,31)
sw,sh=W//k,H//k
hole=cv2.resize((M>.01).astype(np.uint8)*255,(sw,sh),interpolation=cv2.INTER_AREA)>0
hole=cv2.dilate(hole.astype(np.uint8),np.ones((3,3)))>0
lo=cv2.resize(sm,(sw,sh),interpolation=cv2.INTER_AREA).astype(float)
idx=-np.ones((sh,sw),int); n=hole.sum(); idx[hole]=range(n)
Yh,Xh=np.where(hole); R,C,V=[range(n)],[range(n)],[np.full(n,4.)]; B=np.zeros((n,3))
for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
    Y2,X2=np.clip(Yh+dy,0,sh-1),np.clip(Xh+dx,0,sw-1); j=idx[Y2,X2]; h=j>=0
    R.append(np.where(h)[0]);C.append(j[h]);V.append(np.full(h.sum(),-1.)); B[~h]+=lo[Y2[~h],X2[~h]]
A=coo_matrix((np.concatenate(V),(np.concatenate(R),np.concatenate(C)))).tocsr()
for c in range(3): lo[Yh,Xh,c]=spsolve(A,B[:,c])
fill=cv2.resize(cv2.GaussianBlur(lo.astype(np.float32),(0,0),1.2),(W,H),interpolation=cv2.INTER_CUBIC)
fill+=cv2.GaussianBlur(rng.normal(0,3,(H,W)).astype(np.float32),(0,0),.8)[...,None]
Mc=np.clip(cv2.GaussianBlur(cv2.dilate(M,np.ones((5,5))),(0,0),2)*1.15,0,1)[...,None]
Of=O.astype(np.float32); clean=Of*(1-Mc)+fill*Mc
q4=cv2.GaussianBlur(cv2.resize(clean,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),9)
soft=cv2.GaussianBlur(cv2.dilate((Mt>0).astype(np.uint8),np.ones((25,25))).astype(np.float32)*(yy>690*S),(0,0),9)[...,None]
clean=clean*(1-soft)+(cv2.resize(q4,(W,H),interpolation=cv2.INTER_CUBIC)+cv2.GaussianBlur(rng.normal(0,3,(H,W)).astype(np.float32),(0,0),.8)[...,None])*soft

# original card without the painted flakes: keep only letters, trail and star
keep=np.clip(cv2.GaussianBlur(np.maximum.reduce([Mt,Mz,Ms]),(0,0),3),0,1)[...,None]
Of=Of*keep+clean*(1-keep)

# --- moving star sprite = what the star adds to the sky
r=int(205*S); sx,sy=np.round(STAR).astype(int)
pad=lambda a:cv2.copyMakeBorder(a,r,r,r,r,cv2.BORDER_CONSTANT)
low=1.0*(yy<=np.round(STAR[1]))
sprite=pad(np.clip(Of-clean,0,255)*(Ms*low)[...,None])[sy:sy+2*r+1,sx:sx+2*r+1]
sprite[r+1:]=sprite[:r][::-1]
sprite=np.clip(sprite-1.5,0,255)

# --- twinkling lights
R_,B_=O[...,0].astype(int),O[...,2].astype(int)
warm=((R_>215)&(R_-B_>70)&(M<.01)).astype(np.uint8)
warm[int(1330*S):,int(265*S):int(600*S)]=0
_,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(warm,np.ones((9,9))))
grp=np.zeros((H,W),int)
for a in range(1,len(st)): grp[lab==a]=1+a%3
grp[(warm>0)&(xx<300*S)&(yy>1040*S)]=4
glow=[]
for g in range(1,5):
    m=((grp==g)&(warm>0)).astype(np.float32)[...,None]*Of
    sml=cv2.resize(m,(W//4,H//4),interpolation=cv2.INTER_AREA)
    b=cv2.GaussianBlur(sml,(0,0),5 if g<4 else 14)*(.75 if g<4 else .55)
    glow.append(np.clip(cv2.resize(b,(W,H)),0,255).astype(np.uint8))
C8=np.clip(clean,0,255).astype(np.uint8)

def add(fr,sp,x,y,sc,al):
    n=int(np.ceil(sp.shape[0]*sc))+2; ix,iy=int(np.floor(x-n/2)),int(np.floor(y-n/2))
    a0,b0,a1,b1=max(ix,0),max(iy,0),min(ix+n,W),min(iy+n,H)
    if a0>=a1 or b0>=b1: return
    h=sp.shape[0]/2; T=np.float32([[sc,0,x-ix-h*sc],[0,sc,y-iy-h*sc]])
    p=cv2.warpAffine(sp,T,(n,n),flags=cv2.INTER_LINEAR)*al
    v=fr[b0:b1,a0:a1]; p=np.clip(p[b0-iy:b1-iy,a0-ix:a1-ix],0,255).astype(np.uint8); cv2.add(v,p,v)
g=np.hypot(*(np.mgrid[0:64,0:64]-31.5))/32
flake=(np.clip(1-g,0,1)**1.3)[...,None].astype(np.float32)*np.float32([235,240,255])
gold=(np.clip(1-g,0,1)**2.2)[...,None].astype(np.float32)*np.float32([255,205,120])*1.5
fl=[dict(x=rng.uniform(0,W),y=rng.uniform(0,H),z=z,a=rng.uniform(8,34),p=rng.uniform(0,6.28),w=rng.uniform(.5,1.1)) for z in rng.random(240)**1.7]
T0,T1=.15,4.0
prog=lambda t:.35*np.clip((t-T0)/(T1-T0),0,1)+.65*ss((t-T0)/(T1-T0))
parts=[]
for b in np.linspace(T0,T1,330):
    parts.append((b,path(prog(b))+rng.normal(0,5,2),rng.normal(0,26,2),rng.uniform(.5,1.3),rng.uniform(.08,.26)))
def wipe(m,a,b,t,t0,t1,soft=110):
    p=ss((t-t0)/(t1-t0))*.5+.5*np.clip((t-t0)/(t1-t0),0,1); f=(a-soft)+p*(b-a+soft); return m*(1-ss((xx/S-f)/soft))
def frame(t):
    fr=C8.copy()
    for n,gl in enumerate(glow):
        c=(.5+.5*np.sin(t*(1.7+.5*n)+n*2)) if n<3 else .55+.2*np.sin(t*7.1)+.15*np.sin(t*11.7+1)+.1*np.sin(t*17)
        fr=cv2.addWeighted(fr,1,gl,float(.55*c),0)
    p=prog(t); A=np.zeros((H,W),np.float32)
    if t>T0: A=cv2.GaussianBlur(Mz*ss((p-par)/.018),(0,0),6)*Mz**.5 if p<.999 else Mz.copy()
    k=float(ss((t-T1+.35)/.6)); A=A*(1-Ms)+Ms*k
    if t>4.0: A=np.maximum(A,logo*ss((t-4.0)/1.1))
    if t>4.8: A=np.maximum(A,wipe(l1,335,650,t,4.8,5.8))
    if t>5.5: A=np.maximum(A,wipe(l2,82,902,t,5.5,7.1))
    if t>6.9: A=np.maximum(A,div*(1-ss((np.abs(xx/S-472)-ss((t-6.9)/.9)*340+30)/30)))
    if t>7.4: A=np.maximum(A,wish*ss((t-7.4)/1.1))
    if t>T0:
        a,b=int(140*S),int(1080*S); m=A[a:b,:,None]; v=fr[a:b].astype(np.float32)
        fr[a:b]=np.clip(v+(Of[a:b]-v)*m,0,255).astype(np.uint8)
    for f in ([] if os.environ.get("NOSNOW") else fl):
        z=f['z']; sp=45+150*z; y=(f['y']+sp*t)%(H+60)-30; x=f['x']+f['a']*np.sin(f['w']*t+f['p'])
        cover=.25 if 670*S<y<1070*S and 80*S<x<905*S and t>5 else 1
        add(fr,flake,x,y,(5+26*z)/64,(.75-.35*z)*cover)
    for b,c,v,l,s_ in parts:
        u=(t-b)/l
        if 0<=u<1: add(fr,gold,c[0]+v[0]*u,c[1]+v[1]*u+22*u*u,s_,(1-u)**1.3)
    X=path(p); e=ss(t/.5)
    tw=1+.05*np.sin(t*5)+.03*np.sin(t*8.3)
    add(fr,sprite,X[0],X[1],(.5+.5*ss((p-.75)/.25))*(tw if t>T1 else 1),e*(1-k)+k*(.10+.08*np.sin(t*4)))
    return fr
if sys.argv[1]=="--stills":
    for t in sys.argv[3].split(","): cv2.imwrite(f"{sys.argv[2]}/s_{float(t):05.2f}.png",cv2.cvtColor(frame(float(t)),cv2.COLOR_RGB2BGR))
else:
    ff=subprocess.Popen(f"ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {FPS} -i - -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -movflags +faststart".split()+[sys.argv[1]],stdin=subprocess.PIPE)
    for n in range(int(DUR*FPS)): ff.stdin.write(frame(n/FPS).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
