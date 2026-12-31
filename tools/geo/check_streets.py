"""Main streets of 1505 as canyons: is the axis free, how wide is the street between its fronts, how much of the frontage is closed. python3 tools/geo/check_streets.py"""
import sys, os, pickle, math, numpy as np, shapely
sys.path.insert(0, os.path.dirname(__file__))
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, linemerge
from buildings import WORK
from geo_io import polys
from plan_florence import load
NAMES = {'Via Larga': 'Via Camillo Cavour|Via Cavour', 'Via del Cocomero': 'Via Ricasoli', 'Via dei Servi': "Via dei Servi|Via de' Servi", 'Borgo San Lorenzo': 'Borgo San Lorenzo', 'Via dei Calzaiuoli': "Via dei Calzaiuoli|Via de' Calzaiuoli|Via dei Calzaioli", 'Via del Proconsolo': 'Via del Proconsolo', 'Borgo degli Albizi': 'Borgo degli Albizi', 'Via Tornabuoni': "Via de' Tornabuoni|Via dei Tornabuoni|Via Tornabuoni", 'Via Maggio': 'Via Maggio', 'Borgo San Jacopo': 'Borgo San Iacopo', "Via dei Bardi": "Via de' Bardi|Via dei Bardi", 'Via San Gallo': 'Via San Gallo', 'Via dei Martelli': "Via de' Martelli|Via dei Martelli", 'Via del Corso': 'Via del Corso'}
D = pickle.load(open(WORK + '/florence_plan.pkl', 'rb')); P = [p for p in D['plots'] if p['kind'] != 'arch']; G = [p['g'] for p in P]; T = shapely.STRtree(G); S = load('florence', 'segment'); ring = D['ring']
for n, alt in NAMES.items():
    alt = alt.split('|'); L = [r['g'].intersection(ring) for r in S if r['subtype'] == 'road' and r['name'] in alt and r['g'].intersects(ring) and r.get('class') != 'footway']; L = [q for g in L for q in ([g] if g.geom_type == 'LineString' else getattr(g, 'geoms', [])) if q.geom_type == 'LineString']
    if not L: print(f'{n:22s} no line found', sorted({r["name"] for r in S if r["name"] and n.split()[-1].lower() in r["name"].lower()})[:6]); continue
    on = tot = shut = 0; W = []
    for g in L:
        for s in np.arange(2, g.length - 2, 4.):
            a, b = np.array(g.interpolate(s - .5).coords[0]), np.array(g.interpolate(s + .5).coords[0]); u = (b - a) / max(np.hypot(*(b - a)), 1e-6); v = np.array((-u[1], u[0])); m = (a + b) / 2; tot += 1
            if len(T.query(Point(*m), 'intersects')): on += 1; continue
            d = []
            for sd in (1, -1):
                r = LineString([m, m + v * sd * 16]); h = [r.intersection(G[i]).distance(Point(*m)) for i in T.query(r, 'intersects')]; d.append(min(h) if h else None)
            shut += sum(x is not None for x in d) / 2
            if None not in d: W.append(sum(d))
    if not tot: print(f'{n:22s} line too short'); continue
    print(f'{n:22s} {sum(g.length for g in L):6.0f} m  axis covered {100 * on / tot:4.0f} %  front closed {100 * shut / max(tot - on, 1):4.0f} %  width ' + (' / '.join(f'{x:.1f}' for x in np.percentile(W, [10, 50, 90])) if W else '-'))
