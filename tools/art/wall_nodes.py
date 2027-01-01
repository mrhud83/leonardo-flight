"""Limewash on plaster fronts for the path tracer: used from tools/film/scene.py (m_wall) with its node helper g.  The same recipe stands in docs/SURFACES.md section M3 for Unreal.
limewash(g, base, u, v, H, s1, s2, P) -> colour.  base: plaster in the colour of the house; u, v: metres along and up the wall; H: its height; s1, s2: random numbers of the house"""
def limewash(g,base,u,v,H,s1,s2,P):
    q=g.xyz(u,v,s1*70.0); wide=g.noise(q,.33,5.0,.60); mid=g.noise(q,1.25,6.0,.64,3.0); fine=g.noise(q,6.0,4.0,.62,5.0); brush=g.noise(g.xyz(u*1.4,v*7.0,s2*40.0),1.0,4.0,.6); up=g.smooth(.25,1.0,v/(H+.01)); drop=H-v
    lum=g.vm('DOT_PRODUCT',base,(.2126,.7152,.0722)); lime=g.scale((1.13,1.02,.80),lum*1.06+.012)      # the older, paler coat under the ochre
    thin=g.smooth(.30,.74,wide*.50+mid*.34+brush*.10+fine*.06+up*.13)*.62+up*.16; c=g.mix(base,lime,thin)      # ochre that has worn thin, more so above
    for k,(size,lo,tone) in enumerate((( .27,.585,(.84,.87,.92)),(.44,.610,(1.07,.97,.84)),(.62,.640,(.70,.68,.66)))):      # old repairs, each its own mix of lime and sand
        n=g.noise(g.xyz(u+k*31.0,v*1.25,s2*60.0+k*7.0),size,2.5,.45)+(mid-.5)*.05+(fine-.5)*.012; on=g.smooth(lo,lo+.012,n); rim=on*g.smooth(lo+.034,lo+.010,n); flat=g.mix(c,lime,.55)*tone*g.mix(.90,1.08,fine); c=g.mix(c,flat,on*.80); c=c*g.mix(1.0,.80,rim*g.smooth(.40,.60,mid))
    run=g.noise(g.xyz(u*3.1,v*.13,s1*33.0),1.0,5.0,.66); wash=g.m('EXPONENT',g.m('MAXIMUM',drop,0.0)*-.62)*g.smooth(.34,.60,run+mid*.12); c=g.mix(c,lime*(.96,.98,1.02),wash*.80)      # rain has rinsed it under the eaves, in tongues
    c=g.mix(c,c*(.60,.56,.50),g.smooth(.52,.66,run)*g.smooth(5.5,.8,drop)*.42)      # and soot has run down beside them
    wet=g.smooth(2.9,.15,v+(mid-.5)*2.6+(wide-.5)*1.6); c=g.mix(c,c*(.52,.47,.40),wet*.80); tide=g.smooth(.16,0.0,g.m('ABSOLUTE',v+(wide-.5)*1.5-1.15)); c=g.mix(c,lime*(.92,.92,.92),tide*g.smooth(.5,.7,mid)*.45)      # damp and mud at the foot, salt at its upper edge
    Y=g.vm('DOT_PRODUCT',c,(.2126,.7152,.0722)); return g.scale(c,g.m('MINIMUM',g.m('DIVIDE',.52,Y+.001),1.0))
