"""tex/city/street/grime.webp: the close look of street dirt, data without sRGB, 2.4 m tile, from CC0 photographs.
R = dried mud, height (Poly Haven farm_soil: height map, its broad hills taken out)   G = straw that covers (data/plants/litter.webp, stalks cut from photographed thatch)   B = light and dark of the earth, mean .5 (the same photograph)
python3 -I tools/art/bake_grime.py [folder of the photographs]"""
import sys, os; import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as G
Image.MAX_IMAGE_PIXELS=None; here=os.path.dirname(os.path.abspath(__file__)); root=os.path.join(here,'..','..'); src=sys.argv[1] if len(sys.argv)>1 else '/home/user/data/surface/src'; N=2048
def load(n):
    a=Image.open(os.path.join(src,n)); return np.asarray(a.convert('I') if a.mode.startswith('I') else a.convert('L'),np.float32)
def size(a): return np.asarray(Image.fromarray(a).resize((N,N),Image.LANCZOS),np.float32)
def even(a,lo=.5,hi=99.5): p,q=np.percentile(a,[lo,hi]); return np.clip((a-p)/(q-p),0,1)
h=size(load('farm_soil_disp_2k.jpg')); h=even(h-G(h,150,mode='wrap')*.85); d=size(load('farm_soil_diff_2k.jpg')); d=d/255; d=np.where(d<.04045,d/12.92,((d+.055)/1.055)**2.4); d=d/G(d,120,mode='wrap'); d=np.clip(d*.5,0,1)
L=np.asarray(Image.open(os.path.join(root,'data/plants/litter.webp')).convert('RGBA'),np.float32)/255; s=np.roll(L[:,:,0],(511,907),(0,1)); print('straw share',(s>.5).mean(),'tone',d.mean(),d.std())
Image.fromarray((np.stack([h,s,d],2)*255+.5).astype(np.uint8)).save(os.path.join(root,'tex/city/street/grime.webp'),quality=88,method=6)
