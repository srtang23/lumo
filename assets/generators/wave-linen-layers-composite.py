import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
cl=Image.open(sys.argv[1]).convert('RGBA');W,H=cl.size;k=W/1800
y=np.linspace(0,1,H)[:,None,None];x=np.linspace(0,1,W)[None,:,None]
sky=np.array([136,175,214],np.float32)*(1-y**.8)+np.array([196,216,230],np.float32)*y**.8
_=0*np.exp(-(((x-.2)/.45)**2+((y-.3)/.4)**2))
sk=Image.open('assets/fog-sky-background@4x.png').convert('RGB');sw,sh_=sk.size
sc=max(W/sw,H/sh_);sk=sk.resize((round(sw*sc),round(sh_*sc)),Image.LANCZOS).crop((0,0,W,H))
sky=np.asarray(sk,np.float32)
c=np.asarray(cl,np.float32)/255;a=c[...,3:]
# soft glow under the fabric: light passing through the cloth
glow=np.asarray(Image.fromarray((a[...,0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40*k)),np.float32)[...,None]/255
sky=sky+glow*10
out=c[...,:3]*255*a/np.maximum(a,1e-4)*a+sky*(1-a)   # canvas is un-premultiplied in screenshots
out+=np.random.default_rng(2).normal(0,1.8,(H,W,1))
im=Image.fromarray(np.clip(out,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.5*k))
im.save(sys.argv[2])
sh=Image.new('L',(W,H),0);s=lambda v:int(v*k)
ImageDraw.Draw(sh).rectangle((s(1318),s(236),s(1612),s(906)),fill=110);sh=sh.filter(ImageFilter.GaussianBlur(30*k))
im=Image.composite(Image.new('RGB',(W,H),(60,72,88)),im,sh)
ImageDraw.Draw(im).rectangle((s(1307),s(208),s(1603),s(888)),fill=(255,255,255));im.save(sys.argv[3])
