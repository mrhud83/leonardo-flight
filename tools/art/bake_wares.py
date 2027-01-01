"""Fruit, onions, eggs, loaves, cabbages and greens for the market stalls: shapes and skins from CC0 scans.  Writes tex/city/wares/{skin.webp, skin_n.webp, shapes.json}; tools/art/refit.mjs puts them in place of the smooth lumps of the parts.
Poly Haven (CC0): lemon, yellow_onion, hamburger_buns, sweet_potato (its skin for sausages and hams), weed_plant_02 (dock leaves); ambientCG (CC0): LeafSet017 (pale veined leaves, for cabbages)
python3 -I tools/art/bake_wares.py [food folder] [surface folder]"""
import sys, os, json, math; import numpy as np; from PIL import Image
here=os.path.dirname(os.path.abspath(__file__)); out=os.path.join(here,'../../tex/city/wares'); food,surf=(sys.argv[1:3]+['/home/user/data/surface/food','/home/user/data/surface'][len(sys.argv[1:3]):]); C=1024; K=3
img=lambda p:Image.open(p).convert('RGB').resize((C,C),Image.LANCZOS); arr=lambda p:np.asarray(img(p),np.float32)/255
lin=lambda a:np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4); srgb=lambda a:np.where(a<.0031308,a*12.92,1.055*np.maximum(a,1e-6)**(1/2.4)-.055); Y=lambda a:(a@np.array([.2126,.7152,.0722],np.float32))[...,None]
t=lambda n,k:f'{food}/{n}/textures/{n}_{k}_1k.jpg'; flat=np.ones((C,C,3),np.float32)*[.5,.5,1]
on=lin(arr(t('yellow_onion','diff'))); onN=arr(t('yellow_onion','nor_gl')); m=Y(on).mean(); pale=np.clip((Y(on)/m)**.55*np.array([.52,.475,.385])*(1+(on/Y(on)/(on/Y(on)).mean((0,1))-1)*.35),0,.68); red=np.clip((Y(on)/m)**.9*np.array([.20,.055,.060]),0,.5)
rng=np.random.default_rng(5); from scipy.ndimage import gaussian_filter as G
blur=lambda s:(lambda q:(q-q.mean())/q.std())(G(rng.normal(size=(C,C)).astype(np.float32),s,mode='wrap')); spk=np.clip(blur(2.2)-2.1,0,1)[...,None]; egg=np.array([.56,.44,.325])*(1+.05*blur(90)[...,None]+.030*blur(7)[...,None]+.02*blur(1.)[...,None])*(1-.45*spk); dirt=np.clip(blur(40)*.6+blur(9)*.4-1.1,0,1)[...,None]; egg=egg*(1-dirt*np.array([.45,.55,.65]))
eggN=np.stack([.5+.05*blur(1.5),.5+.05*blur(1.6),np.ones((C,C))],2)
iv=Image.open(f'{surf}/acg/LeafSet017/LeafSet017_1K-JPG_Color.jpg').convert('RGB'); ivN=Image.open(f'{surf}/acg/LeafSet017/LeafSet017_1K-JPG_NormalGL.jpg').convert('RGB'); ivO=np.asarray(Image.open(f'{surf}/acg/LeafSet017/LeafSet017_1K-JPG_Opacity.jpg').convert('L'))
c6=lin(np.asarray(iv,np.float32)/255); g=Y(c6); c6=g*np.array([.86,1.10,.62])*.55+c6*.45; c6=c6*1.25      # blue-green of kale, veins stay pale
dk=Image.open(f'{surf}/ph/weed_plant_02/textures/weed_plant_02_diff_1k.jpg').convert('RGB'); dkN=Image.open(f'{surf}/ph/weed_plant_02/textures/weed_plant_02_nor_gl_1k.jpg').convert('RGB'); c7=lin(np.asarray(dk,np.float32)/255); dkO=(np.asarray(dk).max(2)>28)*255
sp=lin(arr(t('sweet_potato','diff'))); sp=Y(sp)**1.0*np.array([1.5,.80,.62])*.5+sp*.5
A=[(lin(arr(t('lemon','diff'))),arr(t('lemon','nor_gl'))),(on,onN),(pale,onN),(red,onN),(lin(arr(t('hamburger_buns','diff')))*np.array([.80,.72,.60]),arr(t('hamburger_buns','nor_gl'))),(egg,eggN),(c6,np.asarray(ivN,np.float32)/255),(c7,np.asarray(dkN,np.float32)/255),(sp,arr(t('sweet_potato','nor_gl')))]
S=np.zeros((C*K,C*K,3),np.float32); N=np.zeros_like(S); mean=[]
for i,(c,n) in enumerate(A): y,x=i//K*C,i%K*C; S[y:y+C,x:x+C]=srgb(np.clip(c,0,1)); N[y:y+C,x:x+C]=n; mean.append([round(float(v),3) for v in c[Y(c)[...,0]>.01].mean(0)])
for a,f in((S,'skin.webp'),(N,'skin_n.webp')): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(os.path.join(out,f),quality=90,method=5)
# ---- leaves: base, tip (pixels of 1024), which cell; half widths left and right of the midrib in 13 steps
def leaf(cell,O,base,tip,lim=260):
    b,e=np.array(base,float),np.array(tip,float); d=(e-b); L=np.hypot(*d); d/=L; s=np.array([-d[1],d[0]]); R=[]
    for q in np.linspace(.05,.95,13):
        p=b+d*L*q; w=[]
        for sg in(1,-1):
            k=0
            while k<lim:
                x,y=p+s*sg*(k+4);
                if not(0<=x<1024 and 0<=y<1024) or O[int(y),int(x)]<128: break
                k+=2
            w.append(max(k-5,4))
        R.append([round(w[0]/1024,4),round(w[1]/1024,4)])
    return dict(cell=cell,base=[base[0]/1024,base[1]/1024],along=[float(d[0]*L/1024),float(d[1]*L/1024)],side=[float(s[0]),float(s[1])],half=R)
k=1024/700; px=lambda x,y:(round(x*k),round(y*k)); LEAF=dict(cabbage=[leaf(6,ivO,px(158,216),px(167,22)),leaf(6,ivO,px(160,440),px(153,268)),leaf(6,ivO,px(170,664),px(162,495)),leaf(6,ivO,px(533,664),px(545,495))],green=[leaf(7,dkO,px(455,435),px(110,494),150),leaf(7,dkO,px(620,610),px(250,664),150),leaf(7,dkO,px(465,98),px(200,112),150),leaf(7,dkO,px(440,255),px(192,268),90)])
# ---- solids: scans with fewer corners
import bpy
def scan(name,tris,cell):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{food}/{name}/{name}.gltf'); R=[]
    for o in [o for o in bpy.data.objects if o.type=='MESH']:
        bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True); md=o.modifiers.new('d','DECIMATE'); md.ratio=min(1,tris/len(o.data.polygons)); md.use_collapse_triangulate=True; me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
        V=np.array([v.co for v in me.vertices]); V=V[:,[0,2,1]]*[1,1,-1]; nl=np.array([c.vector for c in me.corner_normals])[:,[0,2,1]]*[1,1,-1]; uv=np.array([u.uv for u in me.uv_layers[0].data]); uv[:,1]=1-uv[:,1]; T=np.array([t.loops for t in me.loop_triangles]); lv=np.array([l.vertex_index for l in me.loops]); R.append(pack(V,nl,uv,lv,T,cell)); o.select_set(False)
    return R
def pack(V,nl,uv,lv,T,cell):
    lo,hi=V.min(0),V.max(0); V=(V-(lo+hi)/2)/((hi-lo).mean()/2); at,idx,P,N_,U={},[],[],[],[]
    for l in T.reshape(-1):
        key=(lv[l],*np.round(uv[l],4))
        if key not in at: at[key]=len(P); P.append(V[lv[l]]); N_.append(nl[l]); U.append([(cell%K+np.clip(uv[l][0],.002,.998))/K,(cell//K+np.clip(uv[l][1],.002,.998))/K])
        idx.append(at[key])
    r=lambda a,d:[round(float(v),d) for v in np.array(a).reshape(-1)]; return dict(P=r(P,4),N=r(N_,3),U=r(U,5),I=[int(v) for v in idx],half=r((hi-lo)/(hi-lo).mean(),3))
def lathe(prof,n,cell,box):      # turned about y; box: part of the cell it is wrapped in
    m=len(prof); P,N_,U,I=[],[],[],[]; pr=np.array(prof); d=np.gradient(pr,axis=0)
    for i in range(m):
        for j in range(n+1): a=2*math.pi*j/n; r,y=pr[i]; P.append([r*math.sin(a),y,r*math.cos(a)]); q=np.array([d[i][1]*math.sin(a),-d[i][0],d[i][1]*math.cos(a)]); N_.append(q/np.linalg.norm(q)); U.append([(cell%K+box[0]+(box[2]-box[0])*j/n)/K,(cell//K+box[1]+(box[3]-box[1])*i/(m-1))/K])
    for i in range(m-1):
        for j in range(n): a=i*(n+1)+j; b=a+n+1; I+=[a,a+1,b+1,a,b+1,b]
    r=lambda a,d:[round(float(v),d) for v in np.array(a).reshape(-1)]; return dict(P=r(P,4),N=r(N_,3),U=r(U,5),I=I,half=[1,1,1])
th=np.linspace(0,math.pi,13); eggp=[(.90*math.sin(a)*(1+.13*math.cos(a)),-1.18*math.cos(a)) for a in th]; eggp=[(max(r,.001),y) for r,y in eggp]; orb=[(max(math.sin(a),.001)*(1-.03*math.cos(4*a)),-.95*math.cos(a)) for a in np.linspace(0,math.pi,15)]
SH=dict(lemon=scan('lemon',520,0),onion=scan('yellow_onion',760,1),loaf=scan('hamburger_buns',700,4),egg=[lathe(eggp,18,5,(.02,.02,.98,.98))],orange=[lathe(orb,20,0,(.05,.30,.62,.62))])
json.dump(dict(note='made by tools/art/bake_wares.py; solids: middle 0, mean half size 1, uv in the whole sheet (3 x 3 cells: lemon, onion, white onion, red onion, bread, egg, cabbage leaf, dock leaf, cured skin); leaves: base, way to the tip, half widths in 13 steps, in parts of a cell',cells=K,mean=mean,solids=SH,leaves=LEAF),open(os.path.join(out,'shapes.json'),'w'),separators=(',',':'))
print({k:[len(s['I'])//3 for s in v] for k,v in SH.items()},mean); print([l['half'][::4] for l in LEAF['cabbage']+LEAF['green']])
