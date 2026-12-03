import numpy as np, sys
from PIL import Image, ImageFilter
W,H=1600,2000
rng=np.random.default_rng(4)
y,x=np.mgrid[0:H,0:W].astype(np.float32)
X=x/W; Y=y/H

def stretched_noise(gw,gh,seed):
    r=np.random.default_rng(seed)
    a=r.random((gh,gw)).astype(np.float32)
    im=Image.fromarray((a*255).astype(np.uint8)).resize((W,H),Image.BICUBIC)
    return np.asarray(im,np.float32)/255-.5

# 1) hanging folds: vertical pleats that drift gently with height
h=np.zeros((H,W),np.float32)
for f,a in [(3.2,.9),(5.5,.55),(8.7,.35),(13,.18),(21,.08)]:
    ph=rng.uniform(0,6.28); g=rng.uniform(.4,1.1); ps=rng.uniform(0,6.28)
    h+=a*np.sin(2*np.pi*f*X+ph+0.9*np.sin(2*np.pi*g*Y+ps)+0.25*f*0.1*Y)
h*=46*(0.75+0.5*(stretched_noise(6,3,9)+.5))  # px-scale relief, uneven fold depth

# 2) crinkles: elongated vertical wrinkles at several scales + fine slub
cr=(stretched_noise(140,45,1)*1.0+stretched_noise(300,110,2)*0.55+stretched_noise(650,260,3)*0.25)
h+=cr*4
fine=stretched_noise(1600,900,5)*0.35
h+=fine

# normals & lighting
gy,gx=np.gradient(h)
n=np.stack([-gx,-gy,np.ones_like(h)*1.3]); n/=np.linalg.norm(n,axis=0)
L=np.array([-.55,-.35,.76]); L/=np.linalg.norm(L)
lam=np.clip((n*L[:,None,None]).sum(0),0,1)
shade=.58+.42*lam
shade*=0.94+0.08*(1-X)          # broad light falloff to the right
shade*=0.97+0.05*(1-Y)

# 3) dappled sunlight: leaf-shaped spots in a diagonal band, bent by the folds
spots=Image.new('L',(W,H),0)
from PIL import ImageDraw
d=ImageDraw.Draw(spots)
for i in range(240):
    t=rng.random(); cx=W*(0.25+0.75*t)+rng.normal(0,170); cy=H*(0.12+0.8*t)+rng.normal(0,260)
    if rng.random()<.25: cx=rng.uniform(0,W); cy=rng.uniform(0,H)
    rw=rng.uniform(16,52); rh=rw*rng.uniform(.45,.8); ang=rng.uniform(0,180)
    leaf=Image.new('L',(int(rw*2+4),int(rw*2+4)),0); ImageDraw.Draw(leaf).ellipse((2,rw-rh+2,2*rw+2,rw+rh+2),fill=int(rng.uniform(150,255)))
    leaf=leaf.rotate(ang,expand=True); spots.paste(leaf,(int(cx-leaf.width/2),int(cy-leaf.height/2)),leaf)
spots=np.asarray(spots.filter(ImageFilter.GaussianBlur(9)),np.float32)/255
# displace spots horizontally by the fold relief so they wrap the cloth
shift=(gx*6).astype(np.int32)
xs=np.clip(np.arange(W)[None,:]+shift,0,W-1)
spots=spots[np.arange(H)[:,None],xs]
spots=np.clip(spots*1.3,0,1)**1.5
sunlit=spots*np.clip(lam*1.25-.15,0,1)

# colour: cool white cloth, sky-blue in the shadows, warm white in the sun spots
base=np.array([234,237,238],np.float32); shadowc=np.array([178,189,196],np.float32); sun=np.array([255,252,244],np.float32)
t=np.clip((shade-.5)/.5,0,1)[...,None]**.8
col=shadowc+(base-shadowc)*t
col=col+(sun-col)*(sunlit[...,None]*.62)
col+=rng.normal(0,2.2,(H,W,1))
img=Image.fromarray(np.clip(col,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))
img.save(sys.argv[1])
