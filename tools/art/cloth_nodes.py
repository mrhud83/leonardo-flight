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
    tide=g.m('MAXIMUM',s.x,s2.x*.7)*old*white; c=g.mix(c,c*(.60,.50,.36),g.m('MINIMUM',tide*1.35,1.0))
    c=g.mix(c,c*(.55,.50,.42),g.smooth(.10,.55,s.z)*old*white*.75); c=g.mix(c,c*(.40,.40,.38),g.smooth(.15,.9,s.y)*old*.80)
    return c,w.z
