# Surfaces: how to use them (surface artist)

How to use the materials, the near parts, the water and the trees, and where every colour comes from. Looked at in still frames from a software renderer and, since January 2027, in pictures the coordinator takes on a graphics chip. What has not been seen yet says so.

```js
import { createCityMaterials } from './materials.js';
const mats = createCityMaterials({ engine, quality, city });   // city: 'florence' | 'rome' | 'venice'
await mats.ready;                       // texture arrays on the GPU
mats.roof        // ShaderMaterial for ordinary roofs (attribute layout A)
mats.wall        // ShaderMaterial for ordinary walls, windows drawn by the shader (layout B)
mats.ground      // terrain, streets, squares, fields (layout C)
mats.get(name)   // every material name in CONTRACT.md "Landmark assets"; needs position, normal, uv in metres, optional color (tint/2, AO)
mats.instanced(name)   // same, for InstancedMesh (shutters, sills, chimneys); instanceColor = tint
mats.update(dt, camera)
```

## A. Ordinary roofs (`mats.roof`)
| attribute | type | meaning |
|---|---|---|
| position, normal | float / snorm | roof plane, outward normal |
| uv | 2 x float | metres: x along the EAVE (horizontal), y UP the slope from the eave line (measured on the slope, not in plan) |
| aRoof | 4 x uint8 (not normalised) | x,y = seed low, high byte (same seed as the walls of that building); z = kind: 0 Tuscan embrici + coppi, 1 Roman coppi, 2 new pantile, 3 lead, 4 plastered vault or flat roof, 5 flat terracotta terrace; w = age 0..255 (0 freshly laid, 255 old and lichened) |
| aEdge | 4 x half or float | metres on the roof plane to: x ridge, y nearest hip on the left, z nearest hip on the right, w nearest gable (rake) edge. 60 when there is none. Linear on a plane, so per-vertex values are exact |
The shader draws ridge and hip cover tiles from `aEdge`; no extra geometry is needed. The underside and the edge board of the eave use `mats.get('wood_dark')`.

## B. Ordinary walls (`mats.wall`)
| attribute | type | meaning |
|---|---|---|
| uv | 2 x float | metres: x from the wall's LEFT end seen from outside, y up from the wall's ground line |
| aWall | 4 x float | wall length, height to the eaves, floors, near-window fade (0: shader draws the windows; 1: instanced windows cover them, shader draws only the hole shadow) |
| aStyle | 4 x uint8 (not normalised) | seed low, seed high, style (row of STYLES in `src/world/materials/facade.js`), palette 0..15 in the low four bits, standing and age above them (section D) |
Near windows: `import { facadeLayout } from './materials/facade.js'`; it returns every opening (`kind, x, y, w, h, arch, shutter, lit, tone, trim`) from the same
integers the shader uses, so instanced windows land exactly on the painted ones. Party walls and walls against a neighbour: style 0.
Colour of instanced shutters: `mats.shutterTone(city, tone)`.

Skins of plaster, rubble, coursed stone, brick and ashlar are whole pieces of wall, 8 x 8 m, put together from scans by `tools/art/bake_walls.py` (`tex/city/`); each house takes other pieces, turned and shifted. 4K set: `bash tools/art/fetch_walls.sh SRC`, then `python3 -I tools/art/bake_walls.py SRC OUT 4096`, result to `tex/city/cine/`, and `WALLS = { cine: ['cine', 4096] }` in `textures.js`.
About 6 houses in 10 lose plaster, and only where water works: at the foot, under sills, below leaking eaves. One in ten is in ruin. Rough stone walls carry mixed stones, brick repairs round some windows and, on 7 in 10, remains of old plaster. These shares are choices by eye.
Cloths on window poles: 1 window in 16; sheet over a sill: 1 in 49. Linen 80 %, madder red 7 %, woad blue 7 %, brown 6 % (estimates).

## C. Ground (`mats.ground`)
Terrain mesh with position + normal. World-space mapping, no uv needed. A class map (`mats.ground.uniforms.uClass`, one byte per texel, nearest, covering
`uClassBox` = minX, minZ, sizeX, sizeZ in metres) selects the surface; the shader blends across texel borders with a noise-broken edge:
0 grass, 1 earth, 2 paving_flag (Florence), 3 sampietrini (Rome), 4 paving_brick, 5 gravel, 6 field ploughed, 7 field green, 8 vineyard, 9 olive ground,
10 sand, 11 limestone, 12 river bank (wet gravel and mud), 13 woodland litter, 14 stubble or dry grass, 15 garden.
Roads as separate ribbons use `mats.get('paving_*')` with uv in metres.

In the city, class 2 is drawn as large pietraforte slabs with joints, class 11 as a sandstone quarry (ledges, joints, spoil), class 15 as kitchen plots. **Which way the paving lies.** `mats.setStreetDirection(data, w, h, box, wall)`: one byte a cell, the axis of the street as angle / 180 degrees from east towards south; `wall` = `{ data, w, h }`, metres to the nearest house x 32. The city engineer makes both (`data/florence/streets/dir.*`, `wall.*`).

**Loose straw and droppings.** The stalks on the paving come from `data/plants/litter.webp` (`tools/art/bake_litter.py`): 2 to 30 cm long, bent and broken, each cut from a photograph of thatch. `litter.js` adds real stalks that stand off the ground and droppings of horses and mules (to 13 m and 45 m at high, 34 m and 160 m in films); `plants.js` makes and moves it together with the meadow. How many, and where, is estimated.

**Dirt of a working street** (`street()` in `ground.js`, inside the walls of 1333 only, the colours of the stone are not touched): a film of trodden dirt in patches, straw in drifts along stretches of wall and round carts and beasts (`strawAt()`, the same numbers in JS and GLSL; 6 to 15 % of a street), dung whole and trodden, wheel lines with mud, damp hollows. In streets up to 8 m wide a dark drain runs down the middle; all lanes of earth have it and about six of ten paved ones (estimate, by street). `mats.setSpills(list)` adds what the things in the street do to the ground: rows `[x, z, radius, kind]`, kind 0 water, 1 straw and dung, 2 refuse, 3 chips and dust, or the `inst` table of `life.json`. It may be called again, places add up. Amounts are estimates after `STREET_LIFE.md`.
Slabs are irregular quadrilaterals, about 0.5 to 0.6 m by 0.7 to 1.1 m, in rows 46 to 60 degrees off the axis; a course of long slabs 0.46 m wide follows each wall, with a shallow gutter inside it. Joints are 9 to 20 mm, packed with earth; one slab in five has sunk at a corner by 3 to 8 mm; fewer than 1 % are missing.
**The diagonal is an assumption.** That streets were paved with pietraforte is documented; how the slabs lay in 1505 is not, as far as we found. The pattern is taken from today's lanes. So are slab sizes and the wall course.
Light thrown back by sunlit house fronts is added to the shaded paving, walls and roofs (`streetLight`, `roofBounce`); its strength is an estimate by eye.
Use `mats.setGroundClasses(data, w, h, box)`, or `groundUniforms()` for a material of your own.

Town paving and street dirt are drawn only inside the city wall (`RING` in `ground.js`, a reduced copy of the ring in `florence/walls.js`: change both). Within 5 m above the river, gravel (5) and sand (10) are drawn as river bank (12): silt, sand, pebbles, thin weeds, then turf. Banks in the town too steep for earth are drawn as coursed stone with algae and silt. The height of the river is `riverAt(p)` in `shore.glsl.js`, for JavaScript `riverLevel(x, z)`: fitted to the river mesh, within about 6 cm except at a few vertices.
Standing plants near the eye (`meadow.js`): narrow pieces of photographed turf, strewn on grass, in the drawn furrows on green corn (7) and stubble (14), in single clumps on the river bank. Not seen yet: the clumps, the pebbles, the pools and the scum line (January 2027).

## D. Wall palette (`aStyle.w`)
| no. | name | finish | albedo (linear) |
|---|---|---|---|
| 0 | greyed white | lime plaster | .475, .430, .345 |
| 1 | straw | lime plaster | .455, .380, .262 |
| 2 | pale earth | lime plaster | .395, .322, .220 |
| 3 | old grey | lime plaster | .330, .292, .226 |
| 4 | warm grey | lime plaster | .365, .308, .226 |
| 5 | crumbling | lime plaster | .370, .306, .212 |
| 6 | faded rose | lime plaster | .395, .285, .190 |
| 7 | pietraforte | filaretto stone | .30, .238, .160 |
| 8 | stone below | stone below, plaster above | .410, .345, .248 |
| 9 | rubble | rubble | .285, .235, .17 |
| 10 | rusticated | rusticated below, ashlar above | .305, .238, .155 |
| 11 | ashlar | smooth ashlar | .315, .245, .16 |
| 12 | brick | brick | .27, .155, .10 |
| 13 | limewash new | lime plaster | .600, .565, .480 |
| 14 | sgraffito | sgraffito plaster | .450, .400, .310 |
| 15 | ochre earth | lime plaster | .415, .322, .196 |

Each house multiplies this by its own 0.80 to 1.14 and shifts it a little, between 1.03, 1, .94 (warm) and .98, 1, 1.06 (cool). Paler old coats, damp and losses are drawn on top. Darker and browner since January 2027 (fronts of 1505, fewer whites): the bake needs these numbers.

The byte also carries the house: `palette | standing << 4 | age << 6`. standing 0 poor, 1 ordinary, 2 well-off, 3 great or cut-down tower; age 0 before about 1330, 1 14th century, 2 15th century, 3 new or redone lately. Written by tools/geo/buildings.py.

## E. Near joinery: `mats.buildFacades(walls)`
wall = `{ L, H, floors, seed, style, palette, matrix, eave?: { over, slope }, jetty?: { y, out }, slope?, cloth?, awnings?, banner? }`. Matrix: x along the wall from its left end seen from outside, y up from the ground line, z out of the wall.
Set `aWall.w = 1` on the wall itself so that its openings are cut. `cloth: false`, `awnings: false`, `banner: false` leave those out; `banner: true` hangs the white banner with the red lily. `slope`: fall of the roof per metre, 0 where no eave hangs over this wall; parts of a jetty are kept 2.5 cm under that roof. Returns a group with `userData.triangles` and `userData.dispose()`.
Window layout is shared by `facade.js` (JS) and the shader: change both or neither.
Openings: `arch` is the rise of the head as a part of the width (0 straight, .17 flat arch, .5 round). `frame` 0 cut stone standing proud, 1 arch of bricks, 2 plaster or a beam, 3 arch of stone blocks, 4 timber. `fill` of a window: 0 open, 1 one inside board shut, 2 both shut, 3 linen (glass in some palaces), 4 linen torn or swung in, 5 linen with a flap propped out, 6 boards outside; then `shutter` 1 one hanging leaf, 2 flap hinged at the top, 3 shut. `sill` 0 none, 1 cut stone, 2 thin. `small`: stair light. `gallery`: open drying floor under the roof. Walled-up openings are drawn by the shader alone; the JS returns null for them. An opening never leaves its bay and its floor. Evidence and shares: docs/HISTORY.md, last section.
`pentOf(wall)` in kit.js: the pent roof along the ground floor, `{ x0, x1, y, out, drop, tiles }` or null; `pent: false` leaves it out. Jetties stand on timber struts in 6 of 10 houses, on stone brackets in the rest.

## F. Near tiles: `mats.buildRoofTiles(planes)`
plane = `{ pts, uv, seed, kind, age: 0..1, hip?, edges? }`. Same lattice as the far shader. `userData.tiles`, `userData.dispose()`. Landmark roofs with plain uv in metres: `mats.roofFlat(name)`.
From about 0.05 m per pixel the shader stops tracing tiles and works out sunlit flank, shaded flank, thrown shadow and pan from the sun's direction, averaged over the pixel, so low sun still draws the rows.

Ridges, hips, valleys and straight joins are found from the planes themselves; `edges` or `hip` only overrule that. Planes may run either way round.

### Roof chain: `mats.createRoofChain({ group, wrap, uniforms, bend })`
One line of steps chosen by the size of a tile on the screen: full tiles, middle, light, stepped rows, plain rows, then the drawn plane. `add(key, planes)`, `remove(key)`, `update(camera)` before every frame, `stats`, `setWidth(pixels)`, `dispose()`. Planes as for `buildRoofTiles`. Give the drawn roof triangles of those planes `aRoof.z` + 128, so that the plane makes room where tiles stand; flat roofs keep their number. Limits per step in `PX`, room per list in `LIST` and `CAP` (`src/world/materials/roofchain.js`).
A far roof for other shaders: `FAR_ROOF_GLSL` in `src/world/materials/roof.js`, function `farRoof`.

## G. Water: `mats.river`
`track(mesh)`, `setDepth(data, w, h, box)` (byte = depth / 10 m), `setWeirs([[x0,z0,x1,z1], ...])` (up to 4), `setShore(heightAt)` (after `setDepth`; `mats.setLand` calls it: a finer depth for the last 1.5 m, which gives the ragged edge), `setWind`, `setTime`, `level`, `stats`.
The mirror picture: none at low and medium. High: at most 110 calls and 0.55 M triangles, quay walls and house feet first, then house walls, then the largest things, and last what is strewn over the town; no roofs, 0.34 of the frame size, kept for up to 3 frames while the view moves under 1.2 m and 0.015 rad, water within 700 m, skipped when water covers under about 1 % of the picture. It draws `name:far` landmarks in place of `name:near` and leaves out plants. Film: everything, every frame. `userData.noMirror` leaves an object out.

## H. Trees: `createPlants({ engine, mats, base, quality })`
`await ready`, add `group` to the scene, `add(rows)` with rows of [x, y, z, scale, turn, species], `update(camera, dt)`, `setWind`, `setTime`, `stats`. Width and height vary per tree by about a quarter either way, except vines, whose garlands must meet.
Leaves reflect little (`spec` .005 to .018) and their normals lean to the eye, otherwise dark crowns turn silver against the sky. The olive is the exception: dull green and slightly waxy above (.030), silver felt below.

The olive sprays (twig cards 0 to 2) are drawn leaf by leaf in `tools/art/bake_plants.py olive`: folded blades of 5 to 7 cm in pairs, one in three with the silver side up; the colours are estimates, only the bark is a photograph. The trunk is strands wound round each other with a hollow (`knot()`). Cypress and poplar are stretched sideways to fill their cell in the atlas of far trees: `sx` in `plants.json`, undone in the vertex shader.

## I. Motion
Everything moves from the time passed in. Bench check before the last changes: the same shot twice gave identical pixels.

## J. Named materials and their colours
Photographs set the detail; the mean colour is set to the value below. Nothing here was measured on site or on a calibrated picture.
**pub** = chosen inside a published range (sources under the table). **est** = estimate by eye.
| material | photograph | albedo (linear r, g, b) | basis |
|---|---|---|---|
| roof_lead | ambientCG Metal032 | .185, .195, .205 | est |
| wall_plaster_ochre | plastered_wall_03 | .43, .32, .18 | est |
| wall_plaster_cream | plastered_wall_03 | .49, .43, .32 | est |
| wall_plaster_rose | plastered_wall_03 | .42, .295, .215 | est |
| wall_plaster_white | plastered_wall_03 | .56, .53, .46 | est |
| wall_plaster_grey | plastered_wall_03 | .36, .33, .275 | est |
| stone_pietraforte | rock_surface | .305, .240, .158 | pub |
| stone_serena | rock_surface | .215, .208, .190 | pub |
| stone_travertine | ambientCG Marble014 | .47, .42, .335 | pub |
| stone_tufa | quarry_wall_02 | .24, .19, .13 | pub |
| stone_rubble | castle_wall_slates | .285, .235, .17 | pub |
| brick_roman | medieval_red_brick | .29, .17, .11 | pub |
| brick_medieval | medieval_red_brick | .265, .15, .098 | pub |
| marble_white | ambientCG Marble012 | .54, .515, .455 | pub |
| marble_green | ambientCG Marble016 | .062, .080, .064 | est |
| marble_pink | ambientCG Marble020 | .31, .185, .150 | est |
| marble_aged | ambientCG Marble012 | .43, .39, .32 | pub |
| concrete_roman | castle_wall_slates | .25, .205, .15 | est |
| wood_dark | wood_shutter | .112, .084, .060 | est |
| wood_grey | wood_planks_grey | .16, .135, .105 | est |
| wood_shutter_brown | wood_shutter | .125, .082, .052 | est |
| wood_shutter_green | wood_planks_grey | .10, .115, .085 | est |
| iron | ambientCG Metal032 | .055, .048, .042 | est |
| bronze_verdigris | ambientCG Metal032 | .13, .19, .155 | est |
| gold | ambientCG Metal032 | .83, .60, .27 | est |
| glass_window | ambientCG Metal032 | .035, .042, .038 | est |
| glass_dark | ambientCG Metal032 | .018, .020, .018 | est |
| paving_flag | paving_flag | .160, .152, .139, as the streets | est |
| paving_sampietrini | cobblestone_floor_08 | .13, .125, .118 | est |
| paving_brick | herringbone_brick | .225, .140, .095 | est |
| gravel | gravel_ground_01 | .30, .25, .18 | est |
| earth | gravel_ground_01 | .265, .205, .138 | pub |
| grass | leafy_grass | .085, .115, .038 | pub |
| limestone_cliff | quarry_wall_02 | .40, .37, .31 | pub |
| limestone_wet | quarry_wall_02 | .16, .15, .125 | pub |
| sand | gravel_ground_01 | .36, .31, .22 | est |
| majolica | ambientCG Marble012 | .55, .55, .52 | est |
| rope | worn_mossy_plasterwall | .25, .195, .12 | est |
| cloth_awning | plastered_wall_03 | .50, .44, .33 | est |
| trim_pietraforte | rock_surface | .288, .248, .196 | pub |
| trim_serena | rock_surface | .225, .217, .198 | pub |
| terracotta | plaster_grey_04 | .25, .145, .092 | pub |
| cured | rock_surface | .17, .075, .045 | est |
| interior | plastered_wall_03 | .030, .026, .022 | est |
| room | plastered_wall_03 | a dark room drawn on one plane behind an open window or door: limewashed walls, a door, a chest, brick floor, joists, 2.6 to 4.2 m deep, different for each opening. Needs `uv` = metres from the middle of the opening, metres above the room's floor; add 20 k to u for room k | est |
| cloth_oiled | plastered_wall_03 | .40, .33, .21 | est |
| cloth_canvas | plastered_wall_03 | .50, .435, .315 | est |
| cloth_banner | plastered_wall_03 | .60, .57, .49 | est |
| cloth_dyed | plastered_wall_03 | .50, .46, .38 | est |

Published values, all for the whole solar spectrum, so they only bound visible colour loosely (plants reflect far more infrared than light):
- Red clay tile 0.16 to 0.45, new red tile 0.15 in visible light: study of roof coverings, doi 10.1016/j.buildenv.2011.09.004.
- 1 minus absorptance: common red brick 0.32, light limestone 0.65, red sandstone 0.27, white marble 0.56: engineeringtoolbox.com, solar radiation absorbed by materials.
- Grassland 0.18 to 0.25, deciduous wood 0.15 to 0.18, conifers 0.09 to 0.15: Penn State EARTH 103. Bare soil 0.17: Wikipedia, Albedo.
These were read in search summaries, not in the original papers. No published value was found for pietraforte or pietra serena: both sit in the general sandstone range and their hue is an estimate.

One loose check against a picture: in a 1960 slide of the cathedral (unknown film cast, so not a measurement), sunlit dome tile over sunlit marble is 0.45, 0.30, 0.31 in red, green, blue. The values above give 0.45, 0.28, 0.20. Blue is where such slides are least reliable.

## K. Sizes and samplers
Texture files on disk, MB: `t512` 2.5, `t1024` 9.7, `t2048` 8.9, `cine` 64.0. Loaded with the trees: low 3.6, medium 11.7, high and ultra 18.3; `cine/` loads only at film quality.
Most samplers in one program (limit 16), counted on the bench: roof 13 at ultra, 12 at film quality, 11 at low and medium; walls, ground and named materials 9 or 10. The city adds one for its sky map.

## L. Bounce stand-ins, storeys, dirt
- `s.fill` holds the light that a street surface gets back from its neighbours where no baked light exists (ground, wall, stone, roofs). `s.open` is the share of sky over the whole street, used for the same case. `s.ao` holds small things only. The rendering lead fades the first two where the bake covers the place.
- Storeys: `floorSpan(H, F, f, style, seed)` in `facade.js`. With a seed every house has its own ground floor (3.6 to 6.2 m, median 4.7 in a test of 4,000 walls) and its own top floor. Without a seed: even storeys, for old callers only. Shader and joinery use the same numbers.
- String courses: `stringCourse(wall, f)`, on 41 % of those walls. A wall with `jetty: { y, out }` moves everything above `y` out by `out`.
- `busyAt(p)` in `masonry.glsl.js`: how much traffic a place has, 0.08 to 1. The lines follow the bridge, Por Santa Maria, Calimala, the market and Orsanmichele. Their strength is an estimate.
- `tradeAt(p)`: dyers, charcoal and iron, the market, leather. Trades after `STREET_LIFE.md`; the places are from memory of today's map, good to about 30 m.
- Where traffic is high: mud splash, damp line with salt, grease by doors, soot over arches and torches, rust under rings, runs under sills; on the paving silt in the gutter, dust and straw along the walls, dung, wheel marks, stains by trade, small litter. All amounts are estimates.
- Traces of earlier building, shares of house fronts, estimates: plaster patches 60 %, beam sockets 18 %, walled-up arch 13 %, narrowed door 20 % of doors.
- Paving: the scan in its stone tint, times 0.70, about .155, .147, .134. Estimate, set by the coordinator from a photograph.
