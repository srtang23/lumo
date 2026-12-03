import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
A='assets/'; OUT=sys.argv[1] if len(sys.argv)>1 else 'gauze.png'
W,H=1800,1008; rng=np.random.default_rng(11)
def bez(p0,p1,p2,p3,n=120):
    t=np.linspace(0,1,n)[:,None]; p=[np.array(q,float) for q in (p0,p1,p2,p3)]
    return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t**2*p[2]+t**3*p[3]
segs=[((0,272),(150,272),(230,290),(300,318)),((300,318),(420,370),(520,410),(620,430)),
      ((620,430),(760,465),(900,480),(1070,478)),((1070,478),(1300,475),(1550,440),(1800,380))]
c=np.vstack([bez(*s) for s in segs]); X=np.arange(W)
ey=np.interp(X,c[:,0],c[:,1])
ey=ey+4*np.sin(X/97+1)+1.2*np.sin(X/37)    # soft, slightly irregular hem
yy=np.arange(H)[:,None].astype(np.float32); xx=X[None,:].astype(np.float32)
d=ey[None,:]-yy                                            # >0 inside fabric (above hem)

def streaks(sx,sy,amp,shear,seed):
    r=np.random.default_rng(seed); n=r.normal(0,1,(H//sy+3,W//sx+3)).astype(np.float32)
    im=Image.fromarray(n,'F').resize((W+3*sx,H+3*sy),Image.BICUBIC); a=np.asarray(im)[:H,:W+2*sx]
    out=np.empty((H,W),np.float32)
    for y in range(H):
        s=int(sx+shear*(y-H/2)); out[y]=a[y,s:s+W] if 0<=s<=2*sx else a[y,sx:sx+W]
    return out*amp
# height field: crinkles run mostly vertical, tilted like a hanging sheet
h =streaks(4,22,1.0,.12,1)+streaks(9,48,1.2,.18,2)+streaks(3,12,.5,.06,3)+streaks(14,14,.6,0,4)
gx=np.gradient(h,axis=1); gy=np.gradient(h,axis=0)
crinkle=1+ .011*gx/(gx.std()+1e-6) - .004*gy/(gy.std()+1e-6)
# crinkle patchy: stronger in some areas, almost smooth in others
patch=np.asarray(Image.fromarray(rng.random((6,10)).astype(np.float32),'F').resize((W,H),Image.BICUBIC))
crinkle=1+(crinkle-1)*np.clip(patch*1.6,.2,1.4)
# soft drape folds, stronger near the hem where the cloth lifts
near=np.exp(-np.clip(d,0,None)/260)
fold=(np.sin((xx+.55*yy)/230+.7)*.55+np.sin((xx+.3*yy)/120+2)*.3+np.sin((xx-.2*yy)/410+1.3)*.4)
fold=np.tanh(fold*1.4)
folds=1+ .075*fold*(.55+.45*near)
# fine weave
tex=np.asarray(Image.open(A+'linen-texture.png').resize((520,520),Image.LANCZOS),np.float32)/255
tex=np.tile(tex,(2,4))[:H,:W]; tex-=tex.mean()
lum=crinkle*folds*(1+tex*.05)
lum*=1-.035*(xx/W)+.02*(1-yy/H)                            # sun from upper left
white=np.array([251,250,247],np.float32); shadow=np.array([214,211,204],np.float32)
t=np.clip((1.03-lum)/.17,0,1)[...,None]
fab=white*(1-t)+shadow*t
fab=fab*np.clip(lum,.9,1.05)[...,None]/np.clip(lum,.9,1.05).mean()

# sky: clean pale blue like the reference, slightly deeper at top
ty=(yy/H)[...,None]
sky=np.array([138,176,214],np.float32)*(1-ty**.8)+np.array([196,216,230],np.float32)*ty**.8
sky=sky+ 6*np.exp(-(((xx-300)/700)**2+((yy-200)/500)**2))[...,None]
sky=np.broadcast_to(sky,(H,W,3)).copy()

# translucency: sky glows through thin parts; denser at the hem fold
alpha=.90+.05*np.clip(-(lum-1)*4,0,1)
hs=np.clip((16-d)/3,0,1)*np.clip(d/1.5,0,1)   # smooth hem band
alpha=alpha*(1-hs)+.97*hs; hem=hs>.5
edge=np.clip(d/1.2,0,1)                                    # anti-aliased hem edge
a=(alpha*edge)[...,None]
fabc=fab.copy()
stitch=np.exp(-((d-13)**2)/1.0)[...,None]                  # faint stitch line
hemband=hs[...,None]
fabc=fabc*(1-.035*hemband)
fabc=fabc*(1-.05*np.exp(-((d-15)**2)/6)[...,None])   # shadow line at the top of the hem fold
roll=np.exp(-np.clip(d,0,None)/2.5)[...,None]*(d>0)[...,None]  # rolled edge catches light
fabc=fabc*(1+.025*roll)
out=fabc*a+sky*(1-a)
# very soft glow under the hem (light passing through the cloth)
glow=np.exp(-np.clip(-d,0,None)/30)*(d<=0)
out=out+(glow*7)[...,None]
out+=rng.normal(0,1.6,(H,W,1))
im=Image.fromarray(np.clip(out,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.35))
im.save(OUT.replace('.png','_bg.png'))
sh=Image.new('L',(W,H),0); ImageDraw.Draw(sh).rectangle((1318,236,1612,906),fill=110); sh=sh.filter(ImageFilter.GaussianBlur(30))
im=Image.composite(Image.new('RGB',(W,H),(60,72,88)),im,sh)
ImageDraw.Draw(im).rectangle((1307,208,1603,888),fill=(255,255,255)); im.save(OUT)
