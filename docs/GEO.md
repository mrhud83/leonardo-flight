# The land and the houses of Florence, 1505

Metres. x east, z south, y above sea level. Origin: the Duomo, 43.7731 N 11.2560 E. Everything here is built by `tools/geo/*.py` from the sources in `docs/SOURCES.md` and is city-generic: another city needs a plan script like `plan_florence.py` and an entry in `PLACE` in `src/world/world.js`.

## Terrain
Six height grids: shore 1.25 m (2.6 x 1.3 km, both banks inside the walls), town river 2.5 m (2.6 x 2.6 km), core 5 m (5 x 5 km), Monte Ceceri 5 m (2.5 x 2.5 km), middle 20 m (20 x 20 km), far 60 m (61 x 61 km). Base: TINITALY 1.1 (10 m bare-earth model of Italy), checked against Copernicus GLO-30.

Changed from today to 1505:
| Change | Standing |
|---|---|
| Embankments and lungarni removed, banks sloped; walls only where houses stood on the river | documented in general, exact edges estimated |
| Piazzale Michelangelo terrace and its avenue (1870s) smoothed away | documented |
| Railway cuttings, motorway banks and large flat industrial pads smoothed | documented as modern; new surface interpolated |
| Arno in three pools split by the two weirs: 45.0, 41.8 and 38.0 m | weirs documented, **levels estimated**; no gauge record found |
| Street level in the centre smoothed and drawn to the few published levels (control points below) | thin evidence; the ground has risen a little since 1505, not corrected |
| River banks inside the walls: uneven, with spits, gullies, gravel, mud and grass; river walls only where houses stand on the water | open banks documented, **shapes invented** |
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
21,684 buildings, 14,009 of them houses inside the walls, wings and back houses counted singly (tax and census figures of the 1400s and 1500s suggest roughly 9,000 to 10,000 houses; that figure is from memory, not checked). The ground they cover comes from today's footprints (Overture / OpenStreetMap):
| Area | How | Standing |
|---|---|---|
| Blocks inside the walls | the ground covered today, without anything mapped as modern; then laid out again as closed blocks by `massing.py` | street lines documented; **plot lines, depths, courts and wings are estimates** |
| Mercato Vecchio and the Ghetto (razed 1885-95) | lanes, small lots, towers, four churches, the market square | the quarter is documented; **single lots are invented** |
| Ground of the Uffizi (from 1560) | small houses on both sides with San Pier Scheraggio | documented that houses stood there; lots invented |
| Gardens between the houses and the wall | `orti.py`: walled plots of 500 to 2,600 m2: kitchen gardens, orchards, vines, olives, meadow | large open areas documented; **every single plot, use and wall is invented** |
| River side of Borgo San Jacopo, Via dei Bardi, parts of the north bank | houses with their feet in the water, some with upper rooms on struts | the rows are documented in drawings, lots invented |
| Outside the walls | farms, villas, barns, dovecotes along lanes | density plausible, places invented unless on an old church or villa name |

**Closed blocks** (`massing.py`, model: the owner's photographs from the bell tower and the dome). Houses stand side by side on one front line, 5.2 to 12.3 m wide at the street (median 8.0) and 6.4 to 17.5 m deep (median 12.7), these being the 5th and 95th percentile. The ridge runs along the street, the eaves step a little from house to house, corner roofs are hipped. Behind them lie courts, light wells and lower wings. Main streets keep at least 6 m between new fronts, other streets 4 m, alleys 3 m; palaces and churches keep their mapped outline, so a street can be narrower beside them. `check_streets.py` measures axis, width and closed front of the main streets.

Widths are those of today. Streets widened later are therefore too wide for 1505, for example Via dei Calzaiuoli and Via dei Martelli (both widened in the 1800s; from memory, not checked).

**Heights: none is a measured height.** All are estimates by type, street and distance from the old market: about 4 to 5 storeys in the old core, 3 farther out. For 73 larger buildings (0.3 %) today's number of floors was mixed in. The map data does carry a height for 927 footprints in the centre, but these describe today's raised houses and were not used. Eaves come out at 4.5 / 7.5 / 11.7 / 15.3 / 18.9 m (5th, 25th, 50th, 75th and 95th percentile of all buildings).

**Roofs**: slope 17 to 20 degrees on street houses, 15 to 19 on wings. Near and middle detail has a 13 cm board edge and raised ridge and hip rows; rafter ends are built in `ultra` and `cine`. About one larger house in eight carries a covered terrace (altana); others a raised room or an open loft. Party walls get no eave. All vertices pass through `bend()`, so nothing is quite straight.

**Sporti** (upper floors standing out over the lane): 137 fronts, drawn 0.5, 0.75 or 0.9 m out, about one in six of the 873 fronts on lanes 2.5 to 5.6 m wide in the old core (x -335 to 175, z -25 to 520). That such rooms existed is documented: the cathedral works' records of 1429 to 1431 (duomo.mpiwg-berlin.mpg.de) deal with sporti on houses; we saw these only as search extracts. That by 1505 they stood in side lanes rather than main streets is **our reading, not a finding**. Number, place and depth are **estimates**. Their floor begins at the line between ground floor and first floor, so the wing passes below and is stopped above.

**Fronts** of houses and palaces stand 0 to 12 cm before the plan line, each by its own amount, so that neighbours never make one flat wall. An estimate, for the look.

## Cost of a picture
- **Roof tiles**: real tiles near, a stepped relief farther out, a flat shaded plane far away (`materials/roofchain.js`, surface artist). `tiles.js` hands each loaded roof plane over.
- **Hidden ground** (`horizon.js`): when the eye is less than 26 m above the ground inside the town, blocks wholly behind nearer house eaves are not drawn. Meshes that throw shadows are kept. `?hide=0` switches it off.
- Measured on the coordinator's Mac, high, midday, x 195, z -391, 5 m up, all passes: 69.2 million triangles and 81 ms before; 7.9 million and 47 ms with the roof chain; 6.0 million and 43 ms with hiding too. `ultra` and `cine` have not been measured.

## River banks
`shore.py` lists stretches of both banks as open ground, low wall, river wall or houses; `banks.py` builds walls, stairs, slipways, drains, buttresses, jetties and the stone feet of the houses. On open stretches the water line is where the sloping ground meets the water. Old drawings show this mixture; **the exact stretches and every single piece are estimates.**

## Slopes and fields
`fields.py`: dry-stone terrace walls along the contour lines, walled lanes, vine rows, olives on terraces, hedges and brush, cypress avenues at villas and convents. Walls and rows are stored as lines with a seed (`terrain/lines.bin`), not as single stones or plants. The terrain grid is not stepped: `src/world/fields.js` draws a levelled strip above each wall. That these slopes were terraced and planted is documented; **every single wall and row is invented.**

## What follows which picture
| Feature | Picture (C. Ricci, *Cento vedute di Firenze antica*, 1906) |
|---|---|
| Open land with trees inside the walls, rows of houses along the roads, stony bank below the Prato, private towers | plate X, the "Chain view" (1470-82) |
| Outer guardhouses before the gates | plates X, XI and XIV; sizes estimated |
| River houses, bridges and banks | plates XXX to XLIII |
| Market square with column, stall roofs, rooms over the lanes | plates LXX to LXXVI (drawings of 1841 to 1870) |

**Not compared:** Buonsignori's plan of 1584.

## Files
- `tiles/`: one compact record per building, 256 m tiles. The browser worker (`src/world/worker*.js`) makes walls and roofs at three levels of detail; the main thread uses the same record for collisions. Each plan edge has one byte: bits 0 and 1 its type (eaves, gable, party wall, gutter), bits 2 to 7 the depth of a sporto in steps of 5 cm.
- `terrain/*.bin`: `river`, `core`, `ceceri`, `mid`, `far`: 16-bit steps, plane predictor, low bytes then high bytes, gzip. `shore.bin` likewise. `water.bin`: mesh. `quay.bin`: river walls, stairs and feet of the houses, grouped by 192 m cell and material. `lines.bin`: walls and rows of the slopes and gardens.
- `streets/class_*.bin`: what covers the ground (row order of `src/world/materials/ground.js`), 1 m, 4 m and 30 m. `skyvis.bin`: share of open sky over each 2 m of ground, so narrow streets are dark. `roofh.bin`: roof height near by. `dir.bin` (`streetdir.py`): direction of the paving courses, 2 m. `wall.bin` (`streetdir.py`): distance to the nearest wall at ground level, 1 m grid, metres x 32, 0 inside a building.
- `trees/*.bin`: 696,772 trees and 359,750 patches of distant wood. Column order in `tools/geo/ground.py`. `data/common/trees`: the plants, baked from CC0 scans by `tools/geo/trees_bake.py`.

## Checks to run again
`python3 tools/geo/check_terrain.py florence` (heights), `python3 tools/geo/check_streets.py` (main streets: axis free, width, closed fronts), `node tools/flight/low.mjs street enter` (flight inside streets), `node tools/geo/check_takes.mjs` (recorded flights against roofs), `dev-city.html` (look).
