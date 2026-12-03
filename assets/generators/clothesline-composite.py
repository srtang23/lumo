import sys,numpy as np
from PIL import Image,ImageFilter
cl=Image.open(sys.argv[1]).convert('RGBA');W,H=cl.size
y=np.linspace(0,1,H)[:,None,None]
top=np.array([124,163,206],np.float32);bot=np.array([196,216,232],np.float32)
sky=top+(bot-top)*y**.9; sky=np.broadcast_to(sky,(H,W,3)).copy()
x=np.linspace(0,1,W)[None,:,None]; sky+= 10*np.exp(-((x-.15)**2/.08+(y-.05)**2/.06))  # sun haze upper left
c=np.asarray(cl,np.float32);a=c[...,3:]/255
out=c[...,:3]*a+sky*(1-a)
out+=np.random.default_rng(2).normal(0,2.2,(H,W,1))
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).save(sys.argv[2])
