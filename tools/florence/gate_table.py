"""The gates of the third circuit: place, direction, shape. Only numbers, no geometry (gates.py builds, registry.py and walls.js place).
[M] outline on the map, [S] docs/LANDMARK_REVIEW.md section 24 with its sources, [E] estimate. at = x east, z south; rot: the country side looks along (sin rot, cos rot) in x, z"""
import json,re,os
JS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../src/world/florence/walls.js')).read()
RING=json.loads(re.search(r'export const RING = (\[\[.*?\]\]);',JS).group(1))
SOUTH=lambda z:z>850      # the south bank has thinner walls with arches inside [V]
# 35 m gates: brackets from, arches from, band to, tips of the battlements above the road
T35=dict(HF=29.9,HS=32.3,HT=33.5,sills=(17.8,24.5),town=((-.6,10.2),(16.8,23.4)))
G={
 'porta_san_niccolo':dict(at=(713.02,957.54),rot=92.19,y=50.25,W=14.99,D=10.85,HP=3.6,HG=4.275,cy=10.55,ys=10.76,HF=39.45,HS=42.28,HT=43.62,sills=(17.25,30.2),town=((-.6,11.05),(17.80,23.05),(30.50,36.72)),nb=10,lions=1,arms=(0,1,1,0),lunette=1,crown='f',tint=(1.0,.915,.865),own=(34,34)),
 'porta_romana':dict(at=(-1135.19,1373.34),rot=-24.1,W=18.83,D=12.0,HP=3.5,HG=4.9,cy=9.9,ys=10.2,**T35,nb=12,arms=(0,1),crown='fs',roof='pyramid',seed=3,tint=(1.0,.93,.85)),
 'porta_san_frediano':dict(at=(-1274.06,287.94),rot=-105.4,W=24.04,D=17.35,HP=3.87,HG=5.6,cy=11.2,ys=11.5,HF=28.4,HS=28.4,HT=28.4,sills=(18.9,),town=((-.6,12.2),),nb=15,arms=(0,1),crown='none',roof='tile',seed=5,letters=1,tint=(1.02,.94,.85)),
 'porta_prato':dict(at=(-1292.36,-535.36),rot=-147.2,W=16.39,D=13.0,HP=3.4,HG=4.4,cy=9.8,ys=10.0,**T35,nb=11,arms=(0,1,0),crown='fs',seed=7,tint=(1.03,.95,.85)),
 'porta_faenza':dict(at=(-570,-848),rot=-156.2,W=13.6,D=10.6,HP=3.1,HG=3.9,cy=9.2,ys=9.4,**T35,nb=9,arms=(1,),crown='f',seed=9,tint=(1.0,.93,.86)),
 'porta_san_gallo':dict(at=(459.01,-1177.1),rot=145.6,W=13.9,D=10.4,HP=3.3,HG=4.1,cy=9.7,ys=9.9,**T35,nb=10,lions=1,arms=(0,1,0),crown='fs',seed=11,tint=(1.02,.94,.86)),
 'porta_pinti':dict(at=(904,-532.1),rot=138.9,W=12.6,D=10.4,HP=3.0,HG=4.05,cy=9.1,ys=9.3,**T35,nb=9,arms=(0,),lunette=1,crown='f',seed=13,clear=[[[885.8,-527],[900,-527],[900,-509],[890.5,-509],[886.5,-518]]],tint=(1.0,.93,.85)),
 'porta_croce':dict(at=(1196.72,263.58),rot=74.1,W=12.81,D=10.34,HP=3.2,HG=4.0,cy=9.6,ys=9.8,**T35,nb=9,arms=(0,1),crown='fs',seed=15,tint=(1.03,.94,.84)),
 'porta_guelfa':dict(at=(1111,465.6),rot=67.9,W=12.8,D=10.0,HP=2.9,HG=3.9,cy=8.9,ys=9.1,**T35,nb=9,arms=(2,),crown='f',seed=17,shut=1,tint=(.99,.93,.86)),
 'porta_giustizia':dict(at=(1017.3,702.0),rot=73.1,W=13.4,D=10.4,HP=3.1,HG=4.0,cy=9.4,ys=9.6,HF=34.6,HS=36.9,HT=38.1-1.3,sills=(17.9,28.9),town=((-.6,10.0),(17.0,22.6),(28.0,31.4)),nb=10,arms=(0,),crown='fs',seed=19,tint=(1.0,.92,.85)),
 'porta_polverosa':dict(at=(-722,-779.8),rot=-154.6,W=12.4,D=9.8,HP=2.8,HG=3.7,cy=8.7,ys=8.9,**T35,nb=8,arms=(0,),crown='f',seed=21,shut=1,tint=(1.0,.94,.87)),
 # the small ones, each with a builder of its own
 'porta_san_miniato':dict(at=(452.4,1038.3),rot=23.2,W=7.6,D=1.75,fn='san_miniato',HP=2.0,HG=2.0,cy=5.4,ys=3.5,seed=23,tint=(1.09,.95,.90)),
 'porta_san_giorgio':dict(at=(-83.95,1130.76),rot=-31.5,W=8.35,D=7.14,fn='san_giorgio',HP=1.55,HG=1.55,cy=4.6,ys=3.15,seed=25,tint=(1.09,.95,.90)),
 'porta_servi':dict(at=(723,-804.2),rot=122.0,W=7.4,D=6.4,fn='servi',HP=1.25,HG=1.25,cy=4.2,ys=3.0,seed=27,tint=(1.09,.95,.90)),
 'porta_camaldoli':dict(at=(-1255,672),rot=-49.6,W=7.0,D=1.75,fn='camaldoli',HP=1.35,HG=1.35,cy=3.8,ys=2.5,seed=29,tint=(1.09,.95,.90)),
 'torre_massaio':dict(at=(1147.6,-82),rot=105.1,W=11.5,D=9.5,fn='massaio',clear=[[[1136.5,-104],[1152,-104],[1152,-80],[1136.5,-80]]],seed=31,tint=(1.0,.93,.86)),
}
for k,g in G.items(): g.setdefault('own',(20,20))
