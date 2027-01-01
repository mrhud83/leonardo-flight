"""Woven cloth with its stains for the path tracer: used from tools/film/scene.py with its node helper g.  The same recipe stands in docs/SURFACES.md section N for Unreal.
cloth(g, name, tint, uv, P, root) -> (colour, height).  tint = vertex colour x 2 x row colour; root = tex/city/cloth of the repository"""
import os
BASE=dict(cloth_awning=(.50,.44,.33),cloth_dyed=(.50,.46,.38),cloth_canvas=(.50,.435,.315),cloth_banner=(.60,.57,.49))
def cloth(g,name,tint,uv,P,root):
    w,_=g.pic(os.path.join(root,'weave.webp'),uv/.50,False); rnd=g.white(g.xyz(g.m('FLOOR',(P.x+P.z)*.33),g.m('FLOOR',P.y*.33),4.0),True)      # another piece of the stain sheet every 3 m, so that no two neighbours agree
    hemp=.75 if name in('cloth_awning','cloth_canvas') else .15; thread=g.mix(w.x,w.y,hemp)*2.0
    q=uv/2.60+g.noise(P,.9,2.0,.5,0,True)*.05; s,_=g.pic(os.path.join(root,'stain.webp'),q,False); s2,_=g.pic(os.path.join(root,'stain.webp'),g.xyz(uv.y*.31+.37,uv.x*.31+.61),False)
    c=tint*BASE.get(name,BASE['cloth_dyed']); lum=g.vm('DOT_PRODUCT',c,(.25,.60,.15)); c=c*g.mix(1.0,thread,.80)
    take=g.noise(P*(1.0,1.0,.45),2.3,5.0,.62); c=c*g.mix(.84,1.14,g.smooth(.25,.75,take))      # dye and bleach never take evenly
    old=g.smooth(.34,.66,g.noise(P,.55,3.0,.5,7.0))*.75+.25; white=g.smooth(.10,.40,lum)*.65+.35      # stains show on pale cloth, hardly on black
    tide=g.smooth(.06,.42,g.m('MAXIMUM',s.x,s2.x*.85))*old*white; c=g.mix(c,c*(.46,.35,.22),tide*.85)      # brown rims where water stood and dried
    c=g.mix(c,c*(.47,.42,.34),g.smooth(.08,.48,s.z)*old*white*.85); c=g.mix(c,c*(.27,.28,.25),g.smooth(.12,.80,s.y)*old*.92)      # runs; mildew and soot
    if name in('cloth_awning','cloth_canvas'):
        m=g.noise(P*(1.0,1.0,.7),.62,4.0,.56,17.0); rim=g.smooth(.034,.002,g.m('ABSOLUTE',m-.550))*g.smooth(.42,.66,take); pool=g.smooth(.535,.56,m); c=g.mix(c,c*(.80,.73,.62),pool*.75); c=g.mix(c,c*(.56,.45,.31),rim*.62); m2=g.noise(P,.95,4.0,.6,23.0); c=g.mix(c,c*(.60,.60,.56),g.smooth(.57,.66,m2)*.70)      # pools of a wet winter, a metre across with a brown edge, and grey mildew: what the eye sees from afar
        smoke=g.smooth(.52,.74,g.noise(P,.75,4.0,.6,13.0)); c=g.mix(c,c*(.55,.50,.44),smoke*.75)      # smoke of the braziers, greasy hands
        above=g.smooth(.05,.35,g.geo('Normal').z)      # only on the side the birds see
        for k,(wide,most) in enumerate(((.61,.62),(.37,.80))):      # birds: a white splash with a run below it, one in every second or third field
            q=uv/wide+(k*.37,k*.61,0.0); cell=g.xyz(g.m('FLOOR',q.x),g.m('FLOOR',q.y),k+2.0); r=g.white(cell,True); r2=g.white(cell+(17.0,5.0,0.0)); dx=(g.m('FRACT',q.x)-(r.x*.6+.2))*wide; dy=(g.m('FRACT',q.y)-(r.y*.6+.2))*wide; jag=(g.noise(P,38.0,3.0,.6)-.5)*.011; far=g.vm('LENGTH',g.xyz(dx+jag,dy*g.mix(.35,.9,r.z)+jag)); on=g.smooth(.0125,.0085,far-r.z*.008)*g.m('GREATER_THAN',r2,most); ring=g.smooth(.0015,.0035,far); c=g.mix(c,g.mix((.13,.125,.10),(.56,.55,.50),ring),on*above*.88)
    return c,w.z
