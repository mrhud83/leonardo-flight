"""Clear width of the streets in old_streets.py and of the old market lanes, in a plan. usage: python3 tools/geo/old_widths.py [plan.pkl]. Columns: 10 / 50 / 90 % of the width, share of the axis that is covered"""
import sys, os, pickle, numpy as np, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import LineString, Point
import old_streets as O
WORK = '/home/user/data/geo/work'; D = pickle.load(open(sys.argv[1] if len(sys.argv) > 1 else f'{WORK}/florence_plan.pkl', 'rb')); G = np.array([p['g'] for p in D['plots'] if p['kind'] != 'arch'], object); T = shapely.STRtree(G)
W = {}


def width(line):
    L = LineString(line); w = []; hit = 0; S = np.arange(2, L.length - 1, 1.5)
    for s in S:
        a, b = (np.array(L.interpolate(s + o).coords[0]) for o in (-.5, .5)); u = (b - a) / np.hypot(*(b - a)); v = np.array([-u[1], u[0]]); m = (a + b) / 2; best = None
        for o in np.arange(-9, 9.1, .5):                                  # the open gap nearest to the old axis
            q = m + v * o
            if len(T.query(Point(*q), 'intersects')): continue
            if best is None or abs(o) < abs(best): best = o
        if best is None: hit += 1; continue
        q = m + v * best; d = [O._hit(T, G, q, v * k, 20.) for k in (1, -1)]
        if None not in d and np.isfinite(sum(d)): w.append(sum(d))
    return np.percentile(w, [10, 50, 90]).round(1) if w else [0, 0, 0], hit / max(len(S), 1)


if __name__ == '__main__':
    for n, l in [(t['name'], t['line']) for t in O.STREETS] + [(nm, l) for l, w, nm in D['lanes']] + [('Camaldoli di San Lorenzo', c) for _, c in O.CAM_LINES] + [('Via Larga', [(-10, -200), (60, -330), (150, -500)])]: w, c = width(l); print('%-48s %5.1f %5.1f %5.1f   covered %3.0f %%' % (n[:48], *w, 100 * c))
