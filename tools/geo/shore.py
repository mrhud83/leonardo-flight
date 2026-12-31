"""What stands along the Arno inside the walls, stretch by stretch: shared by the plan (houses in the river), the terrain (steep or open shore) and banks.py (walls, feet, stones).
Which kind of shore stood where follows the Chain view (1470-82) and the drawings of C. Ricci, Cento vedute, plates XXX to XLIII; the exact ends of each stretch are estimates."""
import numpy as np, shapely
from shapely.geometry import LineString, Point
from shapely.ops import linemerge

# x from, x to, kind. open: bare sloping shore; low: broken low wall at the foot of a slope; wall: river wall to street level; house: houses stand straight in the water
NORTH = [(-1500, -930, 'open'), (-930, -760, 'low'), (-760, -612, 'wall'), (-612, -522, 'house'), (-522, -418, 'wall'), (-418, -300, 'house'), (-300, 152, 'wall'), (152, 236, 'house'), (236, 420, 'wall'), (420, 560, 'low'), (560, 1100, 'open')]
SOUTH = [(-1500, -905, 'open'), (-905, -790, 'low'), (-790, -610, 'wall'), (-610, -470, 'low'), (-470, -205, 'house'), (-205, 205, 'house'), (205, 300, 'wall'), (300, 420, 'wall'), (420, 520, 'low'), (520, 1100, 'open')]
BRIDGES = [((-230, 566), 17), ((-457, 452), 13), ((-700, 317), 13), ((220, 768), 13)]                      # keep clear of the abutments
GATES = [((120, 654, 153, 700), (140, 683)), ((347, 790, 381, 840), (360, 814.9))]                                                                # river gates, built with the landmarks: box to keep free of drains, posts, steps (the wall runs through), centre
KIND = {'open': 0, 'low': 1, 'wall': 2, 'house': 3}


class Shore:
    """both shore lines, points every `step` m in the direction of the outline, with the way inland"""
    def __init__(s, river, line, step=1.0):
        s.river, s.line = river, line; s.runs = []; town = shapely.box(-1230, -400, 1000, 1200); e = river.exterior.intersection(town); e = linemerge(e) if e.geom_type != 'LineString' else e; ref = shapely.get_coordinates(line)
        for l in (e.geoms if hasattr(e, 'geoms') else [e]):
            if l.length < 60: continue
            n = int(l.length / step); c = shapely.get_coordinates(l.interpolate(np.linspace(0, l.length, n + 1))); k = np.ones(9) / 9; cs = np.column_stack([np.convolve(np.pad(c[:, i], 4, mode='edge'), k, 'valid') for i in (0, 1)]); d = np.gradient(cs, axis=0); d /= np.hypot(*d.T)[:, None]; nn = np.column_stack([-d[:, 1], d[:, 0]])
            if np.mean(shapely.contains(river, shapely.points(cs + nn * 4))) > .5: nn = -nn
            q = shapely.get_coordinates(line.interpolate(line.line_locate_point(shapely.points(cs)))); north = np.median(cs[:, 1] - q[:, 1]) < 0
            s.runs.append(dict(c=cs, n=nn, s=np.arange(len(cs)) * l.length / n, north=north, kind=s.kind(cs[:, 0], cs[:, 1], north)))
        s.tree = shapely.STRtree([LineString(r['c']) for r in s.runs]); s.pts = np.vstack([r['c'] for r in s.runs]); s.k = np.concatenate([r['kind'] for r in s.runs])

    @staticmethod
    def kind(x, z, north):
        k = np.zeros(len(x), int)
        for a, b, t in (NORTH if north else SOUTH): k[(x >= a) & (x < b)] = KIND[t]
        for (bx, bz), r in BRIDGES: k[(np.hypot(x - bx, z - bz) < 85) & (k == 3) & (np.abs((x - bx)) < r)] = 2
        return k

    def at(s, x, z):
        """kind of the nearest shore point"""
        from scipy.spatial import cKDTree
        if not hasattr(s, 'kd'): s.kd = cKDTree(s.pts)
        d, i = s.kd.query(np.column_stack([x, z])); return s.k[i], d
