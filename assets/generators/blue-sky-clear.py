import numpy as np, sys
from PIL import Image, ImageFilter
W,H=int(sys.argv[1]),int(sys.argv[2]); OUT=sys.argv[3]; k=W/1920
rng=np.random.default_rng(7)
def up(a,w,h): return np.asarray(Image.fromarray(a.astype(np.float32),'F').resize((w,h),Image.BICUBIC))
def box(a,r,ax):
    r=max(1,int(r));p=np.pad(a,[(r+1,r)] if a.ndim==1 else ([(r+1,r),(0,0)] if ax==0 else [(0,0),(r+1,r)]),mode='edge')
    c=np.cumsum(p,axis=ax);return (np.take(c,range(2*r+1,c.shape[ax]),axis=ax)-np.take(c,range(0,c.shape[ax]-2*r-1),axis=ax))/(2*r+1)
def blur(a,s):
    r=max(1,s*.9)
    for _ in range(3): a=box(box(a,r,0),r,1)
    return a
def fbm(w,h,base,oct=6,gain=.5,seed=0,sx=1,sy=1):
    r=np.random.default_rng(seed);out=np.zeros((h,w),np.float32);a=1;tot=0
    for o in range(oct):
        gx=max(2,int(base*2**o*sx));gy=max(2,int(base*2**o*sy*h/w))
        out+=a*up(r.random((gy+1,gx+1)),w,h);tot+=a;a*=gain
    return out/tot
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);X=xx/W;Y=yy/H
# base sky: deep cerulean top-right, lighter to the horizon and upper-left haze
top=np.array([30,140,190.]);mid=np.array([40,154,204.]);bot=np.array([118,196,230.])
t=np.clip(Y,0,1)[...,None]
sky=np.where(t<.55,top+(mid-top)*(t/.55),mid+(bot-mid)*np.clip((t-.55)/.45,0,1)**1.4)
sky=sky+np.array([40,20,14.])*np.exp(-((X/.35)**2+((Y-.25)/.45)**2))[...,None]   # hazy upper-left
sky=sky+np.array([-6,-4,-4.])*np.exp(-(((X-1)/.35)**2+(Y/.4)**2))[...,None]        # deeper upper-right
sky=sky+(fbm(W,H,3,4,seed=1)-.5)[...,None]*np.array([6,6,5.])                       # gentle variation
# cirrus: long diagonal wisps, stretched noise rotated
D=int(np.hypot(W,H))+4
n=fbm(D,D,2,7,.6,seed=3,sx=.6,sy=3.2)
n=n*(.55+.9*fbm(D,D,3,5,.5,seed=5))  # break streaks into patches
n=n/n.max()*.95          # streaks along x
n=np.asarray(Image.fromarray(n,'F').rotate(22,resample=Image.BICUBIC))
o=(D-W)//2,(D-H)//2;n=n[o[1]:o[1]+H,o[0]:o[0]+W]
mask=np.exp(-((X/.33)**2))*(.35+.65*np.exp(-((Y-.45)/.4)**2)) + .55*np.exp(-(((X-1)/.12)**2+((Y-.45)/.3)**2)) + .5*np.exp(-(((X-.78)/.2)**2+((Y-.74)/.08)**2))
ci=np.clip((n-.47)/.28,0,1)**1.5*np.clip(mask*1.3,0,1)
ci=blur(ci,1.2*k)
# cumulus: puffy low band, fading toward the horizon haze
cn=fbm(W,H,9,7,.55,seed=9)
clump=np.clip((fbm(W,H,5,3,.5,seed=12)-.45)/.15,0,1)
band=np.exp(-((Y-1.0)/.15)**2)*(.35+.65*clump)
cu=np.clip((cn*.9+band*.6-.80)/.14,0,1)*(Y>.6)
cu=blur(cu,2*k)
# light from above: tops bright, undersides grey-lilac
shade=np.clip(np.gradient(blur(cu,10*k),axis=0)*60*k,-1,1)
lit=np.clip(shade,0,1)[...,None];dk=np.clip(-shade,0,1)[...,None]
cuc=np.array([240,243,248.])+lit*8-dk*np.array([55,50,36.])
cuc=cuc*(1-.05*Y[...,None])
out=sky*(1-ci[...,None]*.85)+np.array([238,244,250.])*ci[...,None]*.85
out=out*(1-cu[...,None]*.92)+cuc*cu[...,None]*.92
out+=rng.normal(0,1.2,(H,W,1))
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(OUT)
