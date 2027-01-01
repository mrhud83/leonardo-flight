"""takes out of the street lists what stands where a landmark model stands, and moves single things (street_fix.json). Runs at the end of street.mjs; can be run again at any time"""
import json,os,shapely
H=os.path.dirname(os.path.abspath(__file__)); D=H+'/../../data/florence/landmarks/'; X=json.load(open(H+'/street_fix.json')); O=[(q['what'],shapely.Polygon(q['ring'])) for q in X['out']]; J=lambda o:json.dumps(o,separators=(',',':'),ensure_ascii=False)
for f,L in(('dress.json',{'rows':(1,3)}),('unreal/street.json',{'rows':(1,3)}),('street.json',{'things':(1,2),'places':(1,2)})):
    o=json.load(open(D+f))
    for k,(a,b) in L.items():
        keep=[]; gone={}
        for r in o[k]:
            w=next((n for n,p in O if p.contains(shapely.Point(r[a],r[b]))),None)
            if w: gone[w]=gone.get(w,0)+1; continue
            if k!='places':
                name=r[0] if k=='things' else (o.get('kinds') or o.get('parts'))[r[0]].split('.')[0]
                for m in X['move']:
                    if name==m['kind'] and abs(r[a]-m['at'][0])<.4 and abs(r[b]-m['at'][1])<.4: r[a]=round(r[a]+m['by'][0],2); r[b]=round(r[b]+m['by'][1],2); gone['moved '+m['kind']]=1
            keep.append(r)
        o[k]=keep; print(f,k,len(keep),gone)
    open(D+f,'w').write('{'+',\n'.join(J(k)+':'+('[\n'+',\n'.join(J(r) for r in v)+']' if k in L else J(v)) for k,v in o.items())+'}\n')
