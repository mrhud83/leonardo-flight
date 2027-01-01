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
22,648 buildings, 15,034 of them houses inside the walls, wings and back houses counted singly (tax and census figures of the 1400s and 1500s suggest roughly 9,000 to 10,000 houses; that figure is from memory, not checked). The ground they cover comes from today's footprints (Overture / OpenStreetMap):
| Area | How | Standing |
|---|---|---|
| Blocks inside the walls | the ground covered today, without anything mapped as modern; then laid out again as closed blocks by `massing.py` | street lines documented; **plot lines, depths, courts and wings are estimates** |
| Mercato Vecchio and the Ghetto (razed 1885-95) | lanes, small lots, towers, four churches, the market square | the quarter is documented; **single lots are invented** |
| Ground of the Uffizi (from 1560) | small houses on both sides with San Pier Scheraggio | documented that houses stood there; lots invented |
| Gardens between the houses and the wall | `orti.py`: walled plots of 500 to 2,600 m2: kitchen gardens, orchards, vines, olives, meadow | large open areas documented; **every single plot, use and wall is invented** |
| River side of Borgo San Jacopo, Via dei Bardi, parts of the north bank | houses with their feet in the water, some with upper rooms on struts | the rows are documented in drawings, lots invented |
| Outside the walls | farms, villas, barns, dovecotes along lanes | density plausible, places invented unless on an old church or villa name |

**Closed blocks** (`massing.py`, model: the owner's photographs from the bell tower and the dome). Houses stand side by side along the street, mostly 4 to 12 m wide (median 7.2; 2nd to 98th percentile 3.8 to 13.4). About half of the fronts stand 0.1 to 0.6 m behind their neighbour and are not quite parallel to it. Behind them lie courts, light wells and lower wings. In streets that were not changed below, new fronts keep at least 6 m (main streets), 4 m (other streets) or 3 m (alleys); palaces and churches keep their mapped outline, so a street can be narrower beside them. `check_streets.py` measures axis, width and closed front of the main streets.

## Streets as they were before the rebuilding of the 1800s
`old_streets.py` gives these streets their old line back. That they were widened, when, and mostly on which side is documented; **every width is an estimate [E]**: no measured map from before the changes could be read. Width measured in the plan, median, metres.
| Street (name in 1505) | Today | Then [E] | What is known |
|---|---|---|---|
| Calzaiuoli, north (Corso degli Adimari, Via de' Pittori) | 8.7 | 4.2 | widened 1842-44, east side cut. The south part by Orsanmichele was widened in 1389 already and stays wide |
| Via de' Martelli (Via degli Spadai) | 13.1 | 5.2 | east side cut from 1869 |
| Via de' Cerretani, Via de' Panzani | 11.8, 11.5 | 5.0, 4.7 | north side, by about 1864 |
| Via de' Tornabuoni, north part | 10.7 | 5.0 | before about 1862 "not a third" of today. The south part was the widest street of the 1400s and stays |
| Via degli Strozzi | 8.6 | 4.6 | 1800s. Piazza Strozzi was only cleared in 1533 |
| Via de' Boni, Via de' Pecori | 14.1 | 4.3 | 1803 and 1830 |
| Via dell'Oriuolo, west (Via Buia) | 6.6 | 3.7 | south side, 1860s |
| Via de' Gondi; Via della Ninna | 9.9; 6.8 | 4.2; 4.6 | 1870s; 1865-67 |
| Via Porta Rossa, west mouth | 5.4 | 4.0 | still narrow in 1862 |
| Via degli Arazzieri | 6.8 | 6.5 | 1865-70 |
| Via Vacchereccia; Por Santa Maria; Borgo San Jacopo; Barbadori; Bardi, west end | 8.3; 8.5; 9.3; 6.3; 7.9 | 5.0; 6.1; 5.3; 4.1; 5.1 | rebuilt wider after the destruction of 1944 (from memory, not checked) |
| Via Nazionale (Via Tedesca), Via dell'Ariento | 9.4; 11.1 | 6.6; 6.2 | widened in the 1800s (from memory, not checked) |
| Camaldoli di San Lorenzo, where the market hall stands | open | five lanes, 3.4 to 6.8 | pulled down from November 1870; lane names from the register of 1838, lanes drawn by us |
| Mercato Vecchio | grid of 1885-95 | old lanes, 2.7 to 5.5 | see table above |

**Cathedral square.** The uniform row on the north side, from the corner of Via degli Spadai past Via de' Servi (1388 to 1390), stood 27 braccia (15.8 m) from the church, in one decision 28, at the corner at least 25; one sill height at 12 braccia (7.0 m), rusticated piers 1.5 braccia wide (C. Guasti, *Santa Maria del Fiore*, 1887, documents 379 and 385 to 393). In our plan 14.9 to 21.7 m. On the south side stood the canons' houses, founded in 1343, behind a wall until 1754; the blocks of 1826-30 are gone from the plan. Ids of the houses: `fa...`, `fb...`, `fc...` north row (front drawn by `tools/florence/square.py`), `ca...`, `cb...`, `cc...` canons' houses.

**Not done:** the arch of Palazzo Spini over the Lungarno (pulled down 1823-24) is missing; the houses close the passage. At the Ponte alla Carraia the houses that stood until about 1860 are back.

**Ground floors** (`trades()` in `buildings.py`): style 8 in the trade streets of `docs/STREET_LIFE.md` (four of five bays are shops), 1 in ordinary streets (a little over half), 9 on lanes under 3.6 m and in courts (one in eight). **Shares are estimates.**

**Age and standing** of each house, upper half of the palette byte: `palette | standing << 4 | age << 6`. Standing 0 poor, 1 ordinary, 2 well off, 3 great house or cut-down tower; age 0 before about 1330, 1 14th century, 2 15th century, 3 redone lately. Fronts (`facade.js`), colours and eaves follow it. 33 of 100 houses inside the walls show bare stone or brick, 34 are cut-down towers of 15 to 25 m. **Drawn by lot for each house; no source says which house was which.**

**Neighbours and joints.** Next-door houses do not share a colour family: `buildings.py` moves 2,351 of 12,967 fronts to another plaster and keeps seed, age and standing; bare stone stays unless three in a row match (566 of 17,567 pairs are still alike, most of them stone). Every side wall towards a neighbour goes down to the ground, and a short wall 0.9 m behind the corner stops the joint (`worker-geo.js`): before, 9 of 100 joints gaped by 1 to 60 cm. A gable takes seed, style and wall coordinates from the wall under it. A landmark that replaces an id drops every house cut from that block: `replaces` may only name blocks the model really covers. `bare_sides()` in `buildings.py` reads the drop lists (`landmarks/index.json`, `walls.js`) and draws side walls down to what really stands beside them, so **run `buildings.py` again after every change of those lists**; `node tools/geo/open_walls.mjs` measures it (2,935 m open before, 20 m after, of 413 km).

**Heights: none is a measured height.** All are estimates by type, street and distance from the old market: 2 to 5 storeys, 2.95 to 3.9 m each, higher in the old core. Neighbours differ: half of them by about a storey or more, and hardly any two share one line. For 73 larger buildings (0.3 %) today's number of floors was mixed in. The map data does carry a height for 927 footprints in the centre, but these describe today's raised houses and were not used. Eaves come out at 4.5 / 7.5 / 11.7 / 15.3 / 18.9 m (5th, 25th, 50th, 75th and 95th percentile of all buildings).

**Roofs**: eaves reach out 0.25 to 1.35 m over the wall, short on poor houses and lanes, deep on well-off and 15th century ones (estimate, after Granacci's view of Via Larga). Slope 17 to 20 degrees on street houses, 15 to 19 on wings. Near and middle detail has a 13 cm board edge and raised ridge and hip rows; rafter ends are built in `ultra` and `cine`. About one larger house in eight carries a covered terrace (altana); others a raised room or an open loft. Party walls get no eave. All vertices pass through `bend()`, so nothing is quite straight.

**Sporti** (upper floors standing out over the lane): 167 fronts, drawn 0.5 to 0.9 m out, about one in six of the 985 fronts on lanes 2.5 to 5.6 m wide in the old core (x -335 to 175, z -25 to 520). That such rooms existed is documented: the cathedral works' records of 1429 to 1431 (duomo.mpiwg-berlin.mpg.de) deal with sporti on houses; we saw these only as search extracts. That by 1505 they stood in side lanes rather than main streets is **our reading, not a finding**. Number, place and depth are **estimates**. Their floor begins at the line between ground floor and first floor, so the wing passes below and is stopped above.

**Fronts** of houses and palaces stand 0 to 12 cm before the plan line, each by its own amount, so that neighbours never make one flat wall. An estimate, for the look.

## Cost of a picture
- **Roof tiles**: real tiles near, a stepped relief farther out, a flat shaded plane far away (`materials/roofchain.js`, surface artist). `tiles.js` hands each loaded roof plane over.
- **Hidden ground** (`horizon.js`): when the eye is less than 26 m above the ground inside the town, blocks wholly behind nearer house eaves are not drawn. Meshes that throw shadows are kept. `?hide=0` switches it off.
- Measured on the coordinator's Mac, high, midday, x 195, z -391, 5 m up, all passes: 69.2 million triangles and 81 ms before; 7.9 million and 47 ms with the roof chain; 6.0 million and 43 ms with hiding too. `ultra` and `cine` have not been measured.

## River banks
`shore.py` lists stretches of both banks as open ground, low wall, river wall or houses; `banks.py` builds walls, stairs, slipways, drains, buttresses, jetties and the stone feet of the houses. On open stretches the water line is where the sloping ground meets the water. Old drawings show this mixture; **the exact stretches and every single piece are estimates.**

## Slopes and fields
`ditch.py` cuts the ditch into the shore, river and core grids (`python3 tools/geo/terrain.py florence ditch`, always from the ground before it was dug, kept as `florence_terrain_before_ditch.npz`). Worn edges, slipped banks, a bottom silted up unevenly; fine grids take the shape of the coarse ones at their border. The ground within 9 m of the wall, under outer courts and causeways is not touched, and the ditch ends 14 m before the river. East and north-east of the town only the 5 m grid reaches, so the earth bridges at those gates are about 20 m wide instead of 7. `ground.py` paints lane, banks, bottom and the roads over the causeways. After a change of the wall line: `plan_florence.py wall` (gates, outer courts and line on the plan that exists, no new layout), then `terrain.py florence ditch`, `buildings.py`, `ground.py`, `streetdir.py`, `lamps.mjs`.

`fields.py`: dry-stone terrace walls along the contour lines, walled lanes, vine rows, olives on terraces, hedges and brush, cypress avenues at villas and convents. Walls and rows are stored as lines with a seed (`terrain/lines.bin`), not as single stones or plants. The terrain grid is not stepped: `src/world/fields.js` draws a levelled strip above each wall. That these slopes were terraced and planted is documented; **every single wall and row is invented.**

## What follows which picture
| Feature | Picture (C. Ricci, *Cento vedute di Firenze antica*, 1906) |
|---|---|
| Open land with trees inside the walls, rows of houses along the roads, stony bank below the Prato, private towers | plate X, the "Chain view" (1470-82) |
| Outer guardhouses before eight gates | plates X, XI and XIV; sizes estimated. None at San Niccolo (landmark after the measured plate) and San Giorgio (none shown). Faenza and Pinti stand at their corrected places |
| City wall: line and dry ditch | `ditch.py` reads both from the landmark builder's files (`src/world/florence/walls.js`, `data/florence/landmarks/ditch.json`). Ditch 20.4 m wide in the north, 17.5 m in the south (Villani); **depth (up to 3.0 m), slopes, wear, weeds, rubbish and wet places are estimates**. The blocks were laid out with an older line of the wall (`RING` in `plan_florence.py`, `ring_layout` in the plan), which stays so that no house moves |
| Trodden lane on both sides of the wall, 9.3 m (16 braccia) | width as given in `docs/LANDMARK_REVIEW.md`, section 24 |
| River houses, bridges and banks | plates XXX to XLIII |
| Market square with column, stall roofs, rooms over the lanes | plates LXX to LXXVI (drawings of 1841 to 1870) |

**Not compared:** Buonsignori's plan of 1584.

## Flames at dusk
`lamps.mjs` writes `streets/lamps.json`; `src/world/flames.js` draws the flames and hands their light to the engine from dusk to dawn. There was no street lighting in 1505 [S]: lamps burned before street Madonnas [S], torches stood in iron holders on great houses [S], and fires burned in iron baskets where a guard stood or people met [S]. **Which of them burn this evening, and where the baskets hang, is invented [E].** 81 flames: 34 shrine lamps, 18 baskets (cathedral square, Signoria, bridge heads, gates; none at Porta a Faenza, where no wall is near enough), 29 torches on 23 of 138 palaces; the next flame is 75 m away in the middle case, so most streets stay dark. Run `node tools/geo/lamps.mjs` again after every change of houses or of `life.json`.

## Streets widened for the flight (not 1505)
Wish of the owner: a few streets wide enough to fly down. **Their width is made for the film, not for 1505**; the narrow width of the table above is the historical estimate and stays in the plan (`plots_1505`). `flightways.py` (last step of `plan_florence.py`) lays a softly bending axis and cuts back ordinary houses only, each by a slightly different amount. Palaces, churches, towers, the row of 1388 and all blocks a landmark stands on stay. One exception: Palazzo Tornabuoni, which `old_streets.py` had carried out into the street, goes back to its real front of today. No jettied floors here; three arches over the market lane are left out. Centre lines: `streets/flightways.json` (`ways[].line`, x and z; `clear` width; `free` heights above ground in which nothing may hang).
| Street | From x, z | To x, z | Length | Least width, middle width | Remark |
|---|---|---|---|---|---|
| Via Larga, Via degli Spadai | 170, -520 | -57, -50 | 529 | 10.5, 14.2 | ends at the cathedral square |
| Corso degli Adimari (Calzaiuoli) | -45, 36 | -56, 390 | 357 | 10.4, 11.0 | cathedral to Signoria |
| Old Market, Calimala, Por Santa Maria | -121, 29 | -200, 511 | 504 | 10.3, 11.4 | to the Ponte Vecchio; bend of 23 degrees in 20 m at -131, 378 |
| Via de' Tornabuoni | -372, 62 | -436, 416 | 375 | 8.5, 12.7 | 8.5 to 9.6 from z 244 to 270 between real palaces; bend of 23 degrees at -374, 297 |
| Via del Proconsolo | 144, 50 | 137, 338 | 291 | 8.2, 11.0 | 8.2 to 9.6 from z 291 to 301 between Badia and Bargello |
| Borgo de' Greci | 125, 402 | 376, 457 | 265 | 9.5, 11.0 | to Santa Croce; bend of 20 degrees at 156, 417 |

Widths are front to front in the plan. Shop awnings reach in below about 3 m.

## Other streets one can glide through
Clear width of at least 7.8 m between the walls (the machine spans 6.56 m); measured on `wall.bin`. Heading 0 is north, clockwise; the other way works too.
| Street | From x, z | To x, z | Length | Heading | Tightest |
|---|---|---|---|---|---|
| Via Larga | -14, -188 | 169, -517 | 376 | 29 | 10.5 |
| Borgo Ognissanti, east | -660, 220 | -842, 61 | 244 | 311 | 7.9 |
| Borgo Ognissanti, west | -852, 53 | -1052, -133 | 270 | 313 | 7.8 |
| Via de' Ginori, Via San Gallo | 49, -510 | 173, -731 | 254 | 29 | 8.0 |
| Via della Scala | -611, -50 | -769, -205 | 222 | 315 | 8.5 |
| Via dell'Agnolo | 484, 264 | 691, 319 | 214 | 105 | 8.9 |
| Piazza Santa Croce | 386, 432 | 574, 496 | 210 | 109 | 9.9 |
| Quay Soderini | -487, 512 | -1204, 159 | 804 | 296 | open |
| Quay delle Grazie | 244, 695 | 483, 719 | 240 | 96 | open |
| Quay Acciaioli | -97, 582 | -308, 474 | 240 | 297 | 9.6 |
| Via de' Fossi | -603, 136 | -655, 224 | 108 | 211 | 7.8 |

## Full precision, for Unreal and the films
`FULL=1 python3 tools/geo/buildings.py florence` writes to `/home/user/data/geo/full` (29 MB, not in the repository) and changes nothing in `data/`.
- `florence_houses.jsonl.gz`: one house per line. `id`, `name`, `kind`, `source` (where the plot comes from), `wing` (back building); `cx`, `cz` centre; `base` ground line above the sea; `eaves` height above `base`; `floors`; `pitch` of the roof (rise per metre); `flat`; `seed` 0 to 65535 (drives openings, tone, wear); `style` (row of `STYLES` in `facade.js`) and its name `front`; `palette` 0 to 15 (`wall.js`); `standing`, `age` (above); `normal` from the street into the plot. `outline`: rings of [x, z, ground height, height of the neighbour's eaves above the sea or 0]. `roof`: cells with corners [x, z], edge types (0 eaves, 1 gable, 2 party wall, 3 gutter) and `sporto`, metres the upper floors stand out over that edge.
- Set-backs are part of the outline. Storey heights: `floorSpan(eaves, floors, f, style, seed)` in `facade.js`. Overhang of the eaves: `overhang()` in `worker-geo.js`.
- `florence_terrain.json` with `florence_terrain_<level>.f32`: heights in metres above the sea as 32-bit floats, little endian, rows from north to south. Finest level that covers a point wins: `shore` 1.25 m, `river` 2.5 m, `core` and `ceceri` 5 m, `mid` 20 m, `far` 60 m. **The source (TINITALY) has a 10 m grid; finer detail on the banks is our own, see Terrain.**

## Files
- `tiles/`: one compact record per building, 256 m tiles. The browser worker (`src/world/worker*.js`) makes walls and roofs at three levels of detail; the main thread uses the same record for collisions. Each plan edge has one byte: bits 0 and 1 its type (eaves, gable, party wall, gutter), bits 2 to 7 the depth of a sporto in steps of 5 cm.
- `terrain/*.bin`: `river`, `core`, `ceceri`, `mid`, `far`: 16-bit steps, plane predictor, low bytes then high bytes, gzip. `shore.bin` likewise. `water.bin`: mesh. `quay.bin`: river walls, stairs and feet of the houses, grouped by 192 m cell and material. `lines.bin`: walls and rows of the slopes and gardens.
- `streets/class_*.bin`: what covers the ground (row order of `src/world/materials/ground.js`), 1 m, 4 m and 30 m. `skyvis.bin`: share of open sky over each 2 m of ground, so narrow streets are dark. `roofh.bin`: roof height near by. `dir.bin` (`streetdir.py`): direction of the paving courses, 2 m. `wall.bin` (`streetdir.py`): distance to the nearest wall at ground level, 1 m grid, metres x 32, 0 inside a building.
- `trees/*.bin`: 695,481 trees and 359,577 patches of distant wood. Column order in `tools/geo/ground.py`. `data/common/trees`: the plants, baked from CC0 scans by `tools/geo/trees_bake.py`.

## Checks to run again
`python3 tools/geo/check_terrain.py florence` (heights), `python3 tools/geo/check_streets.py` (main streets: axis free, width, closed fronts), `node tools/flight/low.mjs street enter` (flight inside streets), `node tools/flight/narrow.mjs` (flights into streets that narrow), `node tools/geo/check_takes.mjs` (recorded flights against roofs), `python3 tools/geo/old_widths.py` (widths of the changed streets), `bash tools/check.sh` (syntax and ESLint over the project), `dev-city.html` (look).
