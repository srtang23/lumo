import numpy as np
from PIL import Image, ImageDraw, ImageFilter
A='assets/'; G='./'  # dunes.png: render generators/floor-linen.html?mode=dunes
W,H=1800,1008; S=2  # supersample for the mask
def bez(p0,p1,p2,p3,n=80):
    t=np.linspace(0,1,n)[:,None]; p=[np.array(q,float) for q in (p0,p1,p2,p3)]
    return ((1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t**2*p[2]+t**3*p[3])
segs=[((0,272),(150,272),(230,290),(300,318)),((300,318),(420,370),(520,410),(620,430)),
      ((620,430),(760,465),(900,480),(1070,478)),((1070,478),(1300,475),(1550,440),(1800,380))]
curve=np.vstack([bez(*s) for s in segs])
m=Image.new('L',(W*S,H*S),0); ImageDraw.Draw(m).polygon([tuple(p*S) for p in curve]+[(W*S,H*S),(0,H*S)],fill=255)
mask=np.asarray(m.resize((W,H),Image.LANCZOS),np.float32)/255
# signed distance-ish: distance below the edge per column
ey=np.interp(np.arange(W),curve[:,0],curve[:,1])
yy=np.arange(H)[:,None].astype(np.float32); d=yy-ey[None,:]   # >0 inside linen

sky=np.asarray(Image.open(A+'fog-sky-background@2x.png').convert('RGB').resize((W,int(W*1120/2016))).crop((0,0,W,H)),np.float32)
tex=np.asarray(Image.open(A+'linen-texture.png').resize((700,700),Image.LANCZOS),np.float32)/255
tex=np.tile(tex,(3,3))[:H,:W]; tex=(tex-tex.mean())
cream=np.array([244,240,232],np.float32)
rng=np.random.default_rng(4)

def finish(out,name):
    out=out+rng.normal(0,1.8,(H,W,1))
    im=Image.fromarray(np.clip(out,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.45))
    # placeholder product
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); sh=Image.new('L',(W,H),0)
    ImageDraw.Draw(sh).rectangle((1318,236,1612,906),fill=120); sh=sh.filter(ImageFilter.GaussianBlur(30))
    im=Image.composite(Image.new('RGB',(W,H),(60,70,80)),im,sh)
    ImageDraw.Draw(im).rectangle((1307,208,1603,888),fill=(255,255,255))
    im.save(G+name+'.png'); return im

# V1 woven flat linen, light falling across from upper left
shade=1-.05*(yy/H)-.04*np.linspace(0,1,W)[None,:]
lin=cream*shade[...,None]*(1+tex[...,None]*.13)
hem=np.clip(d/10,0,1)*.0+1-.07*np.exp(-np.clip(d,0,None)/18)*(d>0)   # soft hem shade
lin=lin*hem[...,None]
v1=lin*mask[...,None]+sky*(1-mask[...,None]); finish(v1,'wave_v1')

# V2 draped: 3D crinkled linen render warped to sit under the curve
dn=Image.open(G+'dunes.png').convert('RGBA'); a=np.asarray(dn)[...,3]
rows=np.where(a.min(1)>250)[0]; top=rows[0]+4
dn=np.asarray(dn.crop((0,top,2000,1160)).convert('RGB').resize((W,int(W*(1160-top)/2000)),Image.LANCZOS),np.float32)
dn=dn*(1+tex[:dn.shape[0],:,None]*.12)
xs=np.arange(W); src=np.zeros((H,W,3),np.float32)
for x in range(W):
    rr=np.clip(((yy[:,0]-ey[x])/(H-ey[x])*(dn.shape[0]-1)),0,dn.shape[0]-1).astype(int); src[:,x]=dn[rr,x]
src=src*(1-.10*np.exp(-np.clip(d,0,None)/14)*(d>0))[...,None]
v2=src*mask[...,None]+sky*(1-mask[...,None]); finish(v2,'wave_v2')

# V3 sheer hem: linen thins to translucent toward the curve, sky glows through, soft folds
fold=np.sin(np.arange(W)/W*np.pi*7+.8)*.5+np.sin(np.arange(W)/W*np.pi*17)*.25
op=np.clip((d-4)/110,0,1)**.8*.62+.38             # opacity rises away from the edge
op=np.clip(op+.06*fold[None,:]*np.exp(-np.clip(d,0,None)/140),0,1)
folds=1+.05*fold[None,:]*np.exp(-np.clip(d,0,None)/260)
lin3=cream*(folds*shade)[...,None]*(1+tex[...,None]*.12)
a3=(mask*op)[...,None]
v3=lin3*a3+sky*(1-a3)
v3=v3+ (mask*(1-op))[...,None]*14     # light through the sheer
finish(v3,'wave_v3')
