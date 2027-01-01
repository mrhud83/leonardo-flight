"""The colours of Florence in April 1505, one table for everybody: python3 tools/art/dyes.py -> data/florence/dyes.json
Written here as sRGB (that is how one sees them), stored as linear reflectance. No host with measured dye tables could be reached: every value is an estimate from knowledge of plant-dyed cloth,
checked against the rules below. What is sourced is the order of fading: weld goes before madder; linen takes alum and dye badly."""
import json,os,sys
import numpy as np
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'); sys.path.insert(0,os.path.join(ROOT,'tools','people'))
def L(h): c=np.array([int(h[i:i+2],16) for i in(1,3,5)])/255; return [round(float(x),4) for x in np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)]
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]]); M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]])
def lch(c): l,a,b=M2@np.cbrt(M1@np.maximum(np.asarray(c,float),0)); return l,float(np.hypot(a,b)),float(np.degrees(np.arctan2(b,a))%360)
# dyestuff, wool new, wool worn, linen or hemp new, linen worn, who, share of the dyed and undyed cloth seen in a street
DYES=dict(
 undyed=('none: raw hemp, linen, grey or cream fleece','#b5a88e','#978a72','#bbb095','#a79c84','everybody',.40), bleached=('linen laid on the grass and limed','#c9c0ab','#b0a68f','#cdc6b5','#bcb3a0','shirts, caps, sheets; the better off whiter',.12),
 walnut=('walnut hulls, sumach; also naturally dark wool','#57432f','#6c5a46','#7d6a52','#94846c','working people, friars',.13), woad=('woad, one or two dips','#47596c','#67717a','#74838f','#8f979a','working people; aprons, hose',.08),
 woad_deep=('woad, many dips: dear','#2b3a50','#434e5d','#4f6076','#717c88','gowns of citizens, festive cloth',.015), madder=('madder on alum','#84382b','#865447','#a2604e','#ad8877','nearly everybody, as hose, caps, skirts',.08),
 madder_light=('second bath of madder, or madder with much use','#9f6250','#977668','#b0806d','#b59c8c','as madder',.05), weld=('weld on alum, goes first in the sun','#ab9144','#9e8d61','#b8a468','#b3a682','linings, women, children, hose',.025),
 green=('woad over weld; the yellow fades, blue-grey or olive stays','#4d5a3b','#626857','#77806a','#8d9080','women, hunters, hose',.025), olive=('weld with iron','#5c5638','#6d6751','#7f795f','#949078','working people',.02),
 black=('oak gall and iron over woad: brown-black, rusts','#27241f','#453b33','#4a4540','#6a6158','office, mourning, notaries, priests, the old',.03), kermes=('kermes, the scale insect of the oak: by far the dearest','#78232a','#784642','#96504c','#a97d75','rich gowns, lining, caps of rank only',.008),
 rose=('brazilwood, light madder','#9d5f58','#9a7a70','#b08278','#b9a095','young women, hose',.007), murrey=('orchil with woad, or madder with iron','#573540','#6a5053','#7c6066','#948285','better off citizens',.005), tawny=('madder with weld','#96623a','#927153','#ab825f','#b09a7f','hose, women, children',.005))
# flat names for people (tools/people/dyes.py reads them): clothes after years of sun and washing, before stains
def people():
    import importlib.util; s=importlib.util.spec_from_file_location('people_dyes',os.path.join(ROOT,'tools','people','dyes.py')); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return {k:[round(float(x),4) for x in v] for k,v in m.D.items()}
HEMP=['#bab5a8','#94866d','#c8c3b6','#705f4a','#a39778','#8e8a82']      # undyed awning cloth: rain-grey white, tan, washed pale, nearly brown, straw tan, dull grey
W=lambda c,w,dirt,fade,**k: dict(c=L(c) if c[0]=='#' else c,w=w,dirt=dirt,fade=fade,**k)
S=lambda c,wide,pitch: dict(c=L(c),width=wide,pitch=pitch)
D=lambda n,f,i: DYES[n][1+2*(f=='linen')+(i=='worn')]
USE=dict(
 awning=[W(h,w,[.35,.85],[.3,.9],name='undyed hemp') for h,w in zip(HEMP,(15,15,12,13,12,8))]
  +[W(HEMP[0],5,[.35,.8],[.4,.9],name='narrow woven stripe, worn blue',stripe=S('#7a8283',.022,.19)),W(HEMP[2],4,[.35,.8],[.4,.9],name='paired narrow stripe, worn blue',stripe=dict(S('#828a8a',.012,.24),pair=.035)),W(HEMP[1],6,[.35,.8],[.4,.9],name='narrow woven stripe, walnut',stripe=S('#84715a',.028,.22))]
  +[W('#98735d',4,[.4,.85],[.6,1],name='faded madder'),W('#a8966f',3,[.4,.85],[.6,1],name='faded ochre, earth rubbed in'),W('#8b7f6c',3,[.6,1],[.5,1],name='old sailcloth and sacking, pieced')],
 washing=[W('#c9c1ae',40,[.05,.3],[.2,.6],name='bleached linen'),W('#b9ae96',30,[.1,.4],[.2,.7],name='raw linen'),W('#9c9079',10,[.2,.5],[.3,.7],name='undyed wool'),W(D('woad','linen','worn'),8,[.1,.4],[.3,.8],name='woad'),W(D('madder','linen','worn'),6,[.1,.4],[.3,.8],name='madder'),W(D('walnut','wool','worn'),6,[.1,.4],[.3,.8],name='walnut')],
 dyers=[W(D(n,'wool','new'),w,[0,.1],[0,.1],name=n+', fresh') for n,w in(('madder',26),('woad',24),('woad_deep',8),('weld',12),('green',9),('walnut',7),('black',6),('kermes',3),('madder_light',5))]+[W('#b5a88e',10,[0,.15],[0,.2],name='white cloth waiting for the vat')],
 drying=[W('#b5a88e',46,[0,.15],[0,.2],name='washed or fulled, undyed')]+[W(D(n,'wool','new'),w,[0,.1],[0,.15],name=n) for n,w in(('madder',16),('woad',14),('walnut',7),('weld',5),('green',5),('black',4),('woad_deep',3))],
 banner=[W('#8a3a30',30,[.1,.35],[.2,.5],name='red of madder or kermes'),W('#c4bba6',30,[.1,.35],[.2,.5],name='white linen'),W('#4a5a70',20,[.1,.35],[.2,.5],name='blue'),W('#a98f52',20,[.1,.3],[.2,.5],name='yellow')],
 rug=[W('#a89c86',30,[.3,.7],[.3,.7],name='undyed wool blanket',stripe=S('#5f5142',.045,.30)),W('#8d8069',20,[.3,.7],[.3,.7],name='grey-brown blanket'),W('#7d5347',20,[.2,.6],[.3,.8],name='madder',stripe=S('#4a505c',.05,.26)),W('#606a73',12,[.2,.6],[.3,.8],name='woad',stripe=S('#a89c86',.03,.22)),W('#6a5a47',18,[.3,.7],[.2,.6],name='sheepskin or walnut wool')],
 sack=[W('#a3916f',45,[.3,.9],[.2,.7],name='hemp sacking'),W('#8f7f63',35,[.4,1],[.2,.7],name='old hemp'),W('#b3a688',20,[.2,.6],[.2,.7],name='flour sack')],
 stall=[W('#aea288',45,[.3,.8],[.3,.8],name='hemp over the board'),W('#8f846f',25,[.4,.9],[.3,.8],name='old sheet'),W(D('walnut','linen','worn'),12,[.3,.8],[.3,.8],name='walnut'),W(D('woad','linen','worn'),9,[.3,.7],[.4,.9],name='woad'),W(D('madder','linen','worn'),9,[.3,.7],[.4,.9],name='madder')],
 window=[W('#b9ae96',34,[.15,.5],[.3,.8],name='linen'),W('#c3bba8',20,[.1,.4],[.3,.8],name='bleached linen')]+[W(D(n,'linen','worn'),w,[.15,.5],[.4,.9],name=n) for n,w in(('madder',13),('woad',14),('weld',7),('green',6),('walnut',6))],
 goods_cloth=[W(D(n,'wool','new'),w,[0,.1],[0,.1],name=n) for n,w in(('madder',19),('woad',17),('woad_deep',7),('walnut',15),('black',9),('green',7),('weld',6),('murrey',4),('kermes',2),('madder_light',5))]+[W('#b5a88e',20,[0,.1],[0,.1],name='undyed')])
SIGN=dict(red=('iron oxide, red lead only on dear signs','#833f2d','#8c5b4a'),ochre=('yellow earth','#a98345','#a48b62'),blue=('indigo or azurite in size','#48586b','#6c757b'),green=('green earth, verdigris gone brown','#5a6247','#6b6b55'),white=('lead white or lime, yellowed','#cbc2ab','#b3a98f'),black=('lamp black','#2b2825','#4a443d'),gold=('mosaic gold or brass leaf, mostly rubbed off','#a5813f','#8f774c'))
WOOD=dict(bare_grey=('weathered oak and chestnut: 80 in 100','#8b8171','#7a7061'),oiled=('linseed oil, darkened','#6b4f35','#5f4b38'),oxblood=('iron oxide in oil, doors and carts','#6f3b2c','#755245'),green_earth=('green earth in oil, a few shutters','#616a53','#73745f'),lime=('limewash','#c6beab','#aaa08b'),tarred=('pitch: boats, wheels','#2e2823','#40382f'))
# wares; new: fresh in the shade of a stall, worn: the older, dusty or bruised one beside it. Mix both in one basket
GOODS=dict(cabbage_out=('#77866d','#8b8a6b'),cabbage_heart=('#a9b184','#aeab82'),cabbage_red=('#6a4b5b','#765f62'),kale=('#4f6250','#68705a'),leek_green=('#64775b','#7f8462'),leek_white=('#c9c8b0','#b8b091'),lettuce=('#809250','#8d915c'),chicory=('#687a42','#7c7d50'),chard=('#56693c','#6f7350'),fennel=('#a9b692','#abab87'),artichoke=('#737d5c','#7d7660'),artichoke_violet=('#6d5d61','#756761'),broad_bean=('#7a9050','#7f8455'),pea=('#7f9a55','#8a8d5b'),herbs=('#5f7340','#737551'),basil=('#56703a','#6c7247'),
 onion=('#a3714a','#98795a'),onion_red=('#7c4650','#7f5d5b'),onion_white=('#c4baa0','#b0a486'),garlic=('#c5bba9','#b1a48f'),turnip=('#c0b69f','#a99c80'),radish=('#9c5057','#8f6459'),carrot_yellow=('#b0884d','#9f845a'),carrot_violet=('#5a3c46','#68504f'),apple_russet=('#9a7a4a','#8d7350'),apple_green=('#9ba05c','#a09b66'),apple_red=('#8f4a3b','#8a5c4a'),lemon=('#c9ac4c','#b9a25a'),citron=('#b7a552','#aa9b60'),bitter_orange=('#b9743a','#a87748'),fig_dry=('#75604a','#6a5949'),chestnut=('#5d3a29','#694b39'),walnut_shell=('#9b7f5b','#8a745a'),chickpea=('#b39a6f','#a3906d'),lupin=('#b9a04f','#ab975f'),date=('#5f4230','#654d3b'),
 bread_crust=('#9a6b3e','#835c3b'),bread_dark=('#6d4f35','#5f4836'),crumb=('#bfae8c','#ab9a7a'),cheese_rind=('#b39a68','#9a845d'),cheese_fresh=('#cbc2ac','#bfb496'),ham=('#7a4d3d','#6d4a3c'),salame=('#6b3b36','#5f403a'),lard=('#c7baa2','#b5a489'),meat=('#7c3632','#6b3a34'),egg=('#c0a487','#c8bda8'),wax_yellow=('#b8934e','#a6895a'),wax_white=('#cbc3ad','#bcb195'),straw=('#b39d6b','#96875f'),willow_new=('#a88d5f','#907a57'),willow_old=('#7d6c53','#6b5e4c'),rope=('#9a8863','#837559'),leather_new=('#98683f','#7d5b40'),leather_old=('#5d4534','#50402f'),terracotta=('#a3694b','#8f6650'),majolica_white=('#c6c2b4','#b9b3a1'),majolica_blue=('#455a7a','#58677c'),majolica_ochre=('#ab843f','#9f8450'),copper=('#8e5b41','#5d4b3d'),
 rose_flower=('#a8505a','#93605c'),gillyflower=('#b07a80','#9b7873'),iris=('#5e5a85','#6c6880'),broom=('#c8a63d','#b39a50'),wool_raw=('#bdb19a','#a5977e'),feather_hen=('#8a5f3f','#7b5d46'))
SLOT=[('hemp, light','#a8997c'),('hemp, grey','#8b7f69'),('madder, fresh',D('madder','wool','new')),('madder, deep','#70352c'),('woad, fresh',D('woad','wool','new')),('woad, many dips',D('woad_deep','wool','new')),('weld, fresh',D('weld','wool','new')),('walnut',D('walnut','wool','new')),('green, woad over weld',D('green','wool','new')),('black',D('black','wool','new')),('bleached linen','#c9c0ab'),('kermes: seldom',D('kermes','wool','new')),('murrey',D('murrey','wool','new')),('tawny',D('tawny','wool','new'))]+[('awning '+str(i),h) for i,h in enumerate(HEMP)]+[('awning, faded madder','#98735d'),('awning, faded ochre','#a8966f'),('awning, old sailcloth','#8b7f6c')]
# greatest purity (OKLab chroma) by hue: cloth worn in the sun, cloth fresh from the vat, paint outdoors, wares. Knots at hue 0 30 60 90 120 150 200 250 290 330
HUE=[0,30,60,90,120,150,200,250,290,330,360]
CAP=dict(worn=[.055,.075,.066,.068,.042,.034,.030,.036,.034,.040,.055],fresh=[.110,.125,.100,.100,.062,.048,.045,.060,.050,.070,.110],paint=[.080,.100,.095,.095,.055,.045,.045,.055,.045,.055,.080],wares=[.130,.130,.115,.135,.115,.080,.050,.070,.075,.090,.130],plaster=[.030,.055,.062,.060,.035,.028,.022,.022,.022,.025,.030])
BASE=dict(cloth_awning=[.50,.44,.33],cloth_dyed=[.50,.46,.38],cloth_canvas=[.50,.435,.315],cloth_banner=[.60,.57,.49])
def main():
    pair=lambda t: dict(what=t[0],new=L(t[1]),worn=L(t[2]))
    J=dict(note="Linear reflectance, 0..1: what the finished surface reflects on average, pattern of the weave included. Not sRGB, not a multiplier. Tint for a vertex colour or a row = value / base of the material (see base). Made by tools/art/dyes.py; rules and stains in docs/SURFACES.md section N",
      source="every value: estimate (surface artist). Order of fading weld before madder, and that linen takes dye badly: literature on natural dyes, see docs/SOURCES.md",
      base=BASE,cloth=people(),dyes={k:dict(stuff=v[0],wool=dict(new=L(v[1]),worn=L(v[2])),linen=dict(new=L(v[3]),worn=L(v[4])),who=v[5],share=v[6],source='estimate') for k,v in DYES.items()},
      use=USE,slots=[dict(name=n,c=L(h),tint=[round(a/b,3) for a,b in zip(L(h),BASE['cloth_awning'])]) for n,h in SLOT],sign={k:pair(v) for k,v in SIGN.items()},wood={k:pair(v) for k,v in WOOD.items()},goods={k:dict(new=L(a),worn=L(b)) for k,(a,b) in GOODS.items()},
      versions=dict(note='share of each version of the drawn awnings; rows of canopy and mroof take no dye (-1)',canopy=[12.5,12.5,12.5,12.5,12.5,5,15,12.5,5],mroof=[8.3,8.3,8.3,8.3,3.3,8.3,3.3,8.3,7.5,8.3,7.5,8.3,3.4,8.3]),
      slotWeights=dict(note='slot numbers and weights for rows that take a dye',hang=[[0,46],[2,16],[4,14],[7,7],[6,5],[8,5],[9,4],[5,3]],stall=[[14,15],[15,15],[16,12],[17,13],[18,12],[19,8],[20,4],[21,3],[22,3]]),
      limits=dict(brightest=.62,hue=HUE,chroma=CAP,space='OKLab chroma by hue angle in degrees, straight lines between'))
    bad=[]; 
    def look(path,c,kind):
        l,C,h=lch(c); m=np.interp(h,HUE,CAP[kind]); 
        if max(c)>.62 or C>m*1.03: bad.append((path,[round(x,3) for x in c],round(C,3),round(h),round(float(m),3)))
    for k,v in J['dyes'].items(): [look(f'dyes.{k}.{f}.{a}',v[f][a],'fresh' if a=='new' else 'worn') for f in('wool','linen') for a in('new','worn')]
    for k,v in J['cloth'].items(): look('cloth.'+k,v,'fresh')
    for k,l in USE.items(): [look(f"use.{k}.{q['name']}",q['c'],'fresh' if k in('dyers','drying','goods_cloth','banner') else 'worn') for q in l]
    for k,v in J['goods'].items(): [look('goods.'+k+'.'+a,v[a],'wares') for a in v]
    for g in('sign','wood'): [look(g+'.'+k+'.'+a,v[a],'paint') for k,v in J[g].items() for a in('new','worn')]
    for b in bad: print('over the limit',*b)
    for k,l in USE.items(): print(k,sum(q['w'] for q in l),end='  ')
    print('\nshares of dyes',round(sum(v[6] for v in DYES.values()),3)); out=os.path.join(ROOT,'data','florence','dyes.json')
    s=json.dumps(J,separators=(',',':')); import re; s=re.sub(r'(?<=[\]}]),(?="[a-z_]+":[\[{])',',\n',s); open(out,'w').write(s+'\n'); print(out,len(s))
if __name__=='__main__': main()
