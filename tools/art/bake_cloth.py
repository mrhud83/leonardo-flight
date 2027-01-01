"""Cloth and its stains: python3 -I tools/art/bake_cloth.py -> tex/city/cloth/{weave,stain}.webp, 2048 x 2048, data (not sRGB), tileable
weave  one tile = 0.50 m. R linen or wool cloth, G coarse hemp: brightness of the threads, mean 128 (multiply by 2). B height of the threads. Poly Haven rough_linen, hessian_380 (CC0)
stain  one tile = 2.60 m. R tide marks: dark rims where water dried. G mildew, soot and grease in clusters. B runs from above to below (V of the cloth up). From the photographed plaster and lichen of tex/city/cine (Poly Haven, CC0) and ambientCG Leaking (CC0)"""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, zoom
Image.MAX_IMAGE_PIXELS=None
R='/home/user/leonardo-flight/'; C='/home/user/data/craft/src/'; K='/home/user/data/surface/bake/leak/x/'; n=2048
def W(a,s):      # wide blurs on a small copy
    if s<24: return gf(a,s,mode='wrap')
    q=gf(a.reshape(n//8,8,n//8,8).mean((1,3)),s/8,mode='wrap'); return np.asarray(Image.fromarray(np.pad(q,2,mode='wrap').astype(np.float32)).resize((n+32,n+32),Image.BICUBIC))[16:-16,16:-16]
def gray(p,size=n): im=Image.open(p).convert('RGB').resize((size,size),Image.LANCZOS); a=np.asarray(im,np.float32)/255; return a@np.array([.25,.6,.15],np.float32)
def weave(p): a=gray(p)**2.2; a=a/W(a,60); return np.clip(.5+(a/a.mean()-1)*.62,0,1)
def rank(a): o=np.argsort(np.argsort(a.ravel()[::16])); s=np.sort(a.ravel()[::16]); return np.interp(a,s,np.linspace(0,1,len(s)))
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
h=gray(C+'rough_linen_Displacement.jpg'); h=rank(h-W(h,40)); w=np.stack([weave(C+'rough_linen_Diffuse.jpg'),weave(C+'hessian_380_Diffuse.jpg'),h],-1)
Image.fromarray((w*255+.5).astype(np.uint8)).save(R+'tex/city/cloth/weave.webp',quality=90,method=6)
T=lambda k: gray(R+'tex/city/cine/'+k+'.webp')
a=T('plaster_a'); b=T('plaster_b'); c=T('plaster_c'); s=T('plaster_streak'); l=T('lichen'); roll=lambda a,x,y,r=0: np.roll(np.rot90(a,r),(y,x),(0,1))
def field(q,lo,hi): return rank(W(q,lo)-W(q,hi))
# water: a wet place dries from its rim; the rim keeps the dirt. Three ages of stain, none the same size
tide=np.zeros((n,n),np.float32)
for q,lo,hi,lv,wd,k in ((a,22,210,.72,.030,1.),(roll(b,300,900,1),16,150,.80,.026,.8),(roll(c,700,200,2),30,260,.66,.036,.7),(roll(a,1100,500,3),12,90,.87,.03,.6)):
    f=field(q,lo,hi)+(field(roll(s,77,31),3,14)-.5)*.045; rim=np.exp(-np.clip(f-lv,0,1)/wd)*sm(lv-.006,lv+.004,f); tide=np.maximum(tide,k*(rim*sm(.25,.7,field(roll(b,91,402),40,300))+.17*sm(lv,lv+.05,f)))
fine=field(l,1.0,9); mid=field(roll(l,500,120,1),7,60); big=field(roll(c,10,1300,1),60,420); mild=sm(.80,.97,fine*.55+mid*.45)*sm(.55,.85,big)+.55*sm(.80,1,field(roll(a,40,77,2),40,200))*sm(.45,.8,field(roll(b,400,80),18,90))
lk=lambda k: np.asarray(Image.open(f'{K}{k}/{k}_2K-JPG_Opacity.jpg').convert('L').resize((n,n),Image.LANCZOS),np.float32)/255
e=np.arange(n)/n; cut=(sm(0,.16,e)*sm(1,.84,e))[:,None].astype(np.float32); r1=lk('Leaking001')*cut; r8=lk('Leaking008')[::-1]*cut; r7=lk('Leaking007')[::-1]*cut      # seamless left to right, not top to bottom: every sheet ends soft
runs=np.clip(.55*np.roll(r8,300,0)+.45*np.roll(r7,(1300,300),(0,1))+.40*np.roll(r1,(800,700),(0,1))+.35*np.roll(r8[:,::-1],(1500,900),(0,1)),0,1)
o=np.stack([np.clip(tide,0,1),np.clip(mild,0,1),runs],-1); print('means',o.mean((0,1)),'95%',np.percentile(o,95,(0,1)))
Image.fromarray((o*255+.5).astype(np.uint8)).save(R+'tex/city/cloth/stain.webp',quality=88,method=6)
