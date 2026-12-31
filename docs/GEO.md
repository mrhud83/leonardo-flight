# The land and the houses of Florence, 1505

Metres. x east, z south, y above sea level. Origin: the Duomo, 43.7731 N 11.2560 E. Everything here is built by `tools/geo/*.py` from the sources in `docs/SOURCES.md` and is city-generic: another city needs a plan script like `plan_florence.py` and an entry in `PLACE` in `src/world/world.js`.

## Terrain
Four height grids: core 5 m (5 x 5 km), Monte Ceceri 5 m (2.5 x 2.5 km), middle 20 m (20 x 20 km), far 60 m (61 x 61 km). Base: TINITALY 1.1 (10 m bare-earth model of Italy), checked against Copernicus GLO-30.

Changed from today to 1505:
| Change | Standing |
|---|---|
| Embankments and lungarni removed, banks sloped; walls only where houses stood on the river | documented in general, exact edges estimated |
| Piazzale Michelangelo terrace and its avenue (1870s) smoothed away | documented |
| Railway cuttings, motorway banks and large flat industrial pads smoothed | documented as modern; new surface interpolated |
| Arno in three pools split by the two weirs: 45.0, 41.8 and 38.0 m | weirs documented, **levels estimated**; no gauge record found |
| Street level in the centre smoothed and drawn to the few published levels (control points below) | thin evidence; the ground has risen a little since 1505, not corrected |
| Open stone quarries cut into Monte Ceceri | quarrying documented, shapes invented |

### Check against known heights
Error = our ground minus the published height. "Control" points helped to set the town level, so they prove nothing.
| Place | Ours | Known | Error |
|---|---|---|---|
| Fiesole, main square | 295.5 | 295 | +0.5 |
| Monte Ceceri, top | 412.6 | 414 | -1.4 |
| Arcetri | 180.2 | 179 | +1.2 |
| Belvedere slope | 119.8 | 121 | -1.2 |
| Boboli slope | 71.7 | 70 | +1.7 |
| Ricorboli | 80.4 | 77 | +3.4 |
| Cascine | 41.4 | 44 | -2.6 |
| Pignone | 46.8 | 48 | -1.2 |
| Rovezzano | 59.0 | 59 | 0.0 |
| Monte Morello, Poggio all'Aia | 931.0 | 934 | -3.0 |
| Monte Morello, Poggio Casaccia | 917.9 | 921 | -3.1 |
| Piazzale Michelangelo | 95.6 | 103 | -7.4 (modern terrace removed on purpose) |
| Porta San Miniato | 68.9 | 50 | +18.9 (the map tag looks wrong: TINITALY 69, GLO-30 73) |
| Piazza della Signoria (control) | 49.8 | 50 | -0.2 |
| Santa Croce (control) | 47.7 | 48 | -0.3 |
| San Marco (control) | 49.2 | 49 | +0.2 |
| San Gallo plain (control) | 58.7 | 60 | -1.3 |

The 13 independent points: median absolute error 1.7 m, rms 5.9 m with the doubtful Porta San Miniato tag included.

Bare ground, no buildings, from about 300 m above the Duomo: `docs/img/terrain_south.jpg` (Arno, San Miniato, Arcetri) and `docs/img/terrain_north.jpg` (plain, Fiesole, Monte Morello).

LiDAR was not used. The national survey lists 20 tiles over the old centre without a flight date, so surveyed coverage there is 0 %. 255 flown tiles (January and February 2009) lie around it, the nearest about 1.8 km from the centre's edge.

## Houses
16,189 buildings. Plots come from today's footprints (Overture / OpenStreetMap), then:
| Area | How | Standing |
|---|---|---|
| Blocks inside the walls | today's footprints without anything mapped as modern; deep plots split into the narrow medieval width | street lines documented, plot lines mostly plausible |
| Mercato Vecchio and the Ghetto (razed 1885-95) | rebuilt as lanes, small lots, towers, four churches, the market square | the quarter is documented; **single lots are invented** |
| Ground of the Uffizi (from 1560) | two sides of small houses with San Pier Scheraggio | documented that houses stood there; lots invented |
| Avenues of the 1800s, station, Piazza Beccaria and so on | removed; gardens, vines and open land inside the walls | documented (large open areas until the 1800s); planting invented |
| Outside the walls | farms, villas, barns, dovecotes along lanes | density plausible, places invented unless on an old church or villa name |

Heights: **none is a measured height.** All are estimates by type, plot size and distance from the old market. For 747 houses (5 % of all buildings) today's number of floors was mixed in, less the storey usually added since. The map data does carry a height for 927 footprints in the centre, but these describe today's raised houses and were not used. Eaves come out at 3.6 / 6.7 / 9.1 / 11.8 / 14.9 m (5th, 25th, 50th, 75th and 95th percentile).

Roofs: every plan is cut into convex cells of at most 14.5 m depth (churches 23 m). Roof height = eave + slope (15.5 to 20.5 degrees) x distance to the nearest edge that drains. Party walls get no eave.

## Files
- `tiles/`: one compact record per building, 256 m tiles. The browser worker (`src/world/worker*.js`) makes walls and roofs at three levels of detail; the main thread uses the same record for collisions.
- `terrain/*.bin`: 16-bit steps, plane predictor, low bytes then high bytes, gzip. `water.bin`, `quay.bin`: meshes.
- `streets/class_*.bin`: what covers the ground (row order of `src/world/materials/ground.js`), 1 m, 4 m and 30 m. `skyvis.bin`: share of open sky over each 2 m of ground, so narrow streets are dark. `roofh.bin`: roof height near by.
- `trees/*.bin`: 425,755 trees and 267,898 patches of distant wood. Column order in `tools/geo/ground.py`. `data/common/trees`: the plants, baked from CC0 scans by `tools/geo/trees_bake.py`.

## Checks to run again
`tools/geo/check_terrain.py` (heights), `node tools/geo/check_takes.mjs` (recorded flights against roofs), `dev-city.html` (look).
