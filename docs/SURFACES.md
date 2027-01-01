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
Cloths let down before windows: about 1 window in 10; 26 % undyed linen, 58 % red, blue, green or yellow, 16 % striped ticking (estimates).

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
| 0 | pale cream | lime plaster | .560, .490, .360 |
| 1 | honey | lime plaster | .440, .365, .262 |
| 2 | warm ochre | lime plaster | .402, .305, .200 |
| 3 | pale grey | lime plaster | .400, .375, .315 |
| 4 | rose | lime plaster | .460, .305, .215 |
| 5 | sooty umber | lime plaster | .285, .212, .140 |
| 6 | brick wash | lime plaster | .400, .220, .140 |
| 7 | pietraforte | filaretto stone | .30, .238, .160 |
| 8 | stone below | stone below, plaster above | one of five, see below |
| 9 | rubble | rubble | .285, .235, .17 |
| 10 | rusticated | rusticated below, ashlar above | .305, .238, .155 |
| 11 | ashlar | smooth ashlar | .315, .245, .16 |
| 12 | brick | brick | .27, .155, .10 |
| 13 | limewash new | lime plaster | .620, .575, .480 |
| 14 | sgraffito | scratched plaster | .470, .405, .300 |
| 15 | golden ochre | lime plaster | .440, .340, .215 |

`houseTint(palette, seed)` in `wall.js` (the same in the shader) gives the colour of one house: this base times 0.80 to 1.14, times a shift between 1.045, 1, .91 (warm) and .975, 1, 1.05 (cool). Palette 8 takes its plaster from five: cream .560 .490 .360, honey .440 .365 .262, ochre .402 .305 .200, rose .460 .305 .215, grey .350 .315 .250. **Ceiling:** brightness Y over .34 is bent down, `Y' = .34 + .12 (1 - exp((.34 - Y) / .12))`, so the mean of a front never passes .46 and its palest spots stay near .55 (before: .57, spots to about .70). `fronts.json` carries the bent numbers; if an engine multiplies the scan itself, clamp the product to .55. Coats, damp and losses are drawn on top. `hueFamily(palette, seed)` sorts them into families (cream, yellow, rose, grey, brown, each kind of bare stone): next-door houses should not share one, tools/geo/buildings.py sees to that. All values are estimates by eye.
`paintKind(wall)`: 0 none, 1 scratched through a pale coat to a dark one, 2 painted. Evidence: docs/HISTORY.md, last section.

The byte also carries the house: `palette | standing << 4 | age << 6`. standing 0 poor, 1 ordinary, 2 well-off, 3 great or cut-down tower; age 0 before about 1330, 1 14th century, 2 15th century, 3 new or redone lately. Written by tools/geo/buildings.py.

## E. Near joinery: `mats.buildFacades(walls)`
wall = `{ L, H, floors, seed, style, palette, matrix, eave?: { over, slope }, jetty?: { y, out }, slope?, cloth?, awnings?, banner? }`. Matrix: x along the wall from its left end seen from outside, y up from the ground line, z out of the wall.
Set `aWall.w = 1` on the wall itself so that its openings are cut. `cloth: false`, `awnings: false`, `banner: false` leave those out; `banner: true` hangs the white banner with the red lily. `slope`: fall of the roof per metre, 0 where no eave hangs over this wall; parts of a jetty are kept 2.5 cm under that roof. Returns a group with `userData.triangles` and `userData.dispose()`.
Window layout is shared by `facade.js` (JS) and the shader: change both or neither.
Openings: `arch` is the rise of the head as a part of the width (0 straight, .17 flat arch, .5 round). `frame` 0 cut stone standing proud, 1 arch of bricks, 2 plaster or a beam, 3 arch of stone blocks, 4 timber. `fill` of a window: 0 open, 1 one inside board shut, 2 both shut, 3 linen (glass in some palaces), 4 linen torn or swung in, 5 linen with a flap propped out, 6 boards outside; then `shutter` 1 one hanging leaf, 2 flap hinged at the top, 3 shut. `sill` 0 none, 1 cut stone, 2 thin. `small`: stair light. `gallery`: open drying floor under the roof. Cloths: `dyeZone(x, z)` in `kit.js` says whether red or green may hang at a place, never both within 7 m, because green, white and red together read as the flag of today. Walled-up openings are drawn by the shader alone; the JS returns null for them. An opening never leaves its bay and its floor. Evidence and shares: docs/HISTORY.md, last section.
`pentOf(wall)` in kit.js: the pent roof along the ground floor, `{ x0, x1, y, out, drop, tiles }` or null; only above a run of shops and doors; `pent: false` leaves it out. `life: false` leaves out pots, cages, jugs and baskets at the windows. Jetties stand on timber struts in 6 of 10 houses, on stone brackets in the rest.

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
| cloth_oiled | plastered_wall_03 | .330, .232, .110 | est |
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

## M. For Unreal: walls, joinery, roofs and paving
What the browser shader decides at each point, written so that it can be built again in Unreal's own materials. All numbers come out of the code named beside them. Nothing in this section has been seen in Unreal yet. Lengths in metres, colours linear.

### M1. Pictures
`python3 tools/art/unpack.py OUT` writes every scan as `NAME_C.png` (colour, sRGB), `NAME_N.png` (normal map, green down, as Unreal expects) and `NAME_M.png` (linear: red roughness, green height with 1 = the face). Nothing else needs to read our packed `_d` sheets.
| scan | real width | use |
|---|---|---|
| wall_00 to wall_07 | 8 x 8 | lime plaster; from sound to crumbling: 06, 01, 00, 05, 07, 02, 03, 04. Mean .43, .38, .29 |
| wall_09, 10, 11, 12, 13 | 8 x 8 | small courses, rough blocks, rubble, brick, smooth ashlar. Mean .25, .20, .133; brick .223, .127, .081 |
| wall_stain | 8 x 8 | masks, hanging from the top edge: red long runs from the eaves, green short runs under sills; blue algae from the foot |
| plaster_a 4.0, stone_fine 2.0 | as said | fine grain close to the lens, over plaster and over stone: the 8 m pieces hold 4 mm a pixel |
| stone_hewn 2.4, bossage 3.6, cobble 2.0, road 3.0, soil 2.0, lichen 3.0 | as said | dressed stone, palace blocks, cobble strips, bare bed of a missing slab, silt, lichen |
| coppi | sheet of 8 x 6 tiles | cells 0 (black with lichen) to 39 (clean) cover tiles, 40 to 47 flat tiles |
| litter (`data/plants/`) | 2.4 | straw on the paving |
| paint/band, border, shields | see `tools/art/bake_paint.py` | masks for scratched and painted fronts |
All widths and means: `tex/city/surfaces.json`. Never stretch a scan to fit a wall.

### M2. One house: `src/world/materials/look.js`
`houseLook(wall)` returns everything chosen once per house as plain numbers: finish, scans below and above, height of the stone ground floor, tint, ruin, plinth, trim, runs from the eaves, pent roof, paint. `wallPanels(wall, 'low' | 'high')` lists which 8 m piece lies where: panels 6.7 wide and 4.9 high (lowest 6.1), mirrored or not, shifted; neighbours meet along a ragged line about 0.3 wide, never in a soft fade. Use these instead of copying the rules. `wall = { L, H, floors, seed, style, palette }` with the WHOLE palette byte, not `& 15`: standing and age change openings and paint.
`seed` is the number of the wall. Tint uses `seed & 0xff7f`, so that the two halves of one house agree.

### M3. Order of the layers on plaster
Each layer lies on the one before. n(s) is soft noise with features about s metres wide, 0 to 1, started from the house seed.
1. **Body.** Colour of the scan x tint / (.470, .415, .320), at 94 %, where the plaster holds. Hold = height above .76 to .95. Where it does not, rough lime of about .285 to .36 brightness shows, never black.
   Kept houses (9 in 10): old chips limed over, so scan relief only 1 cm deep. Ruined (1 in 10): 4 cm.
2. **Losses.** On 45 % of houses, only where water works: below 0.35 to 1.6 m; in patches within 0.1 to 0.75 of the eaves; under about half of the sills down to 0.95. There, .70 n(2.3) + .19 n(.8) + .08 n(.17) + .03 n(.045) above .59 cuts to ashlar (wall_13) or rough blocks (wall_10), colour pulled to .265 brightness, with a pale broken rim 5 cm wide. Real depth about 2 cm.
3. **Foot.** On 55 %: a plinth 0.38 to 1.0 high with a ragged top (n(.52) x 21 cm either way), brick 40, rough blocks 35, rubble 25 in 100, half covered with lime .27 to .36. Corners below 1.9 are knocked bare on 30 to 75 % of houses, more where streets are busy.
4. **Coats of other years.** Paler, greyer patches of n(3.3, 2.5) over about half the wall at 62 %; deeper patches of n(2.1, 1.6) at 42 %. Above 3 to 10 m up to 34 % washed towards pale.
5. **Paint** (M4), then weather over it.
6. **Eaves.** The top 0.25 to 1.1 stays dry and dark: x (.90, .88, .84).
7. **Runs.** wall_stain red, top edge at the eaves, stretched to `eavesRuns.length`; x (.46, .44, .40) at up to 80 % x strength; strength is at least .7 on blank sides (style 0) and gables, which take the rain. Under sills: green channel, length x 0.45 to 1.3, darkest at the two ends of the sill, x (.44, .415, .37).
8. **Smoke of the street.** Below 0.9 to 4.7, in clouds of n(2.3, 1.5): x (.62, .60, .565) at 10 to 25 % on plaster, 16 to 39 % on stone.
9. **Mud.** Solid below 0.12 to 0.55 at 36 to 75 %, drops (up to 1.5 cm) to 0.95, colour .150, .131, .104.
10. **Damp.** Edge at 0.42 to 1.33, along about two thirds of the length: x (.64, .625, .585), roughness .74, with a broken pale line of salt .50, .475, .42, 4 to 9 cm wide, just above it.
11. **Hands.** Grey bloom round 1.18 (x .70, .655, .585); grease beside doors at 1.22 within 20 cm (x .42, .38, .33, roughness .50).
12. **Traces.** Patches of newer plaster on 60 %; holes of scaffold beams 9 to 12 cm wide in rows 1.15 to 1.75 apart on 62 % of houses before 1330, 30 % of the 14th century, 12 % later (bare stone 18 more); one walled-up arch on 13 %; soot fans over shop arches with a fire, colour .050, .044, .037.
13. **Joints between houses.** A crooked black crack 1 to 3 cm wide (.030, .026, .021) with dirt to 13 cm on both sides. Side faces narrower than 0.95, where one house stands forward of the next, x .5 to .8: they are lit by the open end of the street and otherwise shine as pale lines. In Unreal they also get true shade; start with half of this.

**Limewash, worn** (`tools/art/wall_nodes.py`; path tracer, and in Unreal straight after layer 1, in place of layer 4). No coat is even. `lime` = (1.13, 1.02, .80) x (1.06 Y + .012), Y the brightness of the body; u, v, H metres, `drop` = H - v; wide, mid, fine, brush = noise 3 m, 80 cm, 17 cm and flat strokes:
- Ochre worn thin: lerp to lime by .62 smoothstep(.30, .74, .50 wide + .34 mid + .10 brush + .06 fine + .13 up) + .16 up, up = smoothstep(.25, 1, v / H).
- Three sorts of old repairs with sharp edges, where noise of 3.7, 2.3 and 1.6 m is over .585, .610, .640: 80 % of (45 % body + 55 % lime) x (.84, .87, .92), (1.07, .97, .84), (.70, .68, .66); a broken rim x .80.
- Rinsed under the eaves, in tongues: lerp to lime x (.96, .98, 1.02) by .80 exp(-.62 drop) smoothstep(.34, .60, run), run = noise stretched 24 times downwards; soot beside them, x (.60, .56, .50) at 42 % in the upper 5.5 m.
- Foot: x (.52, .47, .40) at 80 % below about 1.5 m, its edge ragged by 2 m; a broken pale line of salt along it.
- Last: Y not over .52.

Bare stone and brick: scan x tint / (.300, .238, .160), brick / (.270, .155, .100), at 80 %; single stones .72 to 1.14; rubble and small courses: windows mended in brick, and old plaster still holding on 70 % of houses. No stone brighter than about .28. Real depth: small courses 3 cm, rough blocks and rubble 5.5, ashlar 2.2, brick 1.8. Near the lens use displacement or the relief of `NAME_M` green; the outline of corners and openings must break too.
Strengths are estimates by eye. Roughness stays .74 to 1 but for hands and grease: plaster never shines. Occlusion: put in only what is finer than about 5 cm; leave out our factors for streets and eaves, Lumen makes those. Leave out `streetLight` and `roofBounce` altogether.

### M4. Scratched and painted fronts
About 1 in 11 on trade streets and palaces, 1 in 40 elsewhere, none in lanes (counted), `houseLook().paint`. Begins at the first floor. Masks: `tex/city/paint/`, 1 = pale, 0 = dark.
- A band of leaves `band` high (0.34 to 0.48) at the foot of the first floor and, on some, below the top floor; `band.png` repeats every 2.7 x its height sideways. A line on each side, 2.6 cm wide.
- False squared stone over the rest where `blocks` is above 0: courses 0.43 high, stones about `blocks` long, joints 2 cm in the dark colour.
- A border 0.17 wide round each opening (`border.png`, 0.105 along), on 6 in 10 one shield in a wreath (`shields.png`), invented arms only.
- Strength 42 to 90 %, worn through by n(.95, 1.3) + n(.24) + n(.06); gone where the plaster is gone; streaked by the runs.

### M5. Openings and joinery, real on every house
`facadeLayout(wall)` in `facade.js`: `kind, bay, floor, x, y, w, h, arch, frame, fill, sill, shutter, small, gallery, trim, tone, lit` (section E). x is the middle, y the lower edge. `outline(opening, t)` in `kit.js` gives the exact edge, arch included, t metres outside it: cut the wall with `t = 0`, for no other curve fits the frames. The head rises `arch x w`; it is not always a half circle.
`buildFacades({ walls, mats })` builds reveals, frames, sills, boards, linen, pent roofs, struts, cloths, pots. Call it for EVERY house, not within 150 m. `mats` needs only `get(name)`. Each material name is one mesh. Set `aWall.w = 1` on the same walls.
Counted over the whole plan of 1 January: 45,949 fronts, 335,621 openings, about 7,000 triangles a front with eaves (sample of 250), so some 320 million in all; 26,226 fronts lie within 900 m of the cathedral. Build block by block. If memory is short, pass `life: false` beyond 600 m: the whole stays, only small things go.
- Vertex colour: rgb x 2 = tint (1 = .5), may exceed 1; alpha = shade in corners, finer than Lumen sees. Keep alpha for small parts, not for cloths.
- `cloth_oiled` and hanging cloths: two-sided foliage shading, so that oiled linen glows honey when light stands behind it. Colour passed through about .50, .33, .13 (estimate).
- `aSway` on dyed, canvas and banner cloth: how much each point may move in wind.
- `interior` and `room` are one plane with a drawn room; a real dark box 2.6 to 4.2 deep is better in Unreal.
- Walled-up openings exist in the browser shader only; about 1 opening in 20, and these come back as null.

### M6. Roofs
`buildRoofTiles({ planes, material: null })` in `rooftiles.js` gives real tiles as instances on the lattice of `lattice.js`: cover tiles every 0.300 across and 0.355 up the slope, 0.455 long, half barrels 18.8 cm wide at the butt and 15.4 at the head, 7 cm high; flat tiles below; ridge tiles 0.40 long. Rows wander 2 to 5 cm, boards sink up to 7, 1 in 20 flat tiles has slipped. Use them on every roof.
Colour of a tile = its cell of `coppi` x (.92, .80, .80) x tile tint x house tint: `clay()` and `roofAge()` in `tools/film/export.mjs` do this already, `roofTone`, `tileCell`, `tileTint` in `roof.js` are the originals. Tile tints: 45 % orange (1.06, 1, .93), 21 % pink (1.05, .96, .94), 18 % straw (1.10, 1.16, 1.10), 16 % brown (.84, .82, .79), x .84 to 1.16. House x .84 to 1.16. Earth and leaves lie against the cover tiles and behind each lap; lichen and moss more on the north.

### M7. Paving
Flagstones, `pavingAt()` in `ground.js`; directions in `data/florence/streets/dir.*`, distance to walls in `wall.*`.
- Irregular slabs about 0.56 x 0.86, rows 46 to 60 degrees off the street; a course 0.46 wide along each wall, a shallow gutter inside it, a seam where two streets meet. One in six is cut or mended; 0.8 % are missing. Built as geometry: top rounded over 4 cm at the edges, tilts up to 8 mm, joints 9 to 20 mm wide and about 1.5 cm deep.
- Colour .155, .147, .134 on average, each slab +/-13 %, seven in a hundred 17 to 20 % off. Face: stone_fine at true size times stone_hewn at .55, turned in quarter turns per slab. Roughness .90 at the walls, down to .50 where people walk, never below.
- Joints packed with earth .137, .130, .119. Foot of the walls, hollows and the gutter: dust, straw, silt.
- Strips of river cobbles set on end on 55 % of stretches, 1 to 1.7 from one wall, 0.3 to 0.8 wide, mean .140, .131, .112, ragged edge.
- Lanes of earth: `road` 3.0 with `soil`; wheel lines; a drain down the middle.
What lies about: `strawAt`, `litter.js`, docs/STREET_LIFE.md.

### M8. Checks
- Two neighbours never of one `hueFamily`; about one front in seven pale; about a third bare stone or brick (counted).
- Seen from above, plaster keeps its warm tone: red > green > blue.
- No pale vertical line between houses, no blue-white wall in shade, no black window holes: a room lies behind each.
- Cut a wall at an arched window and look for slits between wall and frame.

## N. Colours of 1505: dyes, paint, stains
One table for everybody: `data/florence/dyes.json`, made by `tools/art/dyes.py` (there as sRGB, in the file **linear reflectance** of the finished surface; tint = value / `base` of the material). All values are estimates. Keys: `cloth` (clothes of people), `dyes` (stuff, new and worn, on wool and on linen, who, share), `use` (colours by use, with weights, stripes in metres), `slots` (the dye numbers of street.json), `versions`, `sign`, `wood`, `goods`, `limits`.

**Rules.** No cloth outdoors reflects over .62. Purity is capped by hue (`limits.chroma`, OKLab): weld ends as straw and mustard, madder as brick and clay, woad as slate, green as olive or blue-grey, black as rusty brown. Of 100 awnings 75 are undyed hemp, 15 have a narrow woven stripe of worn blue or brown, 10 are faded madder, ochre or old sailcloth. Full colour only on cloth fresh from the vat, a few gowns, fruit, flowers, a guild banner.

**Three layers**, the same in every engine:
1. *Corner colours* (`tools/art/stain.mjs`, `stain(kind, prims)`), once, when a part is packed or exported. Every piece of cloth gets its own age and dirt; uneven dye in patches of 0.15 to 1 m; paler and duller on top and where it faces the sky; brown-grey towards the lower edge. Wares: each leaf and fruit a little off its neighbour, leaves from grey-green to olive, some yellowed. People, stone, plaster and metal are left alone. Do not run it twice on one part.
2. *Row colour* (`rowTint(kind, dye, seed)`): the multiplier for `cloth_awning` and `cloth_dyed`, five steps of brightness a dye. Street and market awnings: seven ages, four of them washed grey-white, the others tan, smoked and nearly brown. Six of the 23 awning shapes carry a faded stripe of blue, brown, madder or ochre.
3. *Cloth material*: `tex/city/cloth/weave.webp` and `stain.webp` (both data, sRGB off). `tools/art/cloth_nodes.py` is the version for the path tracer.

**Unreal, master material for cloth** (UV in metres, V along the warp):
- `C = VertexColor.rgb x 2 x row colour x base`. Weave: UV / 0.50; thread = lerp(R, G, 0.75 for awning and canvas, 0.15 for dyed) x 2; `C *= lerp(1, thread, 0.8)`. Normal from height B, about 0.6 mm deep.
- Uneven dye: `C *= lerp(0.84, 1.14, smoothstep(.25, .75, noise))`, world noise about 0.45 m wide, five octaves, stretched downwards.
- Stains: UV / 2.60, pushed by up to 5 cm of slow noise; a second look at UV.yx x 0.31 for the tide marks. `age = 0.25 + 0.75 smoothstep(.34, .66, noise 1.8 m)`, `pale = 0.35 + 0.65 smoothstep(.10, .40, brightness of C)`.
  - R tide marks: `C = lerp(C, C x (.46, .35, .22), 0.85 smoothstep(.06, .42, R) age pale)`, R the larger of the first look and .85 x the second
  - B runs: `C = lerp(C, C x (.47, .42, .34), 0.85 smoothstep(.08, .48, B) age pale)`
  - G mildew, soot: `C = lerp(C, C x (.27, .28, .25), 0.92 smoothstep(.12, .80, G) age)`
  - Awnings and canvas, to be read from 15 m: pools where noise of 1.6 m is over .535 to .56, C x (.80, .73, .62) at 75 %; along their edge (.55 +/- .034) a brown rim x (.56, .45, .31) at up to 62 %, broken; grey mildew x (.60, .60, .56) at 70 % where noise of 1 m is over .57 to .66.
  - Awnings and canvas: smoke `C x (.55, .50, .44)` at 75 % where slow noise (1.3 m) is over .52 to .74; bird droppings: a splash 1 to 2 cm wide with a run below it, chalk (.56, .55, .50) in the middle, grey (.13, .125, .10) at its rim, in a third of the cells of a 61 cm grid and a fifth of a 37 cm grid, placed by the hash of the cell, on the upper side only.
- Roughness .85 to .95, specular .25, two-sided foliage shading with the same C (about 28 in 100 goes through). No metallic, no clear coat, no flat colour parameter anywhere.
- Offset the stain UV by a random number of the instance, or neighbours show the same stains. Nanite keeps vertex colours; check that they arrive as linear.
- Not in it yet: rust round nails and mends of another cloth beyond the patches the awnings carry. The stripes drawn into the awnings are 15 to 40 cm wide; narrow ones need more columns in the mesh or a mask from UV.x with `stripe.width` and `stripe.pitch`.

## O. Dirt and wear on the paving; food on the stalls
**Where the dirt lies** is baked per area by `tools/art/dirt.mjs` (`writeDirt`), called by `tools/film/export.mjs`: two RGB pictures, data (sRGB off), 12.5 cm a pixel, clamp, `dirt` in `scene.json` / `package.json` gives `a`, `b` and `box` [x0, z0, width, height]. UV = ((x - x0) / width, (z - z0) / height), row 0 = smallest z (Unreal: world X / 100 is x, world Y / 100 is z).

| Picture | R | G | B |
|---|---|---|---|
| `ground/street_a.png` | trodden earth | wheel lines, pairs 1.36 m apart, wandering and breaking off | foot of the walls |
| `ground/street_b.png` | wet: stalls, troughs, vats, gutters | grease and blood: butchers, cooks, smiths | dung and straw, dragged along the street |

Each spot has its cause in `street.json` (stall, trough, mule, puddle); wheel lines follow `streets/dir.bin` and the middle between the walls. Amounts are estimates.

**Close look:** `tex/city/street/grime.webp`, tile 2.4 m, data: R height of dried mud, G straw that covers, B light and dark of earth. `rag = (R - .5) .55 + (R2 - .5) .35 + (noise .4 m - .5) .9` breaks up every edge (R2: the same picture, turned, 3.7 m).

**Slab** (`paving_slab`): TEXCOORD_0 metres; COLOR_0 r, g, b = three random numbers of the slab, **alpha = metres from the joint / 0.40** (new; was a fourth random number). In this order, `tools/art/street_nodes.py` is the version for the path tracer:
1. Clean stone (.275, .256, .222) x scan / mean. Tone of the slab: x .36 to .95 by a hash, x (1.09, .99, .84) to (.93, 1, 1.06) by another; a third makes half of them smoother by up to .18 in roughness.
2. Film of dust: lerp to 65 % C x (.70, .65, .57) + 35 % (.164, .134, .096), at .80 smoothstep(.18, .85, a.R + .8 rag).
3. Foot of walls: C x (.50, .46, .40) at .80 smoothstep(.25, .95, a.B + .6 rag).
   Then old stains: C x (.55, .51, .45) at .75 smoothstep(.47, .64, noise 1.2 m), drips C x (.42, .38, .33) at .6 smoothstep(.63, .70, noise 13 cm).
4. Caked mud, (.100, .078, .052) wet to (.205, .168, .120) dry, x .60 to 1.40 by grime B: at .92 smoothstep(.56, .80, a.R + .55 joint + .22 a.B + rag). Wheel lines: the wet mud at .78 smoothstep(.16, .62, a.G + rag / 3).
5. Dung (.040, .031, .017) fresh, (.105, .082, .045) dry: .90 smoothstep(.40, .58, b.B + rag / 2).
6. Grease: C x (.34, .31, .26), blood (.060, .022, .014) only where b.G is over .62: .80 smoothstep(.22, .62, b.G + .4 noise). Wet: C x (.46, .44, .41) by smoothstep(.30, .56, b.R + .35 noise).
7. Straw: grime G over a threshold of 1.02 falling to .50 as `.75 b.B + .28 a.B + .16 a.R` goes from .30 to .95; (.36, .285, .140) to (.17, .125, .062).
8. Joint: (.052, .041, .028) at 72 % within 2 to 50 mm of the edge, moved by noise, so dirt creeps over some edges and leaves others bare.

Roughness: mud and film .95, wheel lines .62, grease .40, wet .27. The open ground and the bed between slabs take steps 2 to 7 on C x (.72, .68, .62).

**Food** (`tools/art/refit.mjs`, run inside `stainExport`, so parts arrive finished): old lumps are replaced by scans. Materials `ware_skin` (opaque) and `ware_leaf` (two-sided foliage, translucency = colour x (.52, .56, .25)). Colour = `wares/skin.webp` x VertexColor x 2, normal `wares/skin_n.webp` (OpenGL: flip green), UV as they are, clamp, no tiling. On top: bruises C x (.48, .38, .24) where 8 cm noise is over .60 to .72, half strength; dust (.235, .20, .150) up to 26 % on top; shade in folds from vertex alpha. Roughness .58 and .52, +/- .17.
Shapes and skins: lemon, onion (yellow, white, red), loaf and the skin of cured meat are scans; cabbages are our shape with photographed leaves, eggs and oranges our shape (the orange wears the skin of the lemon, the sausage that of a sweet potato, the cabbage that of ivy: no free scan of the real thing found).
**Mends on awnings** come from the same place: cloth within 12 % of the tone round it, no side straight, edges turned in, stitches on both sides (`rope`), the awning puckered 5 cm round it. Under the mend the awning is cut out (1 cm of overlap), so light comes through as beside it; do not add a second layer.

**Marble dust (Unreal; not in the path tracer yet).** Round the blocks of the works yard, `marble.*` in `street.rows`: dust = smoothstep(3.2, .6, distance from the block) x noise of 70 cm x .55, strongest beside `marble.1`. On paving and on walls below 1.6 m: lerp colour to .50, .48, .44 by dust x (1 - wet), roughness up to .95; joints hold more, trodden ways less. Estimate by eye.
